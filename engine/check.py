from build import compile_to,root,out,discover
from pathlib import Path
import os,runpy,subprocess,tempfile

credit = runpy.run_path(root / "works/endless-dreams/scene/credit.py")
assert credit["CREDIT_LINES"] == ("Produced by", "Snowykami"), "请核对地图署名拼写"
boxes = []
credit["credit"](boxes)
for top, width in ((448, 62), (428, 51)):
    columns = [x for x, _, z, *_, block in boxes if block == "white_concrete" and top-16 <= z <= top]
    assert max(columns) - min(columns) + 1 == width, "请核对地图署名字宽与间距"

cp,jdk=discover().cp,discover().jdk
jars=os.pathsep+str(out/'rem-engine.jar')+os.pathsep+str(out/'rem-dreams.jar')
with tempfile.TemporaryDirectory() as tmp:
    compile_to(Path(tmp),[root/'engine/test/Checks.java',root/'engine/test/SceneLightCheck.java'],jars)
    subprocess.run([jdk/'java','-cp',cp+jars+os.pathsep+tmp,'rem.client.SceneLightCheck'],check=True)
    reference=subprocess.check_output(['node',root/'engine/test/ribbon.cjs'])
    rows=subprocess.check_output([jdk/'java','-cp',cp+jars+os.pathsep+tmp,'Checks',out/'rem/endless-dreams'],input=reference)
    subprocess.run(['node',root/'engine/test/check.cjs'],input=rows,check=True)
