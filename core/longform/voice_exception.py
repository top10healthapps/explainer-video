"""Per-episode WPM exception for DOC narration.

The channel range in channels/doc/voice-v2.json stays the rule. A project may pass outside it only when
voice-exception.json holds the owner's verbatim reply and the exact wavSHA and scriptSHA of the narration.
This module lives outside the files hashed by doc_voice.identity, so adding it does not change the approved voice.
"""
import json
import sys
from pathlib import Path

import doc_voice


def allowed(project, result):
    low, high = doc_voice.CFG['range']
    if low <= result['wpm'] <= high:
        return True
    path = Path(project)/'voice-exception.json'
    if not path.is_file():
        return False
    exception = json.loads(path.read_text())
    return (bool(str(exception.get('reply', '')).strip())
            and exception.get('wavSHA') == result.get('wavSHA')
            and exception.get('scriptSHA') == result.get('scriptSHA'))


def verify(project):
    """doc_voice.verify with the exception applied to the WPM range only."""
    project = Path(project)
    record = doc_voice.require()
    result = json.loads((project/'voice-profile.json').read_text())
    if (result.get('docVoice') != record or result.get('voice') != doc_voice.CFG['voice']
            or result.get('wavSHA') != doc_voice.digest(project/'narration.wav')
            or (project/'voice-digest').read_text().strip() != result.get('scriptSHA')
            or not allowed(project, result)):
        raise ValueError('DOC voice mismatch or out of range. Review narration before assembly.')


def accept(project):
    """Write voice-digest for a narration that voice.py measured outside the range, if the exception binds it."""
    project = Path(project)
    import review
    key = review.synced(project)
    if not (project/('approved-'+key+'.json')).exists():
        raise ValueError('WAIT_FOR_SCRIPT_APPROVAL')
    record = doc_voice.require()
    result = json.loads((project/'voice-profile.json').read_text())
    if (result.get('docVoice') != record or result.get('scriptSHA') != key
            or result.get('wavSHA') != doc_voice.digest(project/'narration.wav')
            or not allowed(project, result)):
        raise ValueError('No valid voice exception for this narration')
    (project/'voice-digest').write_text(key)
    print(json.dumps(dict(accepted=key, wpm=result['wpm'], seconds=result['seconds'])))


if __name__ == '__main__':
    accept(Path(sys.argv[1]))
