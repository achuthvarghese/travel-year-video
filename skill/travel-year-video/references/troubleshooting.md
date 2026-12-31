# Troubleshooting

| Message or symptom | What to do |
|---|---|
| `NO_LOCATION_DATA` | The file has no places in it, usually a Takeout zip. Export from the phone instead |
| `NOT_ENOUGH_DATA` | The message lists points per year. Pick a year that has data |
| `MAP_BLOCKED` | The person must allow `gibs.earthdata.nasa.gov`. Do not look for another route |
| `WEATHER_LIMIT` | The free service allows a limited number of requests a day. Wait, or set `weather` to `off`. What was already downloaded is kept, so the next run only asks for the rest. The tool waits 30 minutes before asking again |
| No roads in the `trail` look | Allow `raw.githubusercontent.com`, then run the command again |
| Wrong home city | Edit `bases`. For someone who moved during the year, keep both homes |
| Many small trips, or none | Run `analyze` again with `--away 40` or `--away 100` (km from home that counts as a trip). This rewrites `config.json` |
| A flight drawn as a road, or the reverse | Flights are gaps over 150 km faster than 170 km/h, or over 450 km with no points between. Add or remove the stop around it, or explain that the phone recorded nothing there |
| A country looks wrong | Countries come from Natural Earth's de facto borders. Correct `cc` in the stop and `stats.countries` |
| Place names overlap or are clipped | Shorten the name, or set `show: false` on the less important stop |
| Distance seems off | It is the recorded path plus straight lines for flights. Say "about" |
| Render part failed | Run the same command again; maps are already cached |
| Accents or non-Latin names show as boxes | The fonts cover Latin letters. Write the name in Latin script |
