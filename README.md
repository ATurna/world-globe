# World Globe

An interactive 3D globe showing every national capital, the world's largest cities, economic centers and trade routes.

## Features
- Spin and zoom the globe
- Click a city for population, GDP, GDP per capita, live local time and key industries
- Click an industry to highlight every city that has it
- Toggle major cities, capitals, economic hubs and trade routes
- Zoom in to see labels for capitals and major cities nearby
- Click a trade route to frame it and see its distance; the selected city's or route's links are highlighted
- Live day/night terminator with city lights on the night side
- Click empty globe (or press Esc) to deselect

## How to run
Open `index.html` in any modern browser, or use the live link below.

## Data
City, country and trade-route data lives in `data.js` (kept next to `index.html`). The value assigned to `window.GLOBE_DATA` must stay valid JSON. Every figure is an approximate estimate for illustration.

After editing the data, check it with:

```
python3 tools/validate_data.py
```

## Live demo
(https://aturna.github.io/world-globe/)