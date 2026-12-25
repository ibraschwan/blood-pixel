// Times pixelmatch's core on pre-decoded RGBA inside one Node process.
// Usage: node pixelmatch_core.mjs A.rgba B.rgba W H [warm_iterations]
// Prints JSON: {"diff": N, "cold_us": first call, "warm_us": median of later calls}.
import fs from 'fs';
import path from 'path';
import {pathToFileURL} from 'url';

const dir = process.env.PIXELMATCH_DIR;
const pixelmatch = (await import(pathToFileURL(path.join(dir, 'pixelmatch', 'index.js')).href)).default;
const [a, b, w, h, iters = '10'] = process.argv.slice(2);
const img1 = new Uint8Array(fs.readFileSync(a));
const img2 = new Uint8Array(fs.readFileSync(b));
const W = +w, H = +h;
const out = new Uint8Array(W * H * 4);
let t = process.hrtime.bigint();
const diff = pixelmatch(img1, img2, out, W, H, {});
const cold = Number(process.hrtime.bigint() - t) / 1000;
const warm = [];
for (let i = 0; i < +iters; i++) {
  t = process.hrtime.bigint();
  pixelmatch(img1, img2, out, W, H, {});
  warm.push(Number(process.hrtime.bigint() - t) / 1000);
}
warm.sort((x, y) => x - y);
console.log(JSON.stringify({diff, cold_us: Math.round(cold), warm_us: Math.round(warm[warm.length >> 1])}));
