"""道具编译、UV 转换和骨骼顺序。"""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import props


class Props(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'tile.json'

    def compile(self,bone):
        self.path.write_text(json.dumps({'bones':[bone]}))
        return json.loads(props.compile_model(self.path))[0]

    def test_triangle(self):
        self.path.with_suffix('.obj').write_text(
            'v 0 0 0\nv 1 0 0\nv 0 1 0\nvt 0 0\nvt 1 0\nvt 0 1\nf -3/1 -2/2 -1/3\n')
        face=self.compile({'obj':'tile.obj'})['faces'][0]
        self.assertEqual(face[0],[0,0,0,0,1])
        self.assertEqual(face[2],[0,1,0,0,0])
        self.assertEqual(face[3],face[2])

    def test_sheet(self):
        sheet=dict(columns=8,rows=6,fps=27)
        face=[[0,0,0,0,0],[1,0,0,.125,0],[1,1,0,.125,.125]]
        self.assertEqual(self.compile(dict(sheet=sheet,faces=[face]))['sheet'],sheet)
        for field,value in [('columns',0),('rows',1.5),('fps',-1)]:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError,'图集'):
                self.compile(dict(sheet={**sheet,field:value},faces=[face]))

    def test_bad_input(self):
        for bone,error in [({'parent':0},'父骨骼'),({'obj':'../a.obj'},'同目录'),
                           ({'keys':[[0,0,0,0],[0,0,1,0]]},'递增'),
                           ({'faces':[[[0,0,0]]*3]},'有限数值')]:
            with self.subTest(bone=bone), self.assertRaisesRegex(ValueError,error):
                self.compile(bone)

    def test_showcase(self):
        folder=Path(__file__).resolve().parents[2]/'works/ripples-of-past-reverie/models'
        target=self.path.parent/'jar'
        props.bake(folder,target,'sample')
        for name in ('album','book','record','harp','chair','bouquet','banner'):
            base=target/'assets/sample'
            self.assertTrue((base/'textures/rem_models'/f'{name}.png').is_file())
            data=json.loads((base/'rem_models'/f'{name}.json').read_text())
            self.assertTrue(any(b['faces'] for b in data))
