from build import compile_to,root,out,discover
from pathlib import Path
import os,subprocess,tempfile
cp,jdk=discover().cp,discover().jdk
jars=os.pathsep+str(out/'rem-engine.jar')+os.pathsep+str(out/'rem-dreams.jar')
with tempfile.TemporaryDirectory() as tmp:
    compile_to(Path(tmp),[root/'engine/test/Checks.java'],jars)
    reference=subprocess.check_output(['node',root/'engine/test/ribbon.cjs'])
    rows=subprocess.check_output([jdk/'java','-cp',cp+jars+os.pathsep+tmp,'Checks',out/'rem/endless-dreams'],input=reference)
    subprocess.run(['node',root/'engine/test/check.cjs'],input=rows,check=True)
