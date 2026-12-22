# Running this fork independently

The maintained repository is [top10healthapps/explainer-video](https://github.com/top10healthapps/explainer-video). It includes the studio, 133 demos, thumbnails, local Three.js gallery assets, tests and channel profiles. No external Pages site or upstream checkout is needed. Original credits are preserved in [LICENSE](../LICENSE).

## Installation

Use Node 22 or newer, npm, FFmpeg with ffprobe, Chrome or Chromium, and Python 3 with NumPy, SciPy and Pillow. Install from a local copy, a bundle or the maintained fork.

```sh
git clone https://github.com/top10healthapps/explainer-video.git
cd explainer-video
npm ci
node core/cli.mjs list
node core/cli.mjs studio
```

Open the localhost URL printed by Studio. Stop the server with Ctrl+C. To view only the prebuilt gallery without npm, run `python3 -m http.server 4173 --bind 127.0.0.1 --directory docs` and open http://127.0.0.1:4173/. Serve via HTTP to support JavaScript modules. For a separately hosted gallery set EXPLAINER_SITE_URL to the deployed HTTPS directory before running npm run build:gallery. The default build uses relative resources and omits public sitemap entries.

## Local checks

```sh
npm run test:independent
node core/render/readcheck.mjs spotlight-map-flyover-wendover-productions-30min --aspect both
node core/render/render-video.mjs spotlight-map-flyover-wendover-productions-30min --out out/preview.mp4
npm run test:thumbnails
python3 core/tests/longform_test.py
npm test
```

The independence check blocks non-local requests in Chromium. For an existing machine with the required packages cached, use `npm ci --offline --no-audit` in a fresh checkout. The first installation may require network access. Set CHROME_PATH if Chromium is outside standard locations. Use EXPLAINER_PYTHON to select a Python installation with the imaging and audio dependencies.

## Optional services and recovery

* The [long-form guide](../skills/explainer-video/references/longform-production.md) covers local Kokoro, the shared footage library and project assembly. Keep model.onnx and voices.bin outside Git. After recreating the Python environment, copy these two files into .venv or set KOKORO_MODEL and KOKORO_VOICES. Use KOKORO_PYTHON for a separate interpreter.
* Existing local footage can be listed and reused without Internet. Remote discovery, retrieving new assets, online speech, source research and remote repository metadata require their respective services. The offline TTS fallback may return silent timing cues on systems without a supported voice. Check the result.
* To snapshot committed history run `git bundle create /path/to/main.bundle main`. Verify with `git bundle verify /path/to/main.bundle`. Restore with `git clone -b main /path/to/main.bundle explainer-video` and set origin to your maintained repository with `git remote set-url origin https://github.com/top10healthapps/explainer-video.git`. A bundle excludes dependencies, untracked files and local settings.
* On the maintainer's machine, main tracks origin/main. Only run `git fetch upstream main` when deliberately checking the original project. Review the diff before bringing any changes into the maintained fork. The optional upstream remote can be removed without affecting operation.
