import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'longform'))
import voice_exception as ve


class VoiceException(unittest.TestCase):
    def test_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            result=dict(wpm=158.5,wavSHA='wav',scriptSHA='script')
            self.assertFalse(ve.allowed(p,result))
            for bad in (dict(reply='',wavSHA='wav',scriptSHA='script'),
                        dict(reply='owner',wavSHA='other',scriptSHA='script'),
                        dict(reply='owner',wavSHA='wav',scriptSHA='other')):
                (p/'voice-exception.json').write_text(json.dumps(bad))
                self.assertFalse(ve.allowed(p,result))
            (p/'voice-exception.json').write_text(json.dumps(dict(reply='owner',wavSHA='wav',scriptSHA='script')))
            self.assertTrue(ve.allowed(p,result))
            self.assertTrue(ve.allowed(p/'none',dict(wpm=175)))


if __name__=='__main__':
    unittest.main()
