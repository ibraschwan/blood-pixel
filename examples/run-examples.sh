#!/bin/sh
# Compares the example screenshots and writes examples/diff.png.
cd "$(dirname "$0")"
BIN=${BIN:-../blood-pixel}
$BIN before.png after.png -o diff.png; echo "exit status $? (1 = images differ)"
$BIN before.png after.png --json
$BIN before.png after.png --threshold 0 --include-aa --regions 3
