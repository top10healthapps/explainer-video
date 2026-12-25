import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'longform'))
import doc_voice as dv


class DocVoice(unittest.TestCase):
    def test_pending(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(dv,'BANK',Path(tmp)):
            with self.assertRaisesRegex(ValueError,'WAIT_FOR_DOC_VOICE_APPROVAL'):
                dv.require()

    def test_scope(self):
        with patch.dict('os.environ',KOKORO_VOICE='another'):
            with self.assertRaisesRegex(ValueError,'override'):
                dv.identity()
        self.assertEqual(dv.speed('normal'),dv.CFG['speed'])
        for tag in dv.pacing:
            self.assertTrue(.97<=dv.speed(tag)/dv.CFG['speed']<=1.03)

    def test_binding(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(dv,'BANK',Path(tmp)), patch.object(dv,'identity',return_value=dv.CFG):
            p=Path(tmp)/'fixture'
            p.mkdir()
            ref=p/'reference.wav'
            ref.write_bytes(b'fixture')
            mp3=p/'DOC-Voice-v2-60s.mp3'
            mp3.write_bytes(b'mp3')
            key=dv.digest(mp3)
            record=dict(sample=key,profile=dv.CFG,reference=dv.digest(ref))
            (p/'candidate.json').write_text(json.dumps(record))
            with self.assertRaises(ValueError):
                dv.approve(p,key,'')
            dv.approve(p,key,'test fixture')
            self.assertEqual(dv.require(),record)
            (p/'voice-digest').write_text('script')
            (p/'narration.wav').write_bytes(b'wav')
            (p/'voice-profile.json').write_text(json.dumps(dict(docVoice=record,voice='am_michael',scriptSHA='script',wavSHA=dv.digest(p/'narration.wav'),wpm=175)))
            dv.verify(p)
            (p/'narration.wav').write_bytes(b'changed')
            with self.assertRaises(ValueError):
                dv.verify(p)
            ref.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                dv.require()
