package rem.client;

import java.nio.file.*;
import java.util.*;
import rem.api.Transport;

/** 文件音轨用声卡计时，单音模式用演出时钟派发事件。 */
interface AudioSource extends Transport.Output {
    static Path file(Path dir,String name) {
        for(String suffix:List.of(".pcm",".ogg",".wav")) {
            var path=dir.resolve(name+suffix);
            if(Files.isRegularFile(path)) return path;
        }
        return null;
    }
    static String[] available(Path dir,String[] names) {
        var result=new LinkedHashSet<String>();
        for(var name:names) {
            if(name.equals("note") || name.equals("midi") || file(dir,name)!=null) result.add(name);
        }
        if(file(dir,"original")!=null) result.add("original");
        return result.toArray(String[]::new);
    }
}
