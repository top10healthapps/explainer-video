Git snapshot [1d3b939](https://github.com/top10healthapps/explainer-video/tree/1d3b939/channels/wendover-productions)

# Wendover Productions · long-form editorial profile v3.0

Read [editorial identity](EDITORIAL_DNA.md), [POV](POV_DNA.md) and [Video DNA](video-dna/VIDEO_DNA_GENERATOR.md) first. Follow [approval](video-dna/APPROVAL_GATE.md) before production. The [evidence and edit contract](V2.md) still applies except where [v3 visuals](visual/VISUAL_DNA.md) supersede it. Review [script](qa/SCRIPT_QA.md), [visuals](qa/VISUAL_FIDELITY_QA.md) and [repetition](qa/REPETITION_QA.md) before export.

Use the observed narrative techniques to produce an original English documentary. The nine references describe patterns in published scripts. They provide neither a reusable voice nor an asset library. Write original narration and research new evidence.

## Evidence boundary

The corpus contains 35,302 English words over 11,919 seconds. Per-video rates range from 170.6 to 183.7 WPM, with an unweighted mean of 177.8 and a median of 178.8. Counts include sponsor reads. Eight transcripts are ASR paragraphs. The Hawaii sample has timing cues. None of the observed videos lasts 27 minutes. The extended length, shot budgets, pacing bands, soundtrack, visual mix and scoring thresholds are production choices. No audience analytics were used.

## Editorial sequence

1. Read RESEARCH_DNA and fill the research brief. Name the visible subject, question, mechanism, incentives, affected people and defensible conclusion. Seek contrary evidence.
2. Read SCRIPT_DNA, HOOK_DNA and RETENTION_DNA. Choose an architecture and write the opening, point of reversal and ending as a unit. Test whether they change the audience's understanding.
3. Use WRITING_DNA and LONGFORM_DNA to draft and revise. Keep fact IDs in the outline, away from speech. Resolve names and units before synthesis.
4. Follow VOICE_DNA and SOUND_DNA. Lock measured narration before planning cuts.
5. Use VISUAL_DNA, EDITING_DNA and FOOTAGE_DNA for shot selection. Check LICENSE_POLICY and source records. Drafts require an editor's review.
6. Apply QA_RULES. Keep an evidence ledger, timing measurements, media credits and the review record with each production.

See research/corpus-analysis.json for the reasoning behind each example and research/transcript-metrics.csv for measured values.

# Channel DNA v2.0

These are production rules for the hybrid profile. The script observations and voice calibration in CHANNEL_DNA still apply. Preserve the 27–33 minute range. For a proof cut use a self-contained 3–5 minute argument. Keep the visual, rights, provenance and decoded-frame checks active in preview.

## Research before drafting

Run a current web search for each changing number, policy, project and record. Check the latest official release and revisions, look for contrary reporting, and record the query, alternatives, dates and decision in research-notes.md. Cross-check the pivotal claim. Include 10–20 distinct sources for a full film and at least two for a proof. Prefer independent publishers. URLs are a minimum check and do not establish independence.

Fill templates/claims.json. Use ISO dates for published and checked, and the actual measurement period in period. Distinguish current estimates, historical baselines, targets and hypothetical examples on screen. If published is undated or older than 24 months, document freshnessReason and show the limitation. Recheck within 30 days of export. More than 40% of claims from one publisher raises a warning. Above 60%, record concentrationReview against those claims with a reason and independent cross-check. Never infer currency from a recent access date.

## Plan to narration

Annotate timeline.json before plan or edit storyboard.json after it. Split when the spoken action or place changes. Use one concrete noun and one visible action. A place name alone does not justify a map. Use the route when the viewer must see a geographic relationship. For example, explain a blocked delivery with a locked loading bay, then use a time scale for the delay. Choose a distinct layout for every adjacent pair. Compare each caption to actual frames before setting visible and approved. A draft keyword hit or a filled field cannot establish semantic agreement.

Example fields for a shot

```json
{"subject":"delivery driver","action":"unloads crates","location":"illustrative loading bay","concept":"curb dwell time","required_visual":"crates crossing truck threshold","preferred_media":"footage","kind":"footage","map_required":false,"fallback":"seek a second loading bay angle","layout":"truck rear close-up","visible":"driver lowers the crates on a liftgate"}
```

Use changeReason if the medium changes. Carry claim IDs into the shot. Record camera angle, period and geography in the query or brief. Use profiles/visual-routing.json as duration targets. Use the current visual/VISUAL_DNA.md target mix. Favor relevant evidence over filling a category. Live footage must reach 30% independently of archive. Maps must stay within 15%. Count satellite overlays functioning as maps in the map category.

## Collect and verify

Collect retries distinct queries from the brief against the SSD and configured providers. Review search attempts. For needs-search, search official portals and licensed stock manually using FOOTAGE_SOURCES, review item rights, then import the approved file into the shared library. Edit terms and clear status to retry. Inspect the intended interval. Record each live or archival item by library asset hash and offset. Use each asset once. Never fill a missing footage budget with graphics. Resolve missing rights or stop and describe the blocker.

## Review the cut

Use longform qa before assembly. Compare the source ledger to each factual caption. Inspect at least the first, middle and final frames of each scene plus the transitions and sound on the encoded file. Review framing and geography separately. The assembler decodes a central crop at four frames a second and compares three samples per shot across the film. A sampled black frame or repeated pair blocks publication. Inspect frame-audit.json and replace the affected shots. These samples can miss brief flashes, retiming, overlays and incorrect subject matter. Document editorial findings alongside the machine report.
