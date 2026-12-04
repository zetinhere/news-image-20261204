# news-image-20261204 — The World Today: Friday 4 December 2026

[![make.fun](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/zetinhere/news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/zetinhere/news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204)

A make.fun bounty entry. A pure Python 3.13 standard-library program that
draws a 1024x1024 Friday broadsheet summing up the world's news of
Friday 4 December 2026 and writes it to `/output/entry.png`.

## What the image shows

- Masthead naming the day: **FRIDAY 4 DECEMBER 2026**.
- Lead: Kyiv declares a day of mourning as Russian strikes enter a third
  day, and a winter storm floods 20,000 tents in Gaza.
- A world map with seven numbered pins (Kyiv, Gaza, Beijing, Khartoum,
  New Delhi, Geneva, Washington) and a "day in numbers" rail.
- Six featured stories: the UAE quits the Sudan Quad; the strongest
  El Nino ever recorded; the Nobel Peace Prize committee row; Kim Jong Un
  ends his state visit to China; India's women's-reservation and
  delimitation bills; Gukesh draws game 7 of the World Chess Championship.
- "Also today": 16 further stories, from the 5.5 quake in Turkey to the
  RBI's rate decision and the ADB's $350M package for Bangladesh.

Every story was first reported on 4 December 2026; events from 2-3
December are dated in the text.

## How it works

No network, no fonts, no image libraries: a small rasterizer and a
hand-defined 6x7 bitmap font render every word exactly as written, and a
zlib PNG encoder writes the file, so two runs produce byte-identical PNGs
(32,812 bytes, well under the 1 MiB limit).

Run it:

```
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

## License

MIT. See LICENSE.
