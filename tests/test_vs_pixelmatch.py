#!/usr/bin/env python3
"""Black-box oracle test: blood-pixel against the real pixelmatch (and pngjs for decoding).

Needs: node, a node_modules folder with pixelmatch 7.x and pngjs (PIXELMATCH_DIR), and Pillow
for making test images (python3 with PIL). Usage:
  PIXELMATCH_DIR=/path/to/node_modules python3 tests/test_vs_pixelmatch.py [path/to/blood-pixel]
"""
import json
import os
import random
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "blood-pixel")
REF = os.path.join(HERE, "pm_ref.mjs")
FAILS = []
COUNT = [0]
STATS = {"diff_pixels": 0, "aa_pixels": 0, "nonzero_cases": 0}


def node(*args):
    p = subprocess.run(["node", REF, *args], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr)
    return p.stdout.strip()


def scene(rng, w, h, mode, shift=0, text="Blood"):
    img = Image.new("RGBA", (w, h), (rng.randrange(256), rng.randrange(256), rng.randrange(256), 255))
    d = ImageDraw.Draw(img)
    for _ in range(12):
        x0, y0 = rng.randrange(w), rng.randrange(h)
        x1, y1 = x0 + rng.randrange(1, w // 2), y0 + rng.randrange(1, h // 2)
        col = (rng.randrange(256), rng.randrange(256), rng.randrange(256), rng.choice([255, 255, 128, 40]))
        if rng.random() < 0.5:
            d.ellipse([x0, y0, x1, y1], fill=col)
        else:
            d.line([x0, y0, x1, y1], fill=col, width=rng.randrange(1, 4))
    d.text((5 + shift, h // 3), text, fill=(0, 0, 0, 255))
    # Pillow draws anti-aliased text; downscaling adds more soft edges.
    big = img.resize((w * 2, h * 2), Image.NEAREST).resize((w, h), Image.LANCZOS)
    return big if mode == "RGBA" else big.convert(mode)


def save(img, path, bits16=False):
    if bits16:
        img.convert("I").point(lambda v: v * 257).convert("I;16").save(path)
    else:
        img.save(path)


def check(name, cond, detail=""):
    COUNT[0] += 1
    if not cond:
        FAILS.append(f"{name}: {detail}")


def compare(tmp, name, a, b, opts):
    flags = []
    pm = {}
    if "threshold" in opts:
        flags += ["--threshold", repr(opts["threshold"])]
        pm["threshold"] = opts["threshold"]
    if opts.get("includeAA"):
        flags.append("--include-aa")
        pm["includeAA"] = True
    if opts.get("diffMask"):
        flags.append("--diff-mask")
        pm["diffMask"] = True
    if opts.get("checkerboard") is False:
        flags.append("--no-checkerboard")
        pm["checkerboard"] = False
    if "alpha" in opts:
        flags += ["--alpha", repr(opts["alpha"])]
        pm["alpha"] = opts["alpha"]
    ours_png = os.path.join(tmp, "ours.png")
    ref_png = os.path.join(tmp, "ref.png")
    want = json.loads(node("match", a, b, ref_png, json.dumps(pm)))["diff"]
    r = subprocess.run([BIN, a, b, "--json", "-o", ours_png, *flags], capture_output=True, text=True)
    if r.returncode not in (0, 1):
        check(name, False, f"exit {r.returncode}: {r.stderr}")
        return
    doc = json.loads(r.stdout)
    got = doc["different_pixels"]
    STATS["diff_pixels"] += want
    STATS["aa_pixels"] += doc["antialiased_pixels"]
    STATS["nonzero_cases"] += 1 if want else 0
    check(name + " count", got == want, f"blood-pixel {got}, pixelmatch {want} ({opts})")
    check(name + " exit", r.returncode == (1 if got else 0), str(r.returncode))
    check(name + " diff image", node("pixels", ours_png, ref_png) == "same", f"diff images differ ({opts})")


def main():
    if not os.environ.get("PIXELMATCH_DIR"):
        print("skip: set PIXELMATCH_DIR to a node_modules folder with pixelmatch and pngjs")
        sys.exit(0)
    rng = random.Random(7)
    with tempfile.TemporaryDirectory() as tmp:
        # 1. Decoding: every color type and bit depth Pillow writes, against pngjs.
        base = scene(rng, 61, 37, "RGBA")
        variants = {
            "rgba8": base, "rgb8": base.convert("RGB"), "gray8": base.convert("L"),
            "graya8": base.convert("LA"), "pal8": base.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=200),
            "pal4": base.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=16),
            "pal1": base.convert("1").convert("P"), "gray1": base.convert("1"),
        }
        palt = base.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=50)
        palt.info["transparency"] = 3
        variants["pal-trns"] = palt
        rgbt = base.convert("RGB")
        rgbt.info["transparency"] = rgbt.getpixel((0, 0))
        variants["rgb-trns"] = rgbt
        for name, img in variants.items():
            p = os.path.join(tmp, name + ".png")
            img.save(p, **({"transparency": img.info["transparency"]} if "transparency" in img.info else {}))
            ours, ref = os.path.join(tmp, "o.rgba"), os.path.join(tmp, "r.rgba")
            subprocess.run([BIN, "--decode", p, ours], check=True, capture_output=True)
            node("decode", p, ref)
            check("decode " + name, open(ours, "rb").read() == open(ref, "rb").read(), "pixels differ from pngjs")
        p16 = os.path.join(tmp, "gray16.png")
        save(base.convert("L"), p16, bits16=True)
        ours, ref = os.path.join(tmp, "o.rgba"), os.path.join(tmp, "r.rgba")
        subprocess.run([BIN, "--decode", p16, ours], check=True, capture_output=True)
        node("decode", p16, ref)
        check("decode gray16", open(ours, "rb").read() == open(ref, "rb").read(), "pixels differ from pngjs")
        # 2. Matching: many scene pairs and option sets.
        option_sets = [{}, {"threshold": 0}, {"threshold": 0.05}, {"threshold": 0.3}, {"includeAA": True},
                       {"diffMask": True}, {"checkerboard": False}, {"alpha": 0.5, "threshold": 0.2}]
        for case in range(40):
            w, h = rng.choice([(64, 48), (120, 90), (33, 17), (200, 120)])
            mode = rng.choice(["RGBA", "RGB", "RGBA"])
            seed = rng.randrange(1 << 30)
            a = scene(random.Random(seed), w, h, mode)
            kind = case % 4
            if kind == 0:
                b = scene(random.Random(seed), w, h, mode, shift=1)          # text moved by 1 px
            elif kind == 1:
                b = scene(random.Random(seed), w, h, mode, text="Bloom")      # text changed
            elif kind == 2:
                b = scene(random.Random(seed + 1), w, h, mode)                # unrelated
            else:
                b = a.copy()                                                  # identical or near
                if rng.random() < 0.5:
                    b.putpixel((rng.randrange(w), rng.randrange(h)), (255, 0, 0, 255) if mode == "RGBA" else (255, 0, 0))
            pa, pb = os.path.join(tmp, "a.png"), os.path.join(tmp, "b.png")
            a.save(pa)
            b.save(pb)
            compare(tmp, f"case{case}", pa, pb, option_sets[case % len(option_sets)])
            if case % 5 == 0:
                compare(tmp, f"case{case}-default", pa, pb, {})
        # 3. Size mismatch and unreadable input exit 2.
        Image.new("RGB", (5, 5)).save(os.path.join(tmp, "s1.png"))
        Image.new("RGB", (6, 5)).save(os.path.join(tmp, "s2.png"))
        r = subprocess.run([BIN, os.path.join(tmp, "s1.png"), os.path.join(tmp, "s2.png")], capture_output=True)
        check("size mismatch exit", r.returncode == 2, str(r.returncode))
        open(os.path.join(tmp, "junk.png"), "wb").write(b"not a png")
        r = subprocess.run([BIN, os.path.join(tmp, "junk.png"), os.path.join(tmp, "s1.png")], capture_output=True)
        check("junk exit", r.returncode == 2, str(r.returncode))
    if FAILS:
        print(f"FAILED {len(FAILS)} of {COUNT[0]} checks:")
        for f in FAILS[:40]:
            print("  " + f)
        sys.exit(1)
    print(f"ok: {COUNT[0]} checks passed against pixelmatch/pngjs; {STATS}")


if __name__ == "__main__":
    main()
