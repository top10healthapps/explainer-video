import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { REPO_ROOT, resolvePythonBin } from "../render/server.mjs";

export const longformStyle = "spotlight-map-flyover-wendover-productions-30min";

export function runProduction(args) {
  const [command, ...rest] = args;
  const local = path.join(REPO_ROOT, ".venv/bin/python");
  const docVoice = ["audition","approve-voice"].includes(command);
  const python = (docVoice || command === "voice") ? (process.env.KOKORO_PYTHON || (existsSync(local) ? local : resolvePythonBin())) : resolvePythonBin();
  const module = command === "versions" ? "longform/versions.py" : docVoice ? "longform/doc_voice.py" : ["review", "sync", "approve-script"].includes(command) ? "longform/review.py" : ["propose", "select", "selected"].includes(command) ? "longform/dna.py" : command === "footage" ? "footage/library.py" : command === "voice" ? "longform/voice.py" : "longform/production.py";
  const result = spawnSync(python, [path.join(REPO_ROOT, "core", module), ...(docVoice || module.endsWith("review.py") || module.endsWith("production.py") || module.endsWith("dna.py") ? args : rest)], {stdio:"inherit"});
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(`Production step ${command} failed (${result.status})`);
}
