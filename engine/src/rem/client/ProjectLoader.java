package rem.client;

import com.google.gson.JsonParser;
import java.io.*;
import java.net.*;
import java.nio.file.*;
import java.util.*;
import java.util.jar.*;
import rem.api.Project;

/** 整包内存快照：作品优先，共享接口始终由父加载器定义。 */
final class ProjectLoader extends ClassLoader {
    private final Map<String,byte[]> entries=new HashMap<>();
    ProjectLoader(Path path) throws IOException {
        super(Project.class.getClassLoader());
        try(var jar=new JarInputStream(new ByteArrayInputStream(Files.readAllBytes(path)))) {
            JarEntry e;
            while((e=jar.getNextJarEntry())!=null)
                if(!e.isDirectory()) entries.put(e.getName(),jar.readAllBytes());
        }
        if(!entries.containsKey("fabric.mod.json")) throw new IOException("作品 JAR 缺少入口清单");
    }
    boolean same(ProjectLoader other,String name) {
        return other!=null && Arrays.equals(entries.get(name),other.entries.get(name));
    }
    Set<String> resourceNames() { return Collections.unmodifiableSet(entries.keySet()); }
    Project project() throws Exception {
        var meta=JsonParser.parseString(new String(entries.get("fabric.mod.json"),java.nio.charset.StandardCharsets.UTF_8)).getAsJsonObject();
        String name=meta.getAsJsonObject("entrypoints").getAsJsonArray("rem:project").get(0).getAsString();
        var entry=loadClass(name);
        if(entry.getClassLoader()!=this) throw new IOException("作品 JAR 缺少入口类");
        return entry.asSubclass(Project.class).getDeclaredConstructor().newInstance();
    }
    @Override protected synchronized Class<?> loadClass(String name,boolean resolve) throws ClassNotFoundException {
        Class<?> type=findLoadedClass(name);
        if(type==null) {
            boolean shared=name.startsWith("java.") || name.startsWith("javax.") || name.startsWith("jdk.")
                || name.startsWith("sun.") || name.startsWith("rem.api.") || name.startsWith("com.google.gson.");
            byte[] bytes=shared?null:entries.get(name.replace('.','/')+".class");
            type=bytes==null?super.loadClass(name,false):defineClass(name,bytes,0,bytes.length);
        }
        if(resolve) resolveClass(type);
        return type;
    }
    @Override public InputStream getResourceAsStream(String name) {
        byte[] bytes=entries.get(name.startsWith("/")?name.substring(1):name);
        return bytes==null?super.getResourceAsStream(name):new ByteArrayInputStream(bytes);
    }
    @Override public URL getResource(String name) {
        byte[] bytes=entries.get(name);
        if(bytes==null) return super.getResource(name);
        try {
            return URL.of(URI.create("rem-memory:/"+name),new URLStreamHandler() {
                protected URLConnection openConnection(URL url) {
                    return new URLConnection(url) {
                        public void connect() {}
                        public InputStream getInputStream() { return new ByteArrayInputStream(bytes); }
                    };
                }
            });
        } catch(MalformedURLException e) { throw new IllegalArgumentException(e); }
    }
}
