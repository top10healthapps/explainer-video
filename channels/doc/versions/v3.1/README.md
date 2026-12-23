# Wendover Productions · long-form editorial profile v3.1

**DOC v3.1 takes precedence.** For every DOC style including previews, read channels/wendover-productions/script-review/SCRIPT_REVIEW.md first. Choose A/B/C, write, review and sync, then STOP for separate explicit script approval. Until then prohibit TTS, assets, ImageGen, footage acquisition, storyboarding, rendering and assembly. Apply Wendover storytelling only to its own profile. Visual Engine v4 starts after script approval.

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
When relevant follow a shipment, distinguish documented legs from hypothetical ones, compare matched dates and units, list excluded fees, test sensitivity and identify who pays first versus eventual incidence. Separate total and marginal costs. Report uncertainty.
Check primary sources, period, publication and retrieval, data freshness, contradictory reports and calculations. Retire unsupported claims. Before accepting a map, compare WGS84 points and routes against independent shoreline, roads or navigable waterway data. Use an authoritative water polygon mask instead of inferring water from relief. Test midstream and shore controls, island separation, bridges, actual crossings, endpoints and map projection. Keep north up on first view, show scale, context and local plus regional names. Mark schematics. Reject unverified routes and land bridges even if sharpness passes.

For water routes run python3 core/longform/map_check.py clipped-land.geojson map-check.json (Shapely). Provide nameField, pins keyed by region, waterControls and waterRoutes keyed by name, all WGS84 longitude first. Check full coverage independently, trim docks to the water edge, verify the rendered mask at controls, and fail production on intersections. A pass cannot certify navigability or detect missing coastlines outside the dataset.
# Vietnamese report · use these exact heading keys with substantive findings
## idea Core question, paradox, thesis and payoff
## analyzed Mechanisms, causes, consequences and evidence
## gaps Missing, weak evidence, underdeveloped, excluded and future stories
## structure Chapters, turns, opening and ending
## pov Perspective and consistency
## value Knowledge, explanatory, economic, perspective and practical gains
## improvements Chapter, impact, fix, evidence and duration delta
## evidence Source dates, units, assumptions and conflicts
## originality Compare prior DOC and channel DNA
## recommendation Ready for Approval / Revision Recommended / Research Required
Score idea 10, hook 10, causal structure 15, depth 15, reliability 15, POV 10, retention 10, value 10, payoff 5. Bands 90 excellent, 80 good, 70 revise, below 70 rethink. Flag critical errors separately. Never auto-approve.
# Two approvals
Run review "$P" then sync "$P". Present the script, sources and ten-part review. STOP. No speech, images, footage, maps, preview or production before an explicit script decision. A concept choice, silence, score or earlier version cannot approve the text.
After explicit approval only run approve-script "$P" "$DIGEST" "$VERBATIM_REPLY", then sync "$P" again before voice. The digest comes from review. Preserve approvals as operator records. Request changes → revise files, repeat review and sync. Use a fresh production folder for revised media, never reuse an earlier timeline. Report status from the latest revision, keeping Notion Status at Scripting pending approval.
# DOC · Channel DNA 3.1
Keep P in the DOC vault production/doc-ID-slug folder. Match the VIDEO database and local ID before creating anything. Maintain scripts/doc-ID-slug.md with channel, video_id, title, style, question, payoff, current status, Notion URL and links to this project. Use the vault as the source. Store media only on SSD.
1. Follow video-dna/APPROVAL_GATE.md for three distinct concepts. Use the requested style's own narrative rules. Verify the choice with longform selected. Keep the user's actual response.
2. Store brief.md (version, POV, question, viewer value, estimated WPM/duration, changes), sources.md, map-audit.md (or explain inapplicability), script.txt (spoken text only), review.md and doc.json. Follow REVIEW_TEMPLATE.md, EVIDENCE_CHECK.md and ECONOMIC_ANALYSIS.md. Record research gaps. Never invent a shipment or force a paradox.
3. doc.json must contain title (stable exact DOC title), database (DOC VIDEO ID from vault), version, properties (existing rich text columns only), optional labels mapping filenames to headings, archive list of local text basenames. Exclude secrets and private production paths. Use the same title for revisions. Check the target page is correct before syncing.
4. Run from repository root with node core/cli.mjs longform followed by each command in SCRIPT_APPROVAL_GATE.md. Save returned Notion URL, revision digest and status. Keep pending files on sync failure. Retry identical input. Never overwrite manual edits. Do not mark synced until verified.
5. After approval, resume the style workflow, maintain history, voice, storyboard, QA and deliverable links. For non-longform DOC workflows verify the same approval with review.require(project,script) before invoking external production tools. Never apply this workflow to unrelated channels.
