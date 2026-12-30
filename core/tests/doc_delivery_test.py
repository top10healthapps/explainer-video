import contextlib, io, json, hashlib, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'skills/explainer-video/scripts'))
sys.path.insert(0, str(ROOT/'core/longform'))
import doc_finalize as delivery
import dna


class Delivery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.channel = Path(tmp.name).resolve()/'DOC'
        self.channel.mkdir()
        self.root = self.channel/'stage'
        self.root.mkdir()
        for name, data in [('doc.json', '{"title":"DOC 7 Test"}'), ('storyboard.json','{}'),
                           ('notes.json','{}'), ('cut.mp4','master')]:
            (self.root/name).write_text(data)
        self.dst = self.channel/'_rendered_source/DOC7-test'
        self.manifest = dict(keep=['doc.json'], generated={})
        self.concept = dict(title='Test', hook='x', pov='y', architecture='z')
        self.side = self.channel/('video-dna-'+dna.digest(self.concept)+'.json')
        self.side.write_text(json.dumps(self.concept))

    def run_delivery(self, apply=True):
        with patch.object(delivery.subprocess,'check_output',return_value='{"streams":[{"codec_type":"audio"},{"codec_type":"video"}]}'), contextlib.redirect_stdout(io.StringIO()):
            delivery.finalize(self.root,7,'Test','cut.mp4',self.manifest,apply,self.channel)

    def test_collect_and_repeat(self):
        for name in ('7_test.en.srt','DOC7-test.json','claims.json','8_other.json','8_other.mp4'):
            (self.channel/name).write_text(name)
        self.manifest['channel_sources']={'claims.json':delivery.digest(self.channel/'claims.json')}
        self.run_delivery(False)
        self.assertTrue(self.side.exists())
        self.assertFalse(self.dst.exists())
        self.run_delivery()
        for name in ('7_test.en.srt','DOC7-test.json','claims.json',self.side.name,'notes.json'):
            self.assertTrue((self.dst/name).is_file())
            self.assertFalse((self.channel/name).exists())
        self.assertEqual((self.channel/'7_test.mp4').read_text(),'master')
        self.assertTrue((self.channel/'8_other.json').exists())
        self.assertTrue((self.channel/'8_other.mp4').exists())
        self.root=self.dst
        (self.channel/'7_test.log').write_text('late')
        self.run_delivery()
        self.run_delivery()
        self.assertEqual((self.dst/'7_test.log').read_text(),'late')
        data={k:{f:f+k for f in dna.FIELDS} for k in 'ABC'}
        data['A']['hook']='x'
        (self.dst/'concepts.json').write_text(json.dumps(data))
        with patch.object(dna,'history',return_value=self.channel), contextlib.redirect_stdout(io.StringIO()) as out:
            dna.main('propose',self.dst)
        self.assertEqual(json.loads(out.getvalue())['recentMatches']['A'],['Test'])

    def test_collision(self):
        (self.root/self.side.name).write_text('do not replace')
        with self.assertRaises(ValueError):
            self.run_delivery()
        self.assertTrue(self.side.exists())
        self.assertFalse(self.dst.exists())

    def test_identical_and_unknown(self):
        (self.root/self.side.name).write_bytes(self.side.read_bytes())
        stray=self.channel/'video-dna-unknown.json'
        stray.write_text('{}')
        self.run_delivery()
        self.assertTrue(stray.exists())
        self.assertFalse(self.side.exists())
        self.assertIn(stray.name,json.loads((self.dst/'_doc_delivery.json').read_text())['unassigned'])
