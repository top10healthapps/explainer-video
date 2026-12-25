# Dark Topographic Spotlight Map · DOC · 30 min

A 27–33 minute documentary profile with a 24-second technical preview. The preview follows a hypothetical noon freight cutoff, switching from two trucks to a clock to a stylized sea chart. The route and timing are illustrative.

For production, follow the longform guide in skills/explainer-video/references/longform-production.md and channels/doc/CHANNEL_DNA.md. Build geographic sequences from the original spotlight demo and the other repo map styles, as set out in the map styles guide. Draw other shots from verified footage, evidence and purpose-built explanatory scenes. Use 16:9 by default. Reframe the scene natively in portrait.

## Visual Engine v4.0

Read skills/explainer-video/references/visual-engine-v4.md. Inspect related styles and document geometry and lighting references before making a new scene. The long-form pipeline generates missing simulation and course clips automatically from the reviewed shot data.

## Native rendering

Use the physical and map checks in channels/doc/visual/VISUAL_DNA.md and the duration bands in production-profile.json. Export nativeFps for every generated visual. Simulations also record setting, action, camera and supersample. Map shots distinguish a single location from a moving course. For a journey supply the projected course described in SPOTLIGHT_MAP.md.

Use drawCourse from templates/course.mjs after projecting the terrain and before placing the endpoint labels. Pass a 2D output context, the reviewed row, width and height, and progress from zero to one based on narration time. On a moving camera reproject the full path every frame. Use a different course projection in portrait. The helper renders a cased route with distance-based progress and a moving spotlight. It does not infer a real route from the place names.

For a physical shot, import referenceScene from templates/reference-scene.mjs in a local Node build script. Pass title, duration, setup and frame. The last two are trusted JavaScript strings for scene construction and the per-frame body with t and st. A short open-water check can use a duration of 4 and a frame body of `coastalShot(t,st,false);`. The helper supplies the original sky, lights, water and renderer. Adapt the geometry and framing to the real subject, render both aspects for inspection and apply the full-film motion checks before assembly.

For map scenes follow [Map styles](../../skills/explainer-video/references/map-styles.md). Keep the existing overall map allocation.
