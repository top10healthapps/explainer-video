# Long-form production guide

**DOC policy takes precedence.** For every DOC style including previews, read channels/doc/script-review/SCRIPT_REVIEW.md first. Choose A/B/C, write, review and sync, then STOP for separate explicit script approval. Until then prohibit TTS, assets, ImageGen, footage acquisition, storyboarding, rendering and assembly. Wendover Productions is an optional research reference only. Visual Engine v4 starts after script approval.

For spotlight-map-flyover-wendover-productions-30min read this guide before writing. Resolve symlinks on SKILL.md and go up two directories from the skill folder to the complete engine checkout. Use that copy for CLI, MCP, media and render work. The 24-second gallery preview is a framing test. It is never the documentary deliverable.

## Check versions

Run `node core/cli.mjs longform versions` before work. The installed release lives in channels/doc/VERSION.json. Check voiceStatus before synthesis. Use `node core/cli.mjs longform versions "$P"` to compare the installed profile and recorded production stages. An unrecorded project has unknown historical settings. Never backfill it with today's configuration.

## Visual delivery

Read [Visual Engine v4.0](visual-engine-v4.md). Review related 3D models from installed styles before creating new geometry. Populate the visual inputs before collect. The engine runs automatically on collect, qa and assemble. Use longform visuals to regenerate separately.

Apply channels/doc/visual/VISUAL_DNA.md and its scene guides before designing the shot list. Populate native motion, staging and projected course metadata in storyboard.json. Review the actual master for timing and legibility. A gallery readcheck alone cannot certify a film.

## Mandatory first step for every new story, including previews

Read channels/doc/CHANNEL_DNA.md and video-dna/VIDEO_DNA_GENERATOR.md. The agent develops three researched proposals before scripting. Write concepts.json outside the repository. Run the following commands from the engine checkout, pausing after propose. Show the comparison in the user's language. Only record a choice the user explicitly made. Preserve the choice and the exact brief throughout production.

```sh
node core/cli.mjs longform propose "$P"
# Wait for the user. CHOICE is A, B or C. REPLY is their selection.
node core/cli.mjs longform select "$P" "$CHOICE" "$REPLY"
node core/cli.mjs longform selected "$P"
```

After script approval, follow visual/VISUAL_DNA.md, including the built-in Codex ImageGen workflow. Do not convert proposal alternatives into a mandatory eight-beat script. The steps below now apply to the selected concept only.

## Setup

Use Node 22+, Python 3.11, curl, FFmpeg and ffprobe. Run from the repository. Use a project folder outside tracked directories. Keep secrets in the environment. Do not publish local files, tokens, footage, private transcripts or scripts.

```sh
npm ci
python3.11 -m venv .venv
.venv/bin/python -m pip install -r core/longform/requirements.txt
```

Skip installed dependencies. Use Kokoro ONNX v1.0 model and matching voices from https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0 in .venv/model.onnx and .venv/voices.bin. DOC locks these files and the speaker. KOKORO_PYTHON selects the interpreter. Keep the normal engine Python for render checks. On the configured Mac use the available .venv/bin/node when the shell defaults to Node 18, with PATH="$PWD/.venv/bin:$PATH" and EXPLAINER_PYTHON set to the original Python with NumPy, SciPy and Pillow before changing PATH.

## Workflow

For all DOC projects follow [Voice DNA v2](../../../channels/doc/VOICE_DNA.md). Require channel sample approval before production voice, including previews.

1. Read channels/doc/CHANNEL_DNA.md, channels/doc/V2.md and the referenced editorial guidance. Use the profile from styles/spotlight-map-flyover-wendover-productions-30min/production-profile.json. Work autonomously between the two explicit approval steps. Start visual production only after script approval. Use original content and evidence. No sponsor. Choose a suitable structure. Record open questions, conclusions, sources and editorial decisions in the project folder.
2. Copy templates/claims.json and templates/review.json from the style into a fresh project folder P. Complete the evidence ledger. Create P/script.txt with optional pacing tags. Target 5,250 words and 27–33 minutes. Confirm all factual claims. Complete the script review, verify Notion sync and wait for explicit approval. Only then run voice. The voice command writes measured speech and an estimated caption track into P. Check channel approval, actual WPM and length before editing.
3. Plan the board from measured narration. This command refuses to replace an existing board. Keep prior edits when revising narration. Match cues to independent visual beats, set chapter labels, claim references and specific English queries. Split or merge auto-generated rows to vary shot lengths. Every shot has precise start/end seconds and a category. The JSON board is authoritative, the CSV is a planning snapshot.

```sh
node core/cli.mjs longform voice "$P/script.txt" "$P"
node core/cli.mjs longform plan "$P"
node core/cli.mjs longform collect "$P" --limit 5
```

4. In hybrid mode collect in targeted batches. Inspect candidates and replace low-quality or ambiguous results. Resolve needs-search with alternative terms and a rights-reviewed web search. Never substitute missing stock automatically. Review Visual Engine v4 outputs. Author unsupported graphics and custom maps with the base skill workflow. Use deterministic motion, native aspect layouts and registered labels. Run readcheck on each HTML scene in both aspects, then render each shot as a video clip. For each board row provide either a project-relative file and offset in seconds or a library asset hash and offset. Inspect selected intervals and verify rights, context, credits, resolution and watermarks. Set approved only after review. Record reuseReason for any repeated file. Do not repurpose source channel footage.
5. Follow the scorecard. Complete review.json based on actual inspection. Add optional project-length underscore.wav including licensed music and Foley. Check captions.srt against narration. Export and review the encoded file, chapter boundaries and credits. A failed QA result triggers revision.

```sh
node core/cli.mjs longform qa "$P"
node core/build-film.mjs spotlight-map-flyover-wendover-productions-30min --project "$P"
```

The equivalent assembler command is node core/cli.mjs longform assemble "$P". Add --portrait for native portrait assets. The explicit --preview option exports only preview.mp4 and skips full-length editorial gates. Do not use it to pass final QA. The assembler checks clips, normalizes frame dimensions, muxes captions, ducks music and exports outputs/documentary.mp4. For DOC this is a staging file. Automatically complete [DOC final storage and cleanup](doc-final.md) after final QA. Local footage use generates attribution files. Add separately sourced visuals and audio to credits as needed.

## Shared footage for any style

Read channels/doc/FOOTAGE_DNA.md, FOOTAGE_SOURCES.md and LICENSE_POLICY.md. Default mount is /Volumes/Extreme SSD/YOUTUBE/HP CHANNELS/video-js/explainer-video/FOOTAGE-LIBRARY. Set FOOTAGE_ROOT to change it. Initialization refuses to simulate an absent volume. Repository and local workspaces never store a copy of the library. Check item rights and source policies before use. Keys are optional environment variables PEXELS_API_KEY, PIXABAY_API_KEY and DVIDS_API_KEY. Use only for specific editorial needs.

```sh
node core/cli.mjs footage init
node core/cli.mjs footage search "container ship" --providers wikimedia,archive
node core/cli.mjs footage fetch "container ship" --category Maritime --min-height 1080
node core/cli.mjs footage list
node core/cli.mjs footage import local.mp4 --metadata rights.json --category Maritime
node core/cli.mjs footage cleared --metadata reviewed-candidate.json --category Historical
node core/cli.mjs footage extract "$HASH" --start 2 --end 7 --out shot.mp4 --project project-id
node core/cli.mjs footage credits --project project-id --out credits
```

Search returns a matching indexed asset before requesting providers. Fetch exits 2 when no eligible match is available. For cleared use a single reviewed search-result object, retain provider and URLs and attach reviewed=true, documented license label and license_url evidence. No unattended paid downloads. Search requests are cached for 24 hours. Only short-listed files of up to 512 MiB are fetched. Cache, thumbnails, SQLite, usage and credit records stay on the selected drive. The library is private to the editor.

Apply [Map styles](map-styles.md) before planning geographic shots and during render review.
