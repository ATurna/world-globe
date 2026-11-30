# Roadmap

Ideas and planned work for the globe. Each item says what it is, why it's worth doing and anything to watch out for. Move items between sections as their status changes, and delete them once they've shipped (the git history keeps the record).

## Next

### Limit memory used by night lights
Zoomed-in night views load NASA Black Marble tiles, which are kept forever. A long session over many places loaded about 270 of them (roughly 70 MB of GPU memory), which is a lot on phones. Keep the 16 preloaded level-2 tiles plus the ~150 most recently used, and free the rest.

## Later

### City growth chart in the info panel
A small chart of a city's population in 1950, 1975, 2000 and today, with a line like "16.5 million today, 55× its 1950 size". Shows how each city grew without putting anything historical on the map. Needs the population data fix below first.

### Fix population history definitions
For some cities, today's figure counts the wider metro area while the 1950–2000 figures count only the main built-up area, which creates growth that never happened (London jumps from 8.6 million in 2000 to 14.8 million today; Oslo has the same problem). About 25 cities in high-income countries grow more than 30% after 2000; some are real (Houston, Dallas), others are definition changes. Go through them and make each city's figures use one definition.

### Population timeline slider (1950 to today)
Drag a slider, or press play, to resize city points by population over time. Strong story: Lagos, Dhaka, Kinshasa and Shenzhen explode while Tokyo, New York and London barely move. Things to watch out for:
- Needs the population data fix above.
- Only four snapshots exist, so years in between are estimates; interpolate on an exponential curve, not linearly.
- Trade routes, ports, GDP, the country map modes and some capitals (Brasília, Naypyidaw, Islamabad) are present-day only, so hide everything except city points while viewing a past year.
- Decide after the growth chart is built whether this is still worth it.

### Check Esri imagery terms
Satellite tiles come from Esri World Imagery without an API key. Read Esri's current terms to judge how likely the tiles are to be blocked on the public site and whether a free key would be safer. If tiles stop loading, the globe already falls back to the standard image.
