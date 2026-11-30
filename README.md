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
- Country map modes, each with a legend and a hover profile per country:
  - Population & Demographics (population, density, urbanisation, median age, life expectancy, births per woman, share aged 65+)
  - Economic Output & Income (GDP, GDP per capita)
  - Political System & Governance (system of government, memberships)
  - Cost of Living (price level, US = 100)
  - Employment & Inflation (unemployment, inflation)
  - Quality of Life (Human Development Index, life expectancy)
  - Geography, Climate & Natural Resources (area, main climate, natural resource income)
  - Key Industries & Major Exports (largest export group, exports as % of GDP, top industries and exports)
  - Infrastructure & Connectivity (internet use, electricity access, mobile subscriptions)
  - Culture, Languages & Social Norms (most spoken language, largest religion)
  - Safety, Security & Global Relations (homicide rate, military spending, military alliances)
- Rankings panel: top 50 cities by population, GDP or GDP per capita (all cities, economic centers or capitals, highest or lowest first); click a row to fly there
- Compare mode: pick two cities to see population, GDP, GDP per capita, live local times, time difference, distance and shared industries side by side, linked by a dashed arc
- Shipping methods for every trade route (sea, air, rail, road), shown in route tooltips and panels, with a ship, plane, train or truck moving back and forth along the route for each one. Chips under Trade routes show or hide each method; click a vehicle to open its route. Ships sail realistic sea lanes between ports (through Suez, Malacca and so on), and a selected route shows its lane as a dotted line. Vehicles start hidden if the system asks for reduced motion
- Live day/night terminator with city lights on the night side, also on the satellite imagery (NASA Black Marble night lights)
- Satellite imagery (Esri World Imagery) when zoomed in close, down to the scale of a single city; it can be switched off, and the standard globe image is used if the imagery can't load
- Close-up view: zoomed right in, cities get readable name pins and a card shows which city you're over (with local time and a Details button) or points the way to the nearest one
- Click empty globe (or press Esc) to deselect
- Shareable links: `#tokyo-jp` (or `#Tokyo`) opens a city, `#port/rotterdam-nl` a port, `#route/london-gb/new-york-us` a route, `#compare/tokyo-jp/london-gb` a comparison
- Collapsible controls panel (collapsed by default on phones)

## How to run
Open `index.html` in any modern browser, or use the live link below.

## Data
City, country, port and trade-route data lives in `data.js` (kept next to `index.html`). The value assigned to `window.GLOBE_DATA` must stay valid JSON. Every figure is an approximate estimate for illustration.

Country figures come from the World Bank World Development Indicators, the UNDP Human Development Report 2025 and the CIA World Factbook (downloaded November 2026).

After editing the data, check it with:

```
python3 tools/validate_data.py
```

Ships follow sea lanes stored with each sea route (`seaPorts` and `seaPath`). After changing sea routes or ports, rebuild them with (it downloads Natural Earth coastlines):

```
python3 tools/build_sea_lanes.py
```

## Roadmap
Planned work and ideas are tracked in [ROADMAP.md](ROADMAP.md).

## Live demo
(https://aturna.github.io/world-globe/)