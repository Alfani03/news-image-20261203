# news-image-20261203 — 3 December 2026 in one image

[![news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/Alfani03/news-image-20261203/rank.svg)](https://make.fun/bounty/news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/Alfani03/news-image-20261203/reward.svg)](https://make.fun/bounty/news-image-20261203)

<!-- SPDX-License-Identifier: MIT -->

A newspaper-style front page that sums up Thursday 3 December 2026:
Russian strikes kill 24 across Ukraine (drone damages the German embassy
in Kyiv), Kim Jong Un ends his first state visit to China in Tianjin,
November 2026 becomes the first month ever past +2°C above pre-industrial
levels, at least 224 migrants die off Mauritania, and the US Senate sends
the Epstein files bill to Trump.

## How it works

`main.py` (Python 3.13, standard library only) draws a 1024×1024 image
into a pixel buffer with a built-in 5×7 bitmap font and encodes it as a
deterministic PNG — no network, no timestamps, no randomness. Every run
writes byte-identical output.

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py   # writes out/entry.png
```

Verified: two runs write identical bytes (sha256
`ee22aceb52b7353eb92db937d0a587fd3dbd39517b7aa38311344dafab4c50b1`),
19,840 bytes, 1024×1024, under the 1 MiB cap.

## Sources

BBC, Reuters, AFP / Copernicus Climate Change Service, KCNA.
