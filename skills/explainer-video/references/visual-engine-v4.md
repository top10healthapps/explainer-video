# Visual Engine v4.0

Use automatically for the Wendover long-form profile after the user selects a concept. Other styles retain their own rendering contracts. Do not ask the user to enable v4 or supply camera settings.

## Required model research before every 3D shot

1. Identify the physical object, its dimensions, movement, environment and the exact narration cue. Inspect styles/INDEX.md and search this installation's styles/*/demo/index.html for relevant objects, geometry, materials, animations and camera logic. Open the source of the closest style and a second relevant style when available. Compare to their rendered examples. Record paths and the specific techniques retained in the project production notes. The catalog styleReference is a starting suggestion. A hash does not document an editorial decision.
2. Inspect spotlight-map-flyover for sea and light, industrial-flow-cutaway for material handling, lesics-engineering-3d and machine-cutaway-3d for mechanisms, engineering-force-diagram for structural loads and github-3d-skyline for urban massing. Reuse compatible Three.js geometry and deterministic animation. Replace demo titles, locations, geography and unrelated objects. Keep the base styles intact.
3. Inspect the shared library. Select by physical action and camera purpose. The ten starter models are explanatory constructions. For unsupported mechanisms or a specific asset, author and inspect a custom scene based on the relevant source before rendering. Do not mislabel a generic truck, airplane or terrain as a verified real model or location. Use visualMode manual for reviewed project footage or custom scene renders and apply native delivery checks.

## Storage and selection

Default shared root is /Volumes/Extreme SSD/YOUTUBE/HP CHANNELS/video-js/explainer-video. Its children are 3D-LIBRARY, FOOTAGE-LIBRARY and EXPLAINER-BACKUPS. Video DNA stays in HP CHANNELS/DOC. Set EXPLAINER_3D_ROOT or FOOTAGE_ROOT independently. Stop when the configured external mount is unavailable. Never create a mock volume. Keep all library data and project outputs off GitHub.

The engine seeds missing model-v4.json, lighting and material files on first use. It reads SSD geometry and presets on subsequent renders. Edit custom copies carefully. Do not replace licensed source material. The model data format is an ordered array of shape, material, x, y, z, width, height, depth, parent and rotation in radians. Units are scene-relative. Supported parents are base, move and spin. Materials have color, roughness, metalness. Maritime and Natural-Terrain reuse reference geometry. Default packs also include Aviation, Railway, Urban, Warehouse, Industrial, Energy, Vehicles and Infrastructure.

## Workflow

Use an approved brief. Plan the storyboard from measured speech. Keep the overall composition within production-profile.json. Assign explicit preferred_media when a keyword has multiple meanings. Set subject, action, setting and location in the project language. Choose the named model when the automatic match is ambiguous. Use camera orbit, approach, overhead or track. Set cameraLocked for a deliberate camera choice. Vary staging or record reuseReason for a necessary callback. Set lighting day, dawn, sunset or night and weather fog or rain as appropriate. An optional licensed project-relative environmentFile in Radiance HDR format enables environment lighting.

The longform collect, qa and assemble commands run visual generation automatically. The standalone command is `node core/cli.mjs longform visuals "$P"`. Use --portrait for a separate vertical edit. Do not reuse horizontal projected coordinates in portrait. Keep each aspect in its own project folder if delivering both versions. Existing hand-authored files are preserved. Work is cached by render inputs, engine build and output hash. Changing a generated shot clears its approval. Inspect the cached HTML, MP4 and QA samples before approving. Never set approved from the technical score alone.

## Geographic shots

Use kind route for travel and kind map with mapPurpose location for a locator. Give a single location a spotlightTarget. For a course supply origin, destination, and geoPoints in ordered [longitude, latitude] pairs. Research the actual transport corridor. Include bends, transfers and crossing points. Confirm that labels, narration order and times agree. Supply routeTimes in seconds relative to the shot, one per waypoint, from the measured narration. The engine projects and frames the points together with AWS Terrarium terrain at native resolution. It caches source tiles in Natural-Terrain/tiles. Record elevation attribution from https://registry.opendata.aws/terrain-tiles/ and cite route evidence separately. The projection does not find a navigable route. Never infer the full path from endpoints alone. Split long or global journeys into regional sections where needed.

For approved existing relief plates use terrainFile and terrainSource with routePoints or locationPoint normalized in the output image. Use a plate at least as large as the delivery raster with matching aspect. Avoid conflicting geoPoints. The renderer shows a route casing, labels, progress and spotlight. A supplied visualReference is a project-relative midpoint still of the same composition.

## Quality and retries

The engine compares three encoded samples to the original frames, checks motion and edge detail and records a comparison to the installed maritime demo for physical shots. Compare a shot-specific reference when available. These are screening measurements, not semantic verification. On failure the renderer attempts a second pass using revised framing or label size and higher coding quality. If both attempts fail, inspect the error and fix the actual cause before the next run. Verify silhouettes, lighting, wheel and hull contact, real-time motion, map alignment, caption safety and repeated story beats visually. Replace a failed composition and rerun the shot. Review final decoded duplicates and black frames before release.
