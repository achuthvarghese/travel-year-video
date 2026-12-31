---
name: travel-year-video
description: Turns a Google Maps Timeline export (location-history.json, Timeline.json or a Takeout zip) into an animated vertical travel video for Reels, Shorts or Status, with a 3D satellite map, routes, flights, place names, weather, totals, sound and cover images. Use whenever someone wants a year-in-travel, travel recap, trip map animation or "my year on a map" video, or shares a Timeline or location history file and wants something visual, even if they do not say "video".
---

# Travel year video

Everything runs through one tool, `scripts/make.py`. It finds the person's homes, trips, flights and stops by itself, so the work here is asking the right things, fixing names, and showing samples before the slow render.

Tell the person in plain words what is happening. They may never have seen a terminal; do not mention file formats or commands unless they ask.

## 1. Get the file

Ask for the Timeline export if it is not attached. Read `references/getting-the-file.md` and give the steps for their phone. A Google Takeout zip usually holds only settings; `analyze` says `NO_LOCATION_DATA` then, and the person needs the export from the phone itself.

Run `python3 scripts/make.py check --dir WORK`. If it prints `MAP_BLOCKED`, the map cannot be drawn: ask the person to allow `gibs.earthdata.nasa.gov` (and `archive-api.open-meteo.com` for weather) as described in that reference file, and do not try to get around the block. Weather is optional: `WEATHER_LIMIT` or `WEATHER_BLOCKED` only means the video has no temperatures for now.

## 2. Ask the first questions

Ask together, with the question tool if there is one. Skip whatever they already said.

1. Which year, or their complete history in one video? (default: the latest full or current year)
2. How long? 30 seconds (Status, quick Reel) or 60 seconds (more trips get their own title). A complete history usually needs 90 to 150 seconds; warn that some apps cut long videos
3. A name or handle on screen, or none?
4. Which city name should stand for home? Explain that the exact home is never shown.

Also settle silently: time zone (from the person's locale), km or miles, °C or °F.

## 3. Find the trips

```bash
python3 scripts/make.py analyze FILE --year 2026 --tz Asia/Kolkata --dir WORK
```

For the complete history, use `--all` in place of `--year 2026`. Dates then show their year, the timeline at the top shows years, and `length` in the config should go up to suit.

This writes `WORK/config.json`, which controls everything (all fields: `references/config.md`).

**Fix the names before showing them.** Names come from the nearest listed town, so they are often a suburb or village nobody would recognise. Use each stop's coordinates and what you know: an airport suburb becomes the city, a spot beside a famous sight becomes that sight. Look a coordinate up if unsure; do not guess, because the person was there and will notice. Give trips short titles people would say ("The Alps", "Ladakh", "Japan"). Edit names in `bases`, `trips[].title`, `trips[].stops[].name` and `trips[].flights[].to`.

Then show the person a short list of trips with dates and ask what to rename, add or leave out (`show: true / false / "auto"`). Mention layover countries: they are not counted unless the person wants them.

Check claims you write in captions. For example, `runs` counts one-way journeys between two homes, so 40 runs is about 20 round trips.

## 4. Show samples and let them choose

Samples are drawn from the person's own trips. Make each set, look at the picture yourself, then send it. Send the `.mp4` too for openings and endings, since the movement is the point.

```bash
python3 scripts/make.py samples openings --dir WORK
python3 scripts/make.py samples looks    --dir WORK
python3 scripts/make.py samples prints   --dir WORK   # only if they like print dots: seven colour sets
python3 scripts/make.py samples weather  --dir WORK
python3 scripts/make.py samples endings  --dir WORK
```

| Section | Choices | Field |
|---|---|---|
| Opening | action words, Earth as the zero, map inside the numbers, route draws the year, departure board, simple title | `opening.style`: words, globe, numbers, route, board, title |
| Map look | satellite, neon night, vintage paper, black and white, sunset, monsoon, blueprint, clean white, print dots, route map, heatmap, satellite flyover | `look`: satellite, neon, vintage, noir, sunset, monsoon, blueprint, clean, print, trail, heat, flyover |
| Weather | in the distance line, card at the top, on the place labels, none | `weather`: line, card, pins, off |
| Ending | year wheel with flags, globe, one number at a time, travel pass, trip by trip | `ending.style`: wheel, globe, beats, ticket, bars |
| Sound | light, full (adds a note at each place), off | `sounds`: light, full, off |

Recommend one combination and say why. `heat` suits people who repeat the same road often, because it glows brighter each time. The fine dots of `print` can blur after an app compresses the video. The `trail` look needs `raw.githubusercontent.com`; its roads are main roads only and may sit slightly beside the route. Offer opening words too: DRIVE, RIDE, FLY, CLIMB, SAIL and REPEAT each act out their meaning; any other word slams in. Three to five words work best. Ask for the two ending lines, and suggest a few built from their real totals.

If someone wants it quick, skip the samples and use the defaults (words, satellite, line, wheel, light).

## 5. Preview, then final

```bash
python3 scripts/make.py plan    --dir WORK   # seconds: timing and which trips lost their title
python3 scripts/make.py still   --dir WORK   # contact sheet; look at it before rendering
python3 scripts/make.py preview --dir WORK   # low resolution, with sound unless sounds is off
```

Look at `sheet.jpg` for clipped names, a wrong country or an empty stretch, and fix `config.json` first. Send `preview.mp4` and say it is low resolution. You cannot hear sound, so ask them to listen.

Make the final only after a clear yes, because it takes several minutes and changes are cheaper before it:

```bash
python3 scripts/make.py final --dir WORK     # 1080 x 1920
python3 scripts/make.py cover --dir WORK     # two cover images
```

Run long commands in the foreground with a generous time limit, or in the background and wait. Files in `WORK/cache` are reused, so repeats are much faster.

Finish with a caption that uses only real numbers from the config, a few hashtags, and how to post: turn on high-quality uploads, add a song on top and keep it low for the first three seconds.

## Privacy

A Timeline file shows where someone lives and when they are away. The tool leaves out points within 3.5 km of every place with many nights or long stays (`hide`, `hide_km`); check that home is really covered. Never put the file, `config.json` or `cache` in a repository or a shared page. Before they post, mention that travel dates and city names are visible.

## If something goes wrong

Read `references/troubleshooting.md`. To try the tool without real data, `scripts/make_demo.py lisbon demo.json` writes an invented traveller.
