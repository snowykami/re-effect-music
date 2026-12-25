"""验证启动父加载器已有同名类时，内存作品仍可替换且不锁定 JAR。"""
from pathlib import Path
import os, subprocess, tempfile, zipfile
from build import compile_to, root, out, discover

env=discover()
with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp)
    jars=[]
    for revision in ('旧版','新版'):
        src=base/revision/'src/fixture/Work.java'
        src.parent.mkdir(parents=True)
        src.write_text('''package fixture;
public final class Work implements rem.api.Project {
 public String id(){return "fixture";}
 public String worldName(){return "%s";}
 public Show load(java.nio.file.Path p){return null;}
}'''%revision)
        classes=base/revision/'classes'
        compile_to(classes,[src],os.pathsep+str(out/'rem-engine.jar'))
        jar=base/(revision+'.jar')
        with zipfile.ZipFile(jar,'w') as z:
            z.write(classes/'fixture/Work.class','fixture/Work.class')
            z.writestr('fabric.mod.json','{"entrypoints":{"rem:project":["fixture.Work"]}}')
            z.writestr('assets/fixture/test.txt',revision)
        jars.append(jar)
    probe=base/'ReloadCheck.java'
    probe.write_text('''package rem.client;
import java.nio.file.*;
import rem.api.*;
public class ReloadCheck {
 public static void main(String[] args) throws Exception {
  Path path=Path.of(args[1]);
  var parent=Class.forName("fixture.Work");
  Files.copy(Path.of(args[0]),path,StandardCopyOption.REPLACE_EXISTING);
  var first=new ProjectLoader(path).project();
  Files.copy(Path.of(args[2]),path,StandardCopyOption.REPLACE_EXISTING);
  var second=new ProjectLoader(path).project();
  if(first.getClass()==parent || first.getClass()==second.getClass()
      || !second.worldName().equals("新版") || !first.worldName().equals("旧版")) throw new AssertionError("作品类未替换");
  if(!new String(second.getClass().getResourceAsStream("/assets/fixture/test.txt").readAllBytes(),java.nio.charset.StandardCharsets.UTF_8).equals("新版")) throw new AssertionError("资源未替换");
  Files.delete(path);
  var clock=new Transport(10,()->0L);
  clock.seek(8);clock.region(2,9,true);clock.duration(5);
  if(clock.sample().seconds()!=5 || clock.in()!=2 || clock.out()!=5 || !clock.looping()) throw new AssertionError("时长或循环未收敛");
  var late=new Transport(10,()->0L);
  late.region(8,9,true);
  late.duration(5);
  if(late.looping() || late.in()!=0 || late.out()!=5) throw new AssertionError("失效循环未重置");
  late.region(late.in(),late.out(),true);
  try {
   new ProjectLoader(Path.of(args[3])).project();
   throw new AssertionError("缺失入口类时误用父加载器");
  } catch(java.io.IOException expected) {}
  System.out.println("内存 Child-First 同名类、共享接口、资源替换、文件释放及时长收敛验证通过");
 }
}''')
    broken=base/'broken.jar'
    with zipfile.ZipFile(broken,'w') as z:
        z.writestr('fabric.mod.json','{"entrypoints":{"rem:project":["fixture.Work"]}}')
    classes=base/'probe'
    compile_to(classes,[root/'engine/src/rem/client/ProjectLoader.java',probe],os.pathsep+str(out/'rem-engine.jar'))
    subprocess.run([env.jdk/'java','-cp',env.cp+os.pathsep+str(out/'rem-engine.jar')+os.pathsep+str(jars[0])+os.pathsep+str(classes),
                    'rem.client.ReloadCheck',jars[0],base/'live.jar',jars[1],broken],check=True)
assert not list(out.glob('*.jar.part')), '构建遗留临时 JAR'
