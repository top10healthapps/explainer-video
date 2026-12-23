# Map Engine v5.0

Applies to spotlight-map-flyover-wendover-productions-30min. Keep Visual Engine v4 for physical simulations. Use core/longform/visual.py, map_v5.py and core/visual/map-v5.mjs through the standard visual render. Never silently switch to a project-local renderer. A manual shot needs equivalent source, camera, label and route checks and a documented reason.

Plan by the question spoken. Aim for 15–25% of map seconds as topographic flyover when geography supports it. Count all eight modes together in the existing map budget. Preserve natural land colors, dark water, cyan boundaries, warm primary routes and restrained white anchors. Avoid persistent headings. Reference the original Hawaii demo for island relief, shoreline halo and vessel motion. Use a custom georeferenced 3D shot when a vessel, wake or perspective flight is essential. The standard renderer uses a projected raster with camera zoom.

Attach these fields to the matching narration beat before planning. Every point is [longitude, latitude] WGS84. Supply geoPoints with one anchor and spotlightTarget for a map, or a path with origin, destination and optional routeTimes in shot seconds for a route. Use mapMode explicitly or let layer selection choose.

| Mode | Inputs and intent |
|---|---|
| overview | mapPurpose overview, imagery and one named center for regional context |
| region | boundary polygon ring plus a named anchor, optional course |
| locator | one named anchor with mapPurpose location |
| tracking | route waypoints and cue times for travel |
| comparison | alternative polyline with identical start and end |
| infrastructure | sections with one existing, proposed, rail or water entry per leg |
| urban | sites array of objects with point and label, plus imagery |
| topographic | mapPurpose topographic for elevation and geographic barriers |

For urban and overview, obtain licensed satellite or aerial imagery before rendering. Provide imagery with tiles (local folder with z/x/y.png XYZ Web Mercator 256px), credit and license. Other modes can use the same imagery. Use terrain.projection on geoPoints followed by boundary, alternative and site points to find the required zoom and window. Missing imagery requires review. Preserve attribution in credits and include on-screen attribution when required.

Default routes are schematic. Require routeSource and routeType verified only after checking actual road/rail centerlines, water masks, bridge or tunnel crossings and independent reference positions. Confirm proposed links are marked. Inspect start, middle and end frames for alignment, readable labels, visible routes, no label changes or overlap, stable motion and narration sync. Review clips before approving. Do not infer navigability from elevation. Use real shoreline data for low-lying coastal cities.
