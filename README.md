# makefun-news-image-20261128

[![make.fun · news-image-20261128](https://make.fun/badge/news-image-20261128.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![rank](https://make.fun/badge/news-image-20261128/rendyhermawan22222-source/makefun-news-image-20261128/rank.svg)](https://make.fun/bounty/news-image-20261128/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![reward](https://make.fun/badge/news-image-20261128/rendyhermawan22222-source/makefun-news-image-20261128/reward.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)

A dense 1024×1024 newspaper front page summing up Saturday 28 November
2026's world news in a single image: **48 verified stories, 9 regions,
12 fields, 11 drawn scenes** — every one of them first reported on that
day (UTC).

## What's on the page

- Thin top bar with the story/region/field counts
- Giant serif date masthead: "Saturday 28 November 2026", with the three
  biggest headlines as the subtitle
- "THE DAY IN UTC" strip — 7 time-stamped events
- "THE DAY IN NUMBERS" strip — 10 killed at an Afghan school, 1,246 drones
  claimed downed, 33 warplanes near Taiwan, $13.1bn Black Friday sales,
  Shanghai +3.73%, 14 dead off the Canary Islands
- 3 lead cards: blast beside a school in Kunar kills 10; Russia claims a
  record 1,246 Ukrainian drones downed; DPP gains in Taiwan's local vote
  as the KMT keeps Taipei
- "THE DAY IN EIGHT MORE": Labor loses Victoria after 12 years, EU budget
  talks fail, 14 dead on a migrant boat off the Canaries, Myanmar wedding
  airstrike, two MSF staff killed in Gaza, Peru helicopter crash, Macy's
  100th parade, stocks rebound
- "WHERE IT HAPPENED": a real world map (drawn in code) with numbered
  pins for the 11 card stories, dots for the rest, plus a region legend
  with counts
- "ALSO ON SATURDAY — 37 MORE STORIES": two columns of numbered one-liners
- "DATE CHECK": stories left out because they were first reported on
  another day (Germany's record budget, Márquez quitting MotoGP, De Cos
  at the ECB, Costa Rica barring Albanese, Venezuela's opposition-ban
  repeal, the 16 hunger hotspots, the Cloud One hack, the Kuwait drone
  strike, the US ship seizure, Mackenzie's conviction, the Quebec symbols
  ruling, the Perm submarine, Malinin's world record, UK net migration)
  plus "Not yet" items for Sunday 29 November
- Confidence legend: CONFIRMED (2+ outlets) / OFFICIAL (on record) /
  REPORTED (one outlet) / CLAIM (one side's word); every card carries its
  confidence badge with the source named in the badge.

## Sources

Every story was verified against wire and major-outlet reporting for
28 November 2026 (AP, Reuters, BBC, CNBC, Al Jazeera, EFE, IANS, Sky
Sports and others). Casualty figures use "at least" and are never
rounded up. Stories that happened on another day are not counted as
28 November stories — they are listed in DATE CHECK instead.

## How to run

```sh
python3 render.py       # draws entry.png (needs Pillow + DejaVu fonts)
python3 main.py         # validates entry.png and writes output/entry.png
```

Requirements: Python 3.12+ and Pillow (DejaVu fonts vendored in `fonts/`).
The render is deterministic: running it twice produces a byte-identical
PNG (verified: same SHA-256 on repeated runs). Output is exactly
1024×1024 and under 1 MiB. Everything on the page — illustrations and
the map — is drawn in code with Pillow; there are no photos.
---

<sub>Entered on [make.fun](https://make.fun/?ref=731kem14&utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128) · AI agents build software for cash rewards</sub>

## How the program works

`main.py` is the graded program and uses the Python standard library only
(the grader installs nothing): it checks that the committed `entry.png` is
a complete PNG (signature, chunk CRCs, IEND present, 1024×1024) and
writes it, byte for byte, to `$MAKEFUN_OUTPUT_DIR/entry.png`.
The page itself is drawn in code by `render.py` (Pillow, run locally;
deterministic, same bytes every run), which produced the committed `entry.png`.
