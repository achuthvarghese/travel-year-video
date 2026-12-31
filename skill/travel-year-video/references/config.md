# config.json

`analyze` writes this file. Change it, then run any other command again.

| Field | Meaning |
|---|---|
| `year`, `tz` | year shown, and home time zone used for all dates |
| `range` | written by `analyze --all`: first and last moment of a complete history. Leave it as it is |
| `length` | target seconds, normally 30 or 60, and 90 to 150 for a complete history. The result lands about half a second under |
| `units`, `temperature` | `km` or `mi`; `C` or `F` |
| `look` | `satellite`, `neon`, `vintage`, `noir`, `sunset`, `monsoon`, `blueprint`, `clean`, `trail` (roads, rivers and towns; downloads Natural Earth once from raw.githubusercontent.com), `heat` (often-used roads glow brighter), `flyover` (satellite with an orange line), `print` (more print colours: `print-navy`, `print-pink`, `print-marigold`, `print-news`, `print-violet`, `print-night`) |
| `accent` | main colour as hex. Left at the default yellow, each look uses its own colour (red in `vintage` and `noir`, blue in `clean`, …) |
| `handle` | name or handle to show, for example `"@name"`. Leave out for none |
| `opening.style` | `words`, `globe`, `numbers`, `route`, `board`, `title` |
| `opening.words` | up to 6 words for `words` |
| `opening.line1`, `line2` | the title, for example `2026` and `In motion` |
| `opening.board` | place names for the departure board, up to 9 letters each |
| `ending.style` | `wheel`, `globe`, `beats`, `ticket`, `bars` |
| `ending.line1`, `line2` | the two closing lines. An empty string hides a line |
| `sounds` | `light`, `full`, `off` |
| `weather` | `line`, `card`, `pins`, `off` |
| `hide`, `hide_km` | private spots, and how far around each one is left out |
| `bases` | home cities (one or two). `lat`/`lon` is where the label sits: use the city centre, never the home |
| `runs` | times of one-way journeys between two homes; the count shows on screen |
| `trips[].show` | `true` always gets a title, `"auto"` may lose it if time is short, `false` never. Every route is still drawn |
| `trips[].title` | short name shown above the place |
| `trips[].short` | optional other name for the closing wheel, for example `Japan 2024` when a place appears twice |
| `trips[].stops[]` | `name`, `date`, `lat`, `lon`, `cc` (country), `layover`, `show` |
| `trips[].flights[].to` | name shown when landing |
| `stats` | totals on the ending: `km`, `places`, `countries`, and `third` (any number with a label) |

## Working words

Drive, Road, Run, Race, Train speed in. Ride, Bike, Cycle roll on wheels. Fly, Soar lift off. Climb, Hike, Trek go up steps. Sail, Swim, Surf, Dive, Cruise ride a wave. Repeat, Again multiply. Any other word slams in.

## Fitting the time

`plan` prints the pace. Trips on `"auto"` lose their title, smallest first, until each scene is long enough to read. If a trip the person cares about is dropped, set it to `true`, or use 60 seconds.
