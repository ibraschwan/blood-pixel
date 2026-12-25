// The WebAssembly build must give the same counts and diff images as pixelmatch.
// Usage: PIXELMATCH_DIR=... node tests/test_wasm.mjs blood_pixel.wasm A.rgba B.rgba W H [...more quads]
import fs from 'fs';
import path from 'path';
import {pathToFileURL} from 'url';
import {load} from '../wasm/blood-pixel.mjs';

const pixelmatch = (await import(pathToFileURL(path.join(process.env.PIXELMATCH_DIR, 'pixelmatch', 'index.js')).href)).default;
const [wasm, ...rest] = process.argv.slice(2);
const match = await load(fs.readFileSync(wasm));
let fails = 0, checks = 0;
for (let i = 0; i < rest.length; i += 4) {
  const a = new Uint8Array(fs.readFileSync(rest[i])), b = new Uint8Array(fs.readFileSync(rest[i + 1]));
  const w = +rest[i + 2], h = +rest[i + 3];
  for (const opts of [{}, {threshold: 0}, {includeAA: true}, {diffMask: true}, {checkerboard: false, threshold: 0.3}]) {
    const o1 = new Uint8Array(w * h * 4), o2 = new Uint8Array(w * h * 4);
    const t0 = performance.now();
    const ours = match(a, b, o1, w, h, opts);
    const t1 = performance.now();
    const ref = pixelmatch(a, b, o2, w, h, opts);
    const t2 = performance.now();
    checks++;
    const same = ours === ref && Buffer.compare(o1, o2) === 0;
    if (!same) { fails++; console.log(`MISMATCH ${rest[i]} ${JSON.stringify(opts)}: wasm ${ours}, pixelmatch ${ref}`); }
    if (Object.keys(opts).length === 0) console.log(`${path.basename(rest[i])} ${w}x${h}: ${ours} px, wasm ${(t1 - t0).toFixed(1)} ms, pixelmatch ${(t2 - t1).toFixed(1)} ms (single call each)`);
  }
}
console.log(fails ? `FAILED ${fails} of ${checks}` : `ok: ${checks} wasm checks match pixelmatch`);
process.exit(fails ? 1 : 0);
