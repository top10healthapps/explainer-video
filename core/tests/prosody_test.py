import sys
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'longform'))
import prosody


class PauseTest(unittest.TestCase):
    def parse(self,text):
        with TemporaryDirectory() as tmp:
            script=Path(tmp)/'sample.txt'
            script.write_text(text)
            return prosody.parse(script)

    def test_sentence_boundaries(self):
        rows=self.parse('Dr. Li saw a U.S. train at 2.5 miles. Why?\n\nNext.\nLast.')
        self.assertEqual(len(rows),4)
        self.assertEqual([r['pause'] for r in rows[:3]],[400,600,350])

    def test_no_stacking_or_spoken_tags(self):
        rows=self.parse('Here. [pause=240]\n\n[rapid] There. [chapter] End.')
        self.assertEqual([r['pause'] for r in rows[:2]],[240,1000])
        self.assertEqual(rows[1]['pace'],'rapid')
        self.assertEqual([r['text'] for r in rows],['Here.','There.','End.'])
        with self.assertRaises(ValueError):
            self.parse('Word. [pause=7000] Last.')

    def test_long_phrase(self):
        self.assertEqual(len(self.parse('word '*55+'.')),1)

    def test_measured_gap(self):
        import numpy as np
        import soundfile as sf
        with TemporaryDirectory() as tmp:
            src,dst=[Path(tmp)/name for name in ('src.wav','dst.wav')]
            x=np.tile([3000,-3000],12000).astype('int16')
            x[9600:14400]=0
            sf.write(src,x,24000)
            for ms in (110,600):
                rows=[dict(text='A',pause=ms,endFrame=12000),dict(text='B',endFrame=24000)]
                edits=prosody.plan(rows,src)
                self.assertEqual(edits,[(400,600,ms)])
                size=prosody.apply(src,dst,edits,rows)
                self.assertEqual(size,19200+24*ms)
                self.assertEqual(rows[-1]['endFrame'],size)
                self.assertEqual(sf.info(dst).frames,size)
