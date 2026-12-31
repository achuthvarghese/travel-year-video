# Getting the Timeline file

Google keeps Timeline on the phone, so it has to be exported there. Menu names change now and then; if they do not match, search Google Maps Help for "export Timeline".

**iPhone:** Google Maps, profile picture, Settings, Location & Privacy (some versions: Personal content), Export Timeline data, Save to Files. The file is `location-history.json`.

**Android:** phone Settings, Location, Location services, Timeline, Export Timeline data. The file is `Timeline.json`.

**Google Takeout** (takeout.google.com) now usually holds only settings and a note about encrypted backups. Exports made before the 2024 change can still hold the full history (`Records.json` or monthly files); the tool reads those too.

**Changed phones?** Older trips may only be in a backup. In Google Maps, Timeline, the cloud icon lists backups that can be imported. Do this before exporting, and never delete a backup first.

# Allowing the map and weather sites

Claude's workspace can only reach sites on its allowed list. In claude.ai on the web: Settings, Capabilities, network access, additional allowed domains. Add:

- `gibs.earthdata.nasa.gov` for the NASA map (required)
- `archive-api.open-meteo.com` for weather (optional)
- `raw.githubusercontent.com` for the roads in the `trail` map look (optional)

On a work plan an admin does this. If the change has no effect in the current chat, start a new one. The tool also needs the npm and pip package registries, which are normally allowed.
