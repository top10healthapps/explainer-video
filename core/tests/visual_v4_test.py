import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"longform"))
import dna
import production
import terrain
import visual


class VisualTest(unittest.TestCase):
    def test_plan_and_overrides(self):
        for name, (_,pattern,_) in visual.CAT.items():
            subject=pattern.split("|")[0]
            self.assertEqual(visual.model(subject),name)
        beat=dict(start=0,end=5,text="Wind turbine at sunset")
        auto=production.plan([beat])[0]
        self.assertEqual((auto["kind"],auto["model"],auto["lighting"]),("simulation","Energy","sunset"))
        self.assertEqual(production.plan([dict(beat,preferred_media="footage")])[0]["kind"],"footage")
        self.assertEqual(production.plan([dict(beat,text="A driver unloads the truck")])[0]["kind"],"footage")

    def test_unknown_shot_is_preserved_for_review(self):
        r={"kind":"simulation","text":"A volcanic eruption"}
        visual.design(r,{},0)
        self.assertEqual(r["visualStatus"],"needs-specific-model")

    def test_projection_and_cues(self):
        geo=[[179,35],[-179,35]]
        pts,window=terrain.projection(geo)
        self.assertLess(pts[0][0],pts[1][0])
        self.assertEqual(window[-2:],(1920,1080))
        self.assertEqual(terrain.projection(geo,True)[1][-2:],(1080,1920))
        r=dict(start=0,end=15,text="Travel from A to B",geoPoints=geo,origin="A",destination="B")
        rows=production.plan([r])
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["kind"],"route")
        data=dict(rows[0],terrainFile="relief.png",terrainSource="DEM",routePoints=pts)
        visual.validate_map(data)
        for times in ([0],[2,1],[0,16]):
            with self.assertRaises(ValueError):
                visual.validate_map(dict(data,routeTimes=times))
        with self.assertRaises(ValueError):
            terrain.projection([[5,91]])

    def test_library_and_history(self):
        with tempfile.TemporaryDirectory() as t, patch.dict(os.environ,{"EXPLAINER_3D_ROOT":t,"FOOTAGE_ROOT":t}):
            root=visual.install()
            for name in visual.CAT:
                self.assertTrue(json.loads((root/name/"model-v4.json").read_text())["parts"])
            example=root/"Maritime/model-v4.json"
            example.write_text("custom")
            visual.install()
            self.assertEqual(example.read_text(),"custom")
            self.assertNotEqual(dna.history(),Path(t)/'DOC')

    def test_manual_files_and_cache(self):
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t)
            board=folder/"storyboard.json"
            rows=[dict(id=1,kind="simulation",file="my-cut.mp4",approved=True),
                  dict(id=2,kind="map",visualMode="manual",file="",approved=False)]
            visual.save(board,rows)
            visual.render(folder)
            self.assertEqual(json.loads(board.read_text()),rows)


if __name__=="__main__":
    unittest.main()
