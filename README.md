# World & Globe Clock

Live time in 86 cities on a flat world map and on a 3D globe you can spin, lit by where the sun really is right now.

## Why I built it

I work with people across many time zones, and a list of clocks doesn't show you at a glance who is awake. I wanted one screen where you can see daylight sweep across the world and read any city's time without doing the maths. The globe version came next, so you can turn the world and look at any region up close.

## What it does

- **Two views of the same live data:** a full-screen flat map (World Clock) and a 3D globe you drag to spin (Globe Clock).
- **Real day and night:** the shading comes from the sun's actual position, computed every minute. It's brightest under the noon sun, with a golden band at sunrise and sunset, and twilight deepening into night.
- **Sky strip (World Clock):** a sun sits over the lit part of the world and moons over the dark parts. The strip continues the map's own lighting, so it stays correct through the seasons.
- **86 cities, readable labels:** time boxes are laid out so none overlap, with connector lines in crowded areas. Each box shows the city's weekday when it differs from yours.
- **Fits any screen:** the map stretches to fill wide monitors and the globe fills 90% of the window. Text and icons are never stretched.
- **Globe controls:** drag to spin (it keeps turning a little when you let go), scroll to zoom, double-click to fly home. Hover over a country to see its name, or over a city dot for its full details.
- **Accurate borders:** country outlines use Natural Earth's India point-of-view data, so India appears with its official boundary.
- **Works offline:** plain HTML files, no server, no build step, no API keys.

## How AI is used

No AI model runs inside the apps. AI was the build tool.

I built both apps with **[Claude Code](https://claude.com/claude-code)**, Anthropic's coding agent (Claude Opus models), working through them in conversation. I set the direction and made the design calls, for example:
- the sun-and-moon sky strip
- stronger day/night contrast
- tighter time boxes
- which India boundary data to use

Claude Code wrote and tested the code:
- **Sun position:** the subsolar-point calculation, which finds where on Earth the sun is overhead.
- **Lighting:** shading for every pixel, based on how high the sun is at that point.
- **Label layout:** the algorithm that places time boxes without overlaps.
- **The globe:** the D3 orthographic globe and its controls.
- **The map-data script:** `tools/build_countries.py`, which shrinks 13 MB of outlines without opening gaps between neighbouring countries.

It checked its own work by rendering the pages in a real browser and inspecting the screenshots, for example testing the lighting for June, March and November.

## Tech stack

- HTML, CSS and JavaScript, with no framework and no build step
- SVG for the flat map, Canvas 2D for the globe
- [D3.js](https://d3js.org) 7.9: the orthographic projection and spherical geometry
- [Natural Earth](https://www.naturalearthdata.com) 1:10m country outlines (public domain)
- Python 3 (standard library only) for the map-data script
- `Intl.DateTimeFormat` with IANA time zones, so daylight-saving changes are handled automatically

## Screenshots

| World Clock | Globe Clock |
|---|---|
| ![World Clock: flat map with day/night lighting and the sun-and-moon sky strip](screenshots/world-clock.png) | ![Globe Clock: 3D globe with city times](screenshots/globe-clock.png) |
| ![Globe Clock zoomed in on South Asia](screenshots/globe-zoom.png) | ![Globe Clock hover details for a city](screenshots/globe-hover.png) |

## How to run it locally

1. Clone the repo:
   ```bash
   git clone https://github.com/<your-username>/world-globe-clock.git
   cd world-globe-clock
   ```
2. Open `world-clock/index.html` or `globe-clock/index.html` in Chrome, Edge or Firefox. That's it: there's nothing to install.
3. Optional: to run it in its own window like a desktop app, start Chrome in app mode:
   ```bash
   chrome --app="file:///<path-to-repo>/globe-clock/index.html" --start-maximized
   ```
4. Optional: to change the cities or your home city, edit the `CITIES` list and the `HOME` setting near the top of the script in each `index.html`.
5. Optional: to rebuild the globe's country outlines:
   ```bash
   cd tools
   curl -LO https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_10m_admin_0_countries_ind.geojson
   python build_countries.py ne_10m_admin_0_countries_ind.geojson ../globe-clock/vendor/countries-fine.js WORLD_FINE 0.025
   python build_countries.py ne_10m_admin_0_countries_ind.geojson ../globe-clock/vendor/countries-fast.js WORLD_FAST 0.12
   ```

## What I'd build next

- **Pick cities in the app:** search for and add cities, and set your home city, without editing code. Choices would be saved in the browser.
- **One shared core:** both apps keep their own copy of the city list and the sun maths. I'd move them into one shared module.
- **The real moon:** show the moon's actual position and phase, instead of a moon icon over the night side.
- **Better on phones:** pinch-to-zoom on the globe, and installing it to the home screen as a web app.
- **Meeting planner:** pick a time in one city and see where everyone else is awake.

## Author

Rupinder Singh Saini, [linkedin.com/in/byrupinder](https://linkedin.com/in/byrupinder)

Licensed under the [MIT License](LICENSE). Third-party notices are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
