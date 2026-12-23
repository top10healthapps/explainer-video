import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'longform'))
import versions
import settings


class VersionTest(TestCase):
    def test_profile(self):
        self.assertEqual(settings.folder,settings.DOC/'profiles')
        self.assertTrue((settings.DOC/'versions'/('v'+settings.RELEASE['active'])/'README.md').is_file())
        self.assertEqual(settings.voice['version'],settings.RELEASE['voiceDNA'])

    @patch('versions.doc_voice.require',side_effect=ValueError('approval missing'))
    def test_history_is_not_current_config(self,voice):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            self.assertEqual(versions.report(folder)['projectHistory'],'unrecorded')
            versions.record(folder,'script-approved')
            with patch.dict(versions.RELEASE,active='future'):
                r=versions.report(folder)
            self.assertEqual(r['installed']['voiceStatus'],'unavailable')
            self.assertEqual(r['installed']['active'],'future')
            self.assertNotEqual(r['projectHistory'][0]['active'],'future')
