# Native motion and editorial composition

Use production-profile.json as the source of truth for the full-film mix. Measure final seconds by primary medium, including transitions. Use 40–50% real footage, 20–25% animated illustration, 15–20% maps and 15–20% physical simulation. Count archival and data inserts separately. Keep standalone type below 1%. No consecutive slides. Favor a recognizable object moving between different contexts.

Before editing read THREEJS_SCENES.md, SPOTLIGHT_MAP.md, IMAGEGEN_DIRECTION.md and FOOTAGE_DNA.md. Use the same visual standards for short proofs. The percentages are full-film constraints. Compare three stills and real-time playback against styles/spotlight-map-flyover/demo/index.html including at phone size.

Record nativeFps for every generated shot. Render the full output raster at 30 unique time samples per second, including ImageGen camera moves. Use a continuous eased path and anchored foreground. Avoid oscillating handheld noise. Never embed text in a low-resolution texture. Composite labels after camera projection. Reject upscaled frames, repeated cadence, shimmer, clipped names and alignment drift.

Perform a separate story review alongside decoded pixel checks. Group shots by setting, subject, action and camera. A color change or view change alone does not justify another port shot. Return only to demonstrate a new mechanism or an intentional callback. Inspect adjacent chapters for near repeats. Replace redundant shots with documented operations, interiors, people receiving freight or a different explanatory view.
