# Map styles

Applies to every DOC map shot. This replaces Map Engine v5.0 from 25 December 2026.

Build each map shot from one of the repo's own map styles. Open the style's demo, read its STYLE.md, then adapt that scene to the real geography of the shot. Do not use the flat projected raster of the retired engine for new shots.

## Choosing a style

Pick by the question spoken. The episode's base style comes first. Use a second map style only when the base style cannot show the geography clearly, and keep its palette close to the base style. The allowed ids live in channels/doc/visual/map-styles.json.

| Style | Look | Use for |
|---|---|---|
| [spotlight-map-flyover](../../../styles/spotlight-map-flyover/STYLE.md) | Dark 3D island relief, lit shelves, moving light, vessel | islands, ports, short sea legs, coastal approaches |
| [3d-globe-network](../../../styles/3d-globe-network/STYLE.md) | 3D globe with great-circle arcs | ocean crossings, comparative distance, global networks |
| [geopolitics-chokepoint](../../../styles/geopolitics-chokepoint/STYLE.md) | Raised relief with depth contours and shipping lanes | straits, canals, sea lanes |
| [ops-room-track](../../../styles/ops-room-track/STYLE.md) | Dark sea chart with timed vessel and aircraft tracks | timed movements between nearby coasts |
| [empire-territory-timelapse](../../../styles/empire-territory-timelapse/STYLE.md) | Extruded country with hubs and arcs | domestic networks, coverage growth |
| [border-microcartography](../../../styles/border-microcartography/STYLE.md) | Satellite-toned flat map with magnifier inset | small territories, enclaves, size comparison |
| [vox-halftone](../../../styles/vox-halftone/STYLE.md) | Editorial halftone and flat city map | districts, urban form |
| [naval-convoy-chart](../../../styles/naval-convoy-chart/STYLE.md) | Period nautical chart | historical convoys |
| [aviation-blackbox-radar](../../../styles/aviation-blackbox-radar/STYLE.md) | Radar scope and flight track | flight paths, incident timelines |
| [geo-puzzle-diagram](../../../styles/geo-puzzle-diagram/STYLE.md) | Cutaway terrain diagram | shoreline change, geology |
| [battle-map-tactics](../../../styles/battle-map-tactics/STYLE.md) | Tactical battle map | formations, manoeuvres |
| [polity-year-morph](../../../styles/polity-year-morph/STYLE.md) | Year-by-year political atlas | changing borders by year |
| [nation-animated-chronicle](../../../styles/nation-animated-chronicle/STYLE.md) | Animated national chronicle | one country's borders through time |
| [rise-fall-map-essay](../../../styles/rise-fall-map-essay/STYLE.md) | Bold flat history map with characters | territorial deals, diplomacy |
| [ancient-civ-mapboard](../../../styles/ancient-civ-mapboard/STYLE.md) | Ancient civilization mapboard | ancient migrations and settlements |
| [bazbattles-war-parchment](../../../styles/bazbattles-war-parchment/STYLE.md) | Parchment battle map | campaign histories |
| [eastory-frontline-map](../../../styles/eastory-frontline-map/STYLE.md) | Animated frontline map | front movements |
| [geohistory-map-chronicle](../../../styles/geohistory-map-chronicle/STYLE.md) | Flat atlas and border timelapse | border changes |
| [oversimplified-history-stage](../../../styles/oversimplified-history-stage/STYLE.md) | Comic character and map history | light history |

For spotlight-map-flyover-wendover-productions-30min the base is spotlight-map-flyover: dark water, raised island relief, lit shelves, a warm moving light, black plates with heavy capitals. Use 3d-globe-network for ocean-scale shots, where islands are too small to read on a regional chart.

## Real geography

The style demos use illustrative coastlines. A production shot must be georeferenced:

- Every point is [longitude, latitude] WGS84. Record geoPoints, and origin and destination for a journey.
- Take coastlines and heights from sourced data and record it in terrainSource. Never trace a boundary by hand from a few points.
- A default route is schematic and must be labelled. Mark routeType verified only after checking the real corridor.
- Use a great circle for an ocean crossing unless the script describes another course.
- Keep attribution for every data source in the credits.

## Storyboard row

Set visualMode to manual so the pipeline keeps the authored clip. Record mapStyle (an id from the catalog), sceneSource (the scene file), file, nativeFps, terrainSource and spotlightTarget. QA rejects a map row without mapStyle and sceneSource.

Rows rendered by Map Engine v5.0 in earlier projects keep mapEngine 5.0 and still pass. The engine code stays only so those projects can be opened. It is not used for new shots.

## Review

Inspect start, middle and end frames at full resolution beside the style demo. Check that land is sharp at the closest view, labels are readable and do not overlap, the route is visible and matches the narration, and motion is stable. Compare framings across the film: two map shots with the same view count as a duplicate at assembly.
