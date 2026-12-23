import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'longform'))
import map_v5 as m


class MapTest(unittest.TestCase):
    def test_modes(self):
        for key,mode in [('alternative','comparison'),('sections','infrastructure'),
                         ('sites','urban'),('boundary','region')]:
            self.assertEqual(m.select({key:[1]}),mode)
        for name,mode in [('overview','overview'),('topographic','topographic'),
                          ('location','locator'),('journey','tracking')]:
            self.assertEqual(m.select({'mapPurpose':name}),mode)

    @patch('terrain.prepare')
    def test_common_projection(self,prepare):
        r=dict(geoPoints=[[-74,40],[-73,41]],alternative=[[-74,40],[-73,42],[-73,41]])
        m.prepare(r,None,None,False)
        self.assertEqual(r['routePoints'],r['overlays']['alternative'][::2])
        self.assertTrue(prepare.called)

    def test_incomplete(self):
        for extra in [dict(routeType='verified'),dict(mapMode='overview'),dict(sections=['bad']),
                      dict(alternative=[[1,2],[3,4]]),dict(mapMode='urban')]:
            with self.assertRaises(ValueError):
                m.prepare(dict(geoPoints=[[1,1],[2,2]],**extra),None,None,False)
