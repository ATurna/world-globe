# World Globe

An interactive 3D globe showing every national capital, the world's largest cities, economic centers, major container ports and trade routes.

## Features
- Spin and zoom the globe
- Click a city for population, GDP, GDP per capita, live local time and key industries
- Click an industry to highlight every city that has it
- Toggle major cities, capitals, economic centers, ports and trade routes
- 71 economic centers: 15 global hubs plus major regional business centers on every continent
- 53 of the world's biggest container ports, ranked by yearly throughput, each linked to its city
- Zoom in to see labels for capitals and major cities nearby
- Click a trade route to frame it and see its distance; the selected city's or route's links are highlighted
- Country heatmap by GDP, GDP per capita or population (log scale), with a legend and hover details
- Live day/night terminator with city lights on the night side
- Click empty globe (or press Esc) to deselect
- Shareable links: `#tokyo-jp` (or `#Tokyo`) opens a city, `#port/rotterdam-nl` a port, `#route/london-gb/new-york-us` a route
- Collapsible controls panel (collapsed by default on phones)

## How to run
Open `index.html` in any modern browser, or use the live link below.

## Data
City, country, port and trade-route data lives in `data.js` (kept next to `index.html`). The value assigned to `window.GLOBE_DATA` must stay valid JSON. Every figure is an approximate estimate for illustration.

After editing the data, check it with:

```
python3 tools/validate_data.py
```

## Live demo
(https://aturna.github.io/world-globe/)