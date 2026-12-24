"""验证已有预览产物的打包刷新，不调用音频编码器或客户端。"""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pack


class PackRefresh(unittest.TestCase):
    def test_existing_outputs_are_refreshed_before_archiving(self):
        for tracks in ('piano', 'none'):
            with self.subTest(tracks=tracks), tempfile.TemporaryDirectory() as tmp, ExitStack() as mocks:
                root = Path(tmp)
                out = root/'out'
                data = out/'rem/demo'
                data.mkdir(parents=True)
                config = root/'works/demo/mod/project.json'
                config.parent.mkdir(parents=True)
                info = dict(id='rem_demo', name='测试', version='1', tracks=['piano'])
                config.write_text(json.dumps(info), encoding='utf-8')
                (data/'show.json').write_text('{}')
                (data/'piano.pcm').write_bytes(b'old audio')
                (out/'rem-engine.jar').write_bytes(b'old engine')
                (out/'rem-demo.jar').write_bytes(b'old model')
                refreshed = False

                def prepare(selected):
                    nonlocal refreshed
                    self.assertEqual(selected, config)
                    (data/'piano.pcm').write_bytes(b'fresh audio')
                    (out/'rem-demo.jar').write_bytes(b'fresh model')
                    refreshed = True

                def export(*args, **kwargs):
                    self.assertTrue(refreshed)
                    return b'{"notes":[[0,60,0,1]]}'

                def encode_audio(cmd, **kwargs):
                    # 只复制测试字节，验证编码器收到的是刷新后的输入。
                    Path(cmd[-1]).write_bytes(Path(cmd[cmd.index('-i')+1]).read_bytes())

                for name, value in (('root', root), ('out', out)):
                    mocks.enter_context(patch.object(pack, name, value))
                mocks.enter_context(patch.object(pack, 'select', return_value=config))
                mocks.enter_context(patch.object(pack, 'project', return_value=info))
                mocks.enter_context(patch.object(pack, 'slug', return_value='demo'))
                mocks.enter_context(patch.object(pack.build, 'prepare', side_effect=prepare))
                mocks.enter_context(patch.object(pack.captions, 'bake'))
                mocks.enter_context(patch.object(pack.stage, 'licenses', return_value=''))
                mocks.enter_context(patch.object(pack, 'add_world'))
                mocks.enter_context(patch.object(pack.subprocess, 'check_output', side_effect=export))
                mocks.enter_context(patch.object(pack.subprocess, 'run', side_effect=encode_audio))
                # minimal 的资源包生成需要一个合法引擎 JAR。
                with ZipFile(out/'rem-engine.jar', 'w') as jar:
                    jar.writestr('assets/demo/example.txt', 'test')
                args = argparse.Namespace(work='demo', tracks=tracks, mods='minimal',
                    shader=None, offline=True, format='mrpack', out=root/'packs', view_distance=18)
                archive = pack.pack(args)
                with ZipFile(archive) as jar:
                    self.assertEqual(jar.read('overrides/mods/rem-demo.jar'), b'fresh model')
                    audio = 'overrides/rem/demo/piano.ogg'
                    if tracks == 'piano':
                        self.assertEqual(jar.read(audio), b'fresh audio')
                    else:
                        self.assertNotIn(audio, jar.namelist())


if __name__ == '__main__':
    unittest.main()
