# blood-pixel

Screenshot comparison for visual regression tests, written in [Blood](https://github.com/anomalyco/blood).
It follows the same rules as [pixelmatch](https://github.com/mapbox/pixelmatch) 7.2.0: YIQ color
distance with a threshold, anti-aliasing detection and the same diff image. The tests check that
it gives **the same different-pixel count and a pixel-identical diff image** as the real pixelmatch.
It also reports the boxes of the changed areas, decodes PNGs itself and builds to a 16 KB
WebAssembly module.

```console
$ blood-pixel examples/before.png examples/after.png -o examples/diff.png
different pixels: 700
error: 0.14%
anti-aliased pixels ignored: 70
changed regions: 10
  x=28 y=215 75x5 (137 px)
  ...
```

![diff image](examples/diff.png)

Status: **MVP, pre-alpha.** Built and tested with Blood 0.0.22 on macOS arm64.

## Build

```sh
blood test                                    # unit tests
blood build bpixel.main -o blood-pixel        # CLI
# WebAssembly (needs wasm-ld; rustup ships one under lib/rustlib/*/bin/gcc-ld/wasm-ld):
BLOOD_WASM_LD=/path/to/wasm-ld blood build bpixel.blood_pixel_match \
    --target wasm32-unknown-unknown --emit cdylib -o blood_pixel.wasm
```

## Usage

```text
blood-pixel BEFORE AFTER [--output DIFF.png] [--threshold T] [--include-aa] [--alpha A]
            [--diff-mask] [--no-checkerboard] [--json] [--regions N] [--gap PX] [--raw WxH] [--timing]
blood-pixel --decode IN.png OUT.rgba
```

* `--threshold` (default 0.1), `--include-aa`, `--alpha` (0.1), `--diff-mask` and
  `--no-checkerboard` mean what pixelmatch's `threshold`, `includeAA`, `alpha`, `diffMask` and
  `checkerboard: false` mean.
* `--json` prints counts, the error percentage and region boxes. `--regions N` shows up to N
  boxes (0 turns them off). `--gap` joins diff pixels closer than PX into one box (default 4).
* `--raw WxH` reads raw 8-bit RGBA files instead of PNGs.
* Exit status: `0` no different pixels, `1` different, `2` trouble (unreadable file, different
  sizes, unsupported PNG).

PNG support: color types 0/2/3/4/6, bit depths 1/2/4/8/16, palettes and `tRNS`, all converted to
8-bit RGBA the way pngjs does. **Interlaced (Adam7) PNGs are not supported yet** and are rejected
with exit status 2. The diff image is written as 8-bit RGBA.

### WebAssembly

`wasm/blood-pixel.mjs` wraps `blood_pixel.wasm` with pixelmatch's signature:

```js
import {load} from './wasm/blood-pixel.mjs';
const match = await load(fs.readFileSync('blood_pixel.wasm'));
const n = match(img1, img2, output, width, height, {threshold: 0.1});
```

The module has no imports. It supports `threshold`, `alpha`, `includeAA`, `diffMask` and
`checkerboard`; custom colors aren't exposed yet. The C ABI export is `blood_pixel_match` in
`src/wasm.blood`.

## Tests

* `src/pixel_tests.blood` (8 tests) covers the PNG round trip, rejection of non-PNGs, identical
  images, a changed block and its box, the threshold, the delta sign, percentages and flags.
* `tests/test_vs_pixelmatch.py` runs the binary against the **real pixelmatch 7.2.0 and pngjs
  7.0.0** (through `tests/pm_ref.mjs`). It checks decoding of 11 PNG variants (RGBA, RGB, gray,
  gray+alpha, 8/4/1-bit palettes, 1-bit gray, palette and RGB `tRNS`, 16-bit gray) byte for byte.
  It then compares 48 image pairs (text moved by 1 px, text changed, unrelated pages,
  near-identical) under 8 option sets. 157 checks pass, covering 94,726 different pixels and 1,938
  anti-aliased pixels.
* `tests/test_wasm.mjs` compares the WebAssembly build with pixelmatch on the benchmark images
  under 5 option sets. All 25 checks pass, counts and diff images both.

```sh
PIXELMATCH_DIR=/path/to/node_modules python3 tests/test_vs_pixelmatch.py ./blood-pixel   # needs Pillow
PIXELMATCH_DIR=/path/to/node_modules node tests/test_wasm.mjs blood_pixel.wasm A.rgba B.rgba W H
```

## Benchmark

`benchmarks/run` makes screenshot-like pages with Pillow at 1920×1080 and 3840×2160, rendered at
2× and downscaled so edges are anti-aliased. There are three pairs per size: identical, a small
change (a button label, a moved card, a thicker border) and unrelated pages. Both tools use default
options. Every run was checked for the same count as pixelmatch and a pixel-identical diff image.

Measured 2026-12-25 on an Apple M5 (10 cores) with Node 26.11, pixelmatch 7.2.0 and pngjs 7.0.0.
The machine was shared with other jobs, so absolute times are noisy. Full tables are in
[`benchmarks/results/latest.md`](benchmarks/results/latest.md).

**End to end** (CLI reads two PNGs, compares them and writes the diff PNG; median of 10 runs):

| image | blood-pixel | pixelmatch CLI (Node) | ratio |
|---|---:|---:|---:|
| 1080p, identical | 31 ms | 230 ms | 7.4× |
| 1080p, small change | 37 ms | 280 ms | 7.5× |
| 1080p, unrelated | 46 ms | 281 ms | 6.1× |
| 4K, identical | 99 ms | 604 ms | 6.1× |
| 4K, small change | 111 ms | 566 ms | 5.1× |
| 4K, unrelated | 136 ms | 700 ms | 5.1× |

Much of this gap comes from Node start-up and pngjs, not from the comparison itself. Peak memory
was 27–104 MB for blood-pixel and 125–279 MB for the Node CLI.

**Core only** (pre-decoded RGBA, timed inside each process, diff image drawn to memory):

| image | blood-pixel | pixelmatch, 1st call | pixelmatch, warm JIT | warm / blood |
|---|---:|---:|---:|---:|
| 1080p identical | 3.4 ms | 8.1 ms | 5.0 ms | 1.46× |
| 1080p small change | 7.8 ms | 24.7 ms | 14.3 ms | 1.85× |
| 1080p unrelated | 15.7 ms | 32.9 ms | 22.6 ms | 1.44× |
| 4K identical | 12.7 ms | 23.8 ms | 20.3 ms | 1.60× |
| 4K small change | 31.1 ms | 78.1 ms | 63.6 ms | 2.05× |
| 4K unrelated | 46.0 ms | 91.7 ms | 79.6 ms | 1.73× |

What this shows and doesn't show:

* The comparison core is 1.4–2.1× faster than pixelmatch with a warm JIT, single-threaded on both
  sides. That's well short of a 5× goal; the code has no SIMD and no parallelism yet.
* The **WebAssembly build was not faster** than pixelmatch in Node. In single calls it took about
  the same time or up to 1.8× longer (for example 222 ms against 124 ms on 4K with a small
  change), so its value is portability, not speed.
* PNG decoding (`std.compress` inflate) is now most of blood-pixel's end-to-end time: about
  22–26 ms for two 1080p images.
* Only synthetic pages were measured, not real browser screenshots or a 1,000-pair batch.

## License

MIT, see [LICENSE](LICENSE). The comparison rules follow pixelmatch (ISC, © 2025 Mapbox); its
notice is included in LICENSE.
