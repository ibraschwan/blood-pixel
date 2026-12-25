// pixelmatch-compatible wrapper around blood_pixel.wasm (built from src/wasm.blood).
//
//   import {load} from './blood-pixel.mjs';
//   const match = await load(fs.readFileSync('blood_pixel.wasm'));
//   const n = match(img1, img2, output, width, height, {threshold: 0.1});
//
// Same arguments and result as pixelmatch(img1, img2, output, width, height, options) for the
// options threshold, alpha, includeAA, diffMask and checkerboard. Custom colors are not exposed.
export async function load(bytes) {
  const {instance} = await WebAssembly.instantiate(bytes, {});
  const e = instance.exports;
  if (e.__wasm_call_ctors) e.__wasm_call_ctors();
  let cap = 0, base = 0;
  function reserve(n) {
    if (n <= cap) return;
    if (cap) e.blood_free(base, cap * 3);
    base = e.blood_alloc(n * 3, 16) >>> 0;
    if (!base) throw new Error('blood_alloc failed');
    cap = n;
  }
  return function match(img1, img2, output, width, height, options = {}) {
    const n = width * height * 4;
    if (img1.length !== n || img2.length !== n || (output && output.length !== n)) {
      throw new Error('Image data size does not match width/height.');
    }
    reserve(n);
    const mem = new Uint8Array(e.memory.buffer);
    mem.set(img1, base);
    mem.set(img2, base + n);
    const flags = (options.includeAA ? 1 : 0) | (options.diffMask ? 2 : 0) | (options.checkerboard === false ? 4 : 0);
    // pixelmatch only writes the pixels it draws, so start from the caller's output contents.
    if (output) mem.set(output, base + 2 * n);
    const out = output ? base + 2 * n : 0;
    const diff = e.blood_pixel_match(base, n, base + n, n, out, output ? n : 0, width, height,
      options.threshold ?? 0.1, options.alpha ?? 0.1, flags);
    if (output) output.set(new Uint8Array(e.memory.buffer, base + 2 * n, n));
    return Number(diff);
  };
}
