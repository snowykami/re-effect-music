package rem.client;

import java.io.IOException;
import java.util.*;
import com.mojang.brigadier.arguments.StringArgumentType;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback;
import net.minecraft.network.chat.Component;
import static net.fabricmc.fabric.api.client.command.v2.ClientCommands.*;

/** 仅在本地导演会话内移动旁观者，不向服务器发送聊天命令。 */
public final class ViewCommands implements ClientModInitializer {
    private static final List<String> ACTIONS=List.of("list","save","remove","last");
    public void onInitializeClient() {
        ClientCommandRegistrationCallback.EVENT.register((dispatcher,context)->{
            dispatcher.register(literal("rem:tp")
                .executes(c->execute(""))
                .then(argument("目标",StringArgumentType.greedyString())
                    .suggests((c,b)->{
                        var d=Director.active;
                        if(d!=null) {
                            var names=new ArrayList<>(ACTIONS);
                            names.addAll(scenes(d).keySet());
                            for(String name:d.viewpoints.names()) {
                                names.add(name);
                                names.add("remove "+name);
                            }
                            for(String name:names) if(name.startsWith(b.getRemaining())) b.suggest(name);
                        }
                        return b.buildFuture();
                    })
                    .executes(c->execute(StringArgumentType.getString(c,"目标")))));
        });
    }
    private static Map<String,Double> scenes(Director d) {
        var result=new LinkedHashMap<String,Double>();
        for(int i=0;i<d.chapters.length;i++) {
            result.put(Integer.toString(i+1),d.chapters[i]);
            result.put(d.show.chapterName(i),d.chapters[i]);
        }
        result.putAll(new TreeMap<>(d.show.viewpoints()));
        return result;
    }
    private static int message(String text) {
        var player=net.minecraft.client.Minecraft.getInstance().player;
        if(player!=null) player.sendSystemMessage(Component.literal("REM · "+text));
        return 1;
    }
    private static int execute(String raw) {
        var d=Director.active;
        if(d==null || Director.EXPORTING || d.mc.player==null || !d.mc.player.isSpectator()
                || d.mc.getSingleplayerServer()==null || d.mc.getSingleplayerServer().isPublished()
                || d.mc.level!=d.level) return message("请在本地作品中按 I 进入导演模式");
        String input=raw.strip();
        var views=d.viewpoints;
        var scenes=scenes(d);
        if(input.isEmpty() || input.equals("list")) {
            var lines=new StringJoiner("  ");
            for(int i=0;i<d.chapters.length;i++) lines.add((i+1)+" "+d.show.chapterName(i));
            new TreeMap<>(d.show.viewpoints()).keySet().forEach(lines::add);
            return message("场景  "+lines+"\n自定义  "+(views.unreadable()?"读取失败":views.names().isEmpty()?"暂无":String.join("  ",views.names()))
                +"\n/rem:tp 名称或编号  ·  last 返回上次自由机位\n/rem:tp save 名称  ·  /rem:tp remove 名称");
        }
        if(input.equals("last")) {
            if(d.waiting) return message("等待场景加载后再返回自由机位");
            if(!d.lastView()) return message("尚未记录自由机位");
            return message("已返回上次自由机位");
        }
        String[] parts=input.split("\\s+",2);
        if(parts[0].equals("save") || parts[0].equals("remove")) {
            if(views.unreadable()) return message("传送点文件读取失败，已保留原文件");
            if(parts.length<2 || !parts[1].matches("[\\p{L}\\p{N}_-]{1,32}"))
                return message("名称请用 1–32 个汉字、字母、数字、下划线或短横线");
            String name=parts[1];
            boolean save=parts[0].equals("save");
            if(ACTIONS.contains(name) || scenes.containsKey(name) || name.matches("[0-9]+"))
                return message("该名称已保留，请换一个名称");
            if(save && views.get(name)!=null) return message("传送点已存在，请换名或先移除旧点");
            if(!save && views.get(name)==null) return message("没有这个自定义传送点");
            try {
                views.update(name,save?new Viewpoints.Point(d.now.seconds(),d.currentView()):null);
            } catch(IOException e) { return message("传送点写入失败，请检查实例的 config/rem 目录"); }
            return message((save?"已保存 ":"已移除 ")+name);
        }
        var time=scenes.get(input);
        var point=views.get(input);
        if(time==null && point==null) return message("找不到传送点，输入 /rem:tp 查看列表");
        double seconds=time!=null?time:point.seconds();
        if(!Double.isFinite(seconds) || seconds<0 || seconds>d.show.duration()) return message("该位置超出演出时长");
        d.inspect(seconds,time!=null?d.show.camera(seconds):point.eye());
        return message("已定位并暂停 · "+input+"，按 C 回到导演机位");
    }
}
