# DOC Voice DNA 2.1 · Version B

Every DOC style, preview and full episode inherits channels/doc/voice-v2.json. This takes priority over style recommendations, legacy Wendover voice profiles and external TTS options. Use the longform voice command for DOC regardless of visual style. Never substitute an ad hoc TTS script, speaker, cached WAV or master. Keep prior deliverables unchanged until an explicit revision request.

After script approval use the shared channel reference if valid. When no approval exists or a profile, model, synthesis or mastering revision is proposed, run the following on an approved project with a representative opening.

    node core/cli.mjs longform audition "$P"

Play the resulting MP3 for the user. Listen for S, SH and Z, pacing, timbre and clarity. Wait for explicit approval of this exact file. Only then record the user's reply and SHA-256 printed by audition.

    node core/cli.mjs longform approve-voice "$CANDIDATE_FOLDER" "$MP3_SHA256" "$USER_REPLY"

Store approvals and references outside Git on the same mounted DOC voice bank. DOC_VOICE_BANK can point to a relocated bank. Preserve historical candidates. Approval is a local operator attestation. Increment the profile version before proposing changed settings. One approval covers subsequent DOC episodes using the same configuration.

    node core/cli.mjs longform voice "$P/script.txt" "$P"

Use .venv/model.onnx and .venv/voices.bin with the pinned longform requirements. The channel locks the base speed, permits bounded pacing tags and measures actual WPM after synthesis. Revise timing editorially if outside range. Reapprove any script edits. Audition the dry and mastered passages against reference.wav at matched levels before export. Inspect sibilance, loudness and true peak again after music and AAC encoding. Keep the channel receipt and actual settings in voice-profile.json and verify the WAV before assembly.

## Version B delivery

Keep the approved am_michael identity and base speed. Use the punctuation and paragraph targets in voice-v2.json for every DOC style. A question holds for 600 ms, a sentence typically 260 ms and a paragraph 550 ms. Line breaks request at least 350 ms. Never add these durations together. The engine measures quiet intervals around the synthesis joins and adjusts total silence with short fades. It leaves uncertain internal punctuation to Kokoro. Internal matching is approximate. Listen for clipped consonants, especially after commas.

Place [pause=480] after a phrase to set an explicit total in milliseconds. Use [beat], [chapter], [question], [contrast] or [reveal] at transitions. A leading [reveal] also selects reveal pacing. [slow], [rapid] and [emphasis] use bounded pacing rather than pitch changes. Keep cues in the approved script. They are omitted from spoken text and captions. Retain pauses.json for inspection. Inspect captions at transitions as within-sentence timing remains estimated.

The channel reference is New York Version B. Its marked transcript and 19 measured edits live alongside the approved sample in the DOC bank. Those edits describe that excerpt only. Measure each new script independently. Use the reference for comparison without reusing its audio as narration.

## Per-episode WPM exception

The 170–180 WPM range was calibrated on one 60-second sample with about 1.48 syllables per word. A script with denser vocabulary or many spelled-out numbers reads below that range at the same speaking rate. When the owner accepts such a narration, save `voice-exception.json` in the project with the owner's verbatim reply, the narration's `wavSHA` and the approved `scriptSHA`. voice.py still refuses to write voice-digest outside the range. Run `python3 core/longform/voice_exception.py "$P"` (with the same DOC_VOICE_BANK) to accept that exact WAV; production checks use core/longform/voice_exception.py. Any script or audio change voids it. The channel range and speed stay unchanged, and the module sits outside the files hashed by doc_voice.identity, so the approved voice stays valid.
