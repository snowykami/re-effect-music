"""离线验证增量构建路由、地图负坐标和调色板差异。"""
import io, sys, unittest, zlib
from unittest.mock import patch
from pathlib import Path
from nbtlib import File, List, Compound, Byte, String, LongArray

sys.path.append(str(Path(__file__).resolve().parents[1]))
import watch, world_delta
from workspace import root

class LiveBuild(unittest.TestCase):
    def test_negative_chunk(self):
        def chunk(words):
            blocks=Compound(palette=List[String](['minecraft:air','minecraft:stone']),data=LongArray(words))
            buf=io.BytesIO()
            File(dict(sections=List[Compound]([Compound(Y=Byte(-1),block_states=blocks)]))).write(buf)
            return {(-2,3):zlib.compress(buf.getvalue())}
        data=[0]*256
        before=chunk(data)
        data[255]=1<<60
        after=chunk(data)
        self.assertEqual(world_delta.changes(before,after),
            [dict(x=-17,y=-1,z=63,before='minecraft:air',after='minecraft:stone')])
        self.assertEqual(world_delta.changes(after,before)[0]['after'],'minecraft:air')
        with self.assertRaises(ValueError):
            world_delta.changes(after,{})

    def test_routes(self):
        work=root/'works/ripples-of-past-reverie'
        config=work/'mod/project.json'
        with patch('watch.subprocess.run') as run:
            watch.rebuild(config,{work/'scene/booth.py',root/'engine/moon.glsl'})
            commands=[call.args[0] for call in run.call_args_list]
            self.assertEqual(commands[0][1],work/'scene/booth.py')
            self.assertEqual(commands[1][-1],'--shader-only')
            self.assertEqual(commands[2][-1],work.name)
            run.reset_mock()
            watch.rebuild(config,{work/'models/booth.png'})
            self.assertEqual(run.call_args.args[0][-1],'--mod-only')
            run.reset_mock()
            watch.rebuild(config,{work/'scene/world.py'})
            run.assert_not_called()
