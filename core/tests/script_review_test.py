import json, unittest, tempfile, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"longform"))
import review, dna

class Gate(unittest.TestCase):
    def test_revision(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            for f in review.FILES: (p/f).write_text("draft")
            options={k:{a:k for a in dna.FIELDS} for k in "ABC"}
            (p/"concepts.json").write_text(json.dumps(options))
            (p/"selection.json").write_text(json.dumps(dict(choice="C",digest=dna.digest(options),confirmation="C")))
            with self.assertRaises(ValueError): review.digest(p)
            (p/"review.md").write_text("\n".join("## "+k+" test" for k in review.FIELDS))
            key=review.digest(p)
            (p/"sync.json").write_text(json.dumps(dict(digest=key)))
            with self.assertRaises(ValueError): review.require(p,p/"script.txt")
            with self.assertRaises(ValueError): review.approve(p,key," ")
            review.approve(p,key,"approved in test")
            self.assertEqual(review.require(p,p/"script.txt"),key)
            with self.assertRaises(ValueError): review.require(p,p/"review.md")
            (p/"voice-digest").write_text(key)
            self.assertEqual(review.require(p),key)
            (p/"script.txt").write_text("revised")
            with self.assertRaises(ValueError): review.require(p)
if __name__=="__main__": unittest.main()
