# blood-pixel benchmark results

Part 1: each CLI reads two PNGs, compares them with default options (threshold 0.1, anti-aliasing detection on) and writes a diff PNG. Every output was checked: same different-pixel count as pixelmatch and a pixel-identical diff image. Node start-up (~30–40 ms) is part of the pixelmatch time; Blood binaries start in ~1 ms.


## Environment

- **date_utc**: 2026-12-25T09:13:28Z
- **load_average_1_5_15min**: 7.17 8.57 9.00
- **os**: Darwin 27.0.0 arm64
- **python**: 3.9.6
- **blood**: blood 0.0.22 (#609f4152, store vintage #97d9c993)
- **cpu**: Apple M5
- **cores**: 10
- **ram_bytes**: 34359738368
- **node**: v26.11.0
- **pixelmatch**: 7.2.0
- **pngjs**: 7.0.0

## Results


#### end to end, fhd 1920x1080, same (0 different pixels)

| tool | median wall | min–max wall | median CPU | peak RSS | vs fastest | status |
|---|---:|---:|---:|---:|---:|---|
| blood-pixel | 31.2 ms | 29.0 ms–33.0 ms | 29.1 ms | 27.0 MB | 1.00× | ok |
| pixelmatch CLI (node) | 229.9 ms | 201.7 ms–277.7 ms | 253.8 ms | 125.2 MB | 7.37× | ok |

#### end to end, fhd 1920x1080, small (1282 different pixels)

| tool | median wall | min–max wall | median CPU | peak RSS | vs fastest | status |
|---|---:|---:|---:|---:|---:|---|
| blood-pixel | 37.3 ms | 35.4 ms–149.3 ms | 34.6 ms | 27.6 MB | 1.00× | ok |
| pixelmatch CLI (node) | 279.6 ms | 240.7 ms–351.7 ms | 307.2 ms | 127.3 MB | 7.50× | ok |

#### end to end, fhd 1920x1080, full (121112 different pixels)

| tool | median wall | min–max wall | median CPU | peak RSS | vs fastest | status |
|---|---:|---:|---:|---:|---:|---|
| blood-pixel | 45.8 ms | 39.3 ms–51.7 ms | 42.9 ms | 28.6 MB | 1.00× | ok |
| pixelmatch CLI (node) | 280.9 ms | 224.4 ms–357.8 ms | 312.2 ms | 128.1 MB | 6.13× | ok |

#### end to end, 4k 3840x2160, same (0 different pixels)

| tool | median wall | min–max wall | median CPU | peak RSS | vs fastest | status |
|---|---:|---:|---:|---:|---:|---|
| blood-pixel | 98.7 ms | 92.8 ms–120.1 ms | 94.9 ms | 98.5 MB | 1.00× | ok |
| pixelmatch CLI (node) | 603.7 ms | 543.3 ms–751.6 ms | 631.1 ms | 277.5 MB | 6.11× | ok |

#### end to end, 4k 3840x2160, small (3134 different pixels)

| tool | median wall | min–max wall | median CPU | peak RSS | vs fastest | status |
|---|---:|---:|---:|---:|---:|---|
| blood-pixel | 111.2 ms | 107.2 ms–116.5 ms | 107.6 ms | 99.8 MB | 1.00× | ok |
| pixelmatch CLI (node) | 566.0 ms | 551.4 ms–704.9 ms | 613.2 ms | 278.4 MB | 5.09× | ok |

#### end to end, 4k 3840x2160, full (445145 different pixels)

| tool | median wall | min–max wall | median CPU | peak RSS | vs fastest | status |
|---|---:|---:|---:|---:|---:|---|
| blood-pixel | 136.0 ms | 120.7 ms–162.5 ms | 129.3 ms | 104.2 MB | 1.00× | ok |
| pixelmatch CLI (node) | 699.8 ms | 579.6 ms–818.5 ms | 723.6 ms | 279.3 MB | 5.14× | ok |

## Part 2: core comparison on pre-decoded RGBA (median of 10 processes, microseconds)

Includes drawing the diff image into memory; excludes file I/O and PNG coding.

| case | different px | blood-pixel | pixelmatch cold (1st call) | pixelmatch warm (median of 10 calls) | warm / blood |
|---|---:|---:|---:|---:|---:|
| fhd same | 0 | 3426 | 8106 | 5014 | 1.46× |
| fhd small | 1282 | 7760 | 24744 | 14334 | 1.85× |
| fhd full | 121112 | 15746 | 32900 | 22648 | 1.44× |
| 4k same | 0 | 12695 | 23808 | 20254 | 1.60× |
| 4k small | 3134 | 31112 | 78106 | 63636 | 2.05× |
| 4k full | 445145 | 45988 | 91704 | 79621 | 1.73× |
