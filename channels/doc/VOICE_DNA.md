# DOC Voice DNA 2.0

Every DOC style, preview and full episode inherits channels/doc/voice-v2.json. This takes priority over style recommendations, legacy Wendover voice profiles and external TTS options. Use the longform voice command for DOC regardless of visual style. Never substitute an ad hoc TTS script, speaker, cached WAV or master. Keep prior deliverables unchanged until an explicit revision request.

After script approval use the shared channel reference if valid. When no approval exists or a profile, model, synthesis or mastering revision is proposed, run the following on an approved project with a representative opening.

    node core/cli.mjs longform audition "$P"

Play the resulting MP3 for the user. Listen for S, SH and Z, pacing, timbre and clarity. Wait for explicit approval of this exact file. Only then record the user's reply and SHA-256 printed by audition.

    node core/cli.mjs longform approve-voice "$CANDIDATE_FOLDER" "$MP3_SHA256" "$USER_REPLY"

Store approvals and references outside Git on the same mounted DOC voice bank. DOC_VOICE_BANK can point to a relocated bank. Preserve historical candidates. Approval is a local operator attestation. Increment the profile version before proposing changed settings. One approval covers subsequent DOC episodes using the same configuration.

    node core/cli.mjs longform voice "$P/script.txt" "$P"

Use .venv/model.onnx and .venv/voices.bin with the pinned longform requirements. The channel locks the base speed, permits bounded pacing tags and measures actual WPM after synthesis. Revise timing editorially if outside range. Reapprove any script edits. Audition the dry and mastered passages against reference.wav at matched levels before export. Inspect sibilance, loudness and true peak again after music and AAC encoding. Keep the channel receipt and actual settings in voice-profile.json and verify the WAV before assembly.
