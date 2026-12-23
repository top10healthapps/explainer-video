"""Report the installed DOC profile separately from each project's recorded stages."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
from settings import ROOT, RELEASE, production, read
import doc_voice


def current():
    try:
        commit = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,
                                         stderr=subprocess.DEVNULL,text=True).strip()
    except (OSError,subprocess.CalledProcessError):
        commit = None
    result = dict(RELEASE, styleVersion=production['version'], commit=commit)
    try:
        ref = doc_voice.require()
        result.update(voiceStatus='approved',sampleSHA256=ref['sample'])
    except (OSError,ValueError,KeyError,TypeError) as exc:
        result.update(voiceStatus='unavailable', reason=str(exc))
    return result


def record(project, stage):
    path = project/'doc-versions.jsonl'
    with path.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(dict(stage=stage, recordedAt=datetime.now(timezone.utc).isoformat(), **current()))+'\n')


def report(project=None):
    result = {'installed':current()}
    if project is not None:
        if not project.is_dir():
            raise ValueError('Project folder does not exist')
        path = project/'doc-versions.jsonl'
        result['projectHistory'] = ([json.loads(line) for line in path.read_text().splitlines() if line.strip()]
                                    if path.exists() else 'unrecorded')
    return result


if __name__=='__main__':
    print(json.dumps(report(Path(sys.argv[1]) if len(sys.argv)>1 else None),indent=2,ensure_ascii=False))
