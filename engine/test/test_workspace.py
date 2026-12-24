"""不启动 MC 的多作品与设备配置回归测试。"""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import workspace
import runtime

class Workspaces(unittest.TestCase):
    def test_media_cookies_stay_local(self):
        path=self.root/'.env'
        path.write_text('BILIBILI_COOKIE=test\nNCM_COOKIE=test\nREM_EXAMPLE=ok\n')
        workspace.load_env(path)
        self.assertNotIn('BILIBILI_COOKIE',os.environ)
        self.assertNotIn('NCM_COOKIE',os.environ)
        self.assertEqual(os.environ['REM_EXAMPLE'],'ok')

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'测试 空间'
        self.root.mkdir()
        for context in (patch.object(workspace,'root',self.root),
                        patch.object(workspace,'out',self.root/'out'),
                        patch.dict(os.environ,{},clear=True)):
            context.start()
            self.addCleanup(context.stop)
        runtime.discover.cache_clear()
        self.addCleanup(runtime.discover.cache_clear)

    def test_selection(self):
        for name in ('one','two'):
            folder=self.root/'works'/name/'mod'
            folder.mkdir(parents=True)
            (folder/'project.json').write_text(json.dumps({'id':name,'name':name}))
        with self.assertRaises(SystemExit):
            workspace.select()
        a,b=map(workspace.select,['one','two'])
        self.assertNotEqual(workspace.game_dir(a),workspace.game_dir(b))
        os.environ['REM_WORKSPACE']='one'
        self.assertEqual(workspace.select(),a)
        self.assertEqual(workspace.select('two'),b)
        workspace.out.mkdir()
        (workspace.out/'last-workspace').write_text('two')
        self.assertEqual(workspace.select(last=True),b)
        with self.assertRaises(SystemExit):
            workspace.select('../two')

    def test_dotenv(self):
        path=self.root/'.env'
        path.write_text('REM_MC_HOME="客户端 目录"\nREM_MC_VERSION=other\nREM_FONT_EN=\n',encoding='utf-8')
        os.environ['REM_MC_VERSION']='profile'
        workspace.load_env(path)
        self.assertEqual(workspace.configured('REM_MC_HOME'),(self.root/'客户端 目录').resolve())
        self.assertEqual(os.environ['REM_MC_VERSION'],'profile')
        self.assertIsNone(workspace.configured('REM_FONT_EN'))

    def test_fabric_parent(self):
        base=self.root/'client'
        for name,meta in [('26.3',{'libraries':[],'assets':'test'}),
                          ('custom',{'inheritsFrom':'26.3','mainClass':'net.fabricmc.KnotClient'})]:
            folder=base/'versions'/name
            folder.mkdir(parents=True)
            (folder/(name+'.json')).write_text(json.dumps(meta))
        (base/'versions/26.3/26.3.jar').touch()
        (base/'mods').mkdir()
        os.environ['REM_MC_HOME']=str(base)
        with patch.object(runtime,'find_java',return_value=self.root):
            env=runtime.discover()
            self.assertEqual(env.profile,'custom')
            self.assertEqual(env.meta['assets'],'test')
            self.assertEqual(env.libs[0].name,'26.3.jar')
            self.assertEqual(env.version,base.resolve())

if __name__=='__main__':
    unittest.main()
