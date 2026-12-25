// Reference runner: the real pixelmatch + pngjs, used by the black-box tests and benchmarks.
// Usage: node pm_ref.mjs match A.png B.png OUT.png|- OPTIONS_JSON   -> prints {"diff":N}
//        node pm_ref.mjs decode IN.png OUT.rgba                     -> prints WxH
//        node pm_ref.mjs pixels A.png B.png                         -> prints "same" or "differ"
// PIXELMATCH_DIR points at a node_modules folder holding pixelmatch and pngjs.
import fs from 'fs';
import path from 'path';
import {createRequire} from 'module';
import {pathToFileURL} from 'url';

const dir = process.env.PIXELMATCH_DIR;
if (!dir) { console.error('set PIXELMATCH_DIR to a node_modules folder with pixelmatch and pngjs'); process.exit(3); }
const require = createRequire(path.join(dir, 'x.js'));
const {PNG} = require('pngjs');
const pixelmatch = (await import(pathToFileURL(path.join(dir, 'pixelmatch', 'index.js')).href)).default;

const [cmd, ...args] = process.argv.slice(2);
if (cmd === 'match') {
  const [a, b, out, opts] = args;
  const i1 = PNG.sync.read(fs.readFileSync(a));
  const i2 = PNG.sync.read(fs.readFileSync(b));
  const diff = out !== '-' ? new PNG({width: i1.width, height: i1.height}) : null;
  const n = pixelmatch(i1.data, i2.data, diff ? diff.data : null, i1.width, i1.height, JSON.parse(opts || '{}'));
  if (diff) fs.writeFileSync(out, PNG.sync.write(diff));
  console.log(JSON.stringify({diff: n}));
} else if (cmd === 'decode') {
  const img = PNG.sync.read(fs.readFileSync(args[0]));
  fs.writeFileSync(args[1], img.data);
  console.log(`${img.width}x${img.height}`);
} else if (cmd === 'pixels') {
  const i1 = PNG.sync.read(fs.readFileSync(args[0]));
  const i2 = PNG.sync.read(fs.readFileSync(args[1]));
  console.log(i1.width === i2.width && i1.height === i2.height && Buffer.compare(i1.data, i2.data) === 0 ? 'same' : 'differ');
}
