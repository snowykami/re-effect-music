package rem.client;

import com.google.gson.Gson;
import java.nio.file.*;
import java.util.*;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/** 只接收临时预览实例的生成器差异。所有世界读写都在集成服务端进行。 */
final class LiveBlocks {
    private record Row(int x,int y,int z,String before,String after) {}
    private record Change(BlockPos pos,BlockState before,BlockState after) {}
    private final Director director;
    private final Path file;
    private List<Change> batch;
    private int cursor,applied;
    private boolean busy;
    private long start;
    private String error="";

    LiveBlocks(Director director) {
        this.director=director;
        file=director.mc.gameDirectory.toPath().resolve("blocks.json");
    }
    String status() {
        return batch!=null?"正在更新地图 "+cursor+"/"+batch.size():error;
    }
    void tick(LiveAssets assets) {
        if(!Boolean.getBoolean("rem.liveBlocks") || busy) return;
        var server=director.mc.getSingleplayerServer();
        if(server==null || server.isPublished()) return;
        if(batch==null) {
            if(!Files.isRegularFile(file)) return;
            busy=true;
            start=System.nanoTime();
            Thread.startVirtualThread(()->{
                try {
                    var rows=new Gson().fromJson(Files.readString(file),Row[].class);
                    if(rows.length>32768) throw new IllegalArgumentException("地图差异过大");
                    server.execute(()->prepare(server,rows));
                } catch(Exception e) { fail(e); }
            });
        } else {
            busy=true;
            server.execute(()->apply(server,assets));
        }
    }
    private void prepare(MinecraftServer server,Row[] rows) {
        try {
            var states=new HashMap<String,BlockState>();
            var registry=server.registryAccess().lookupOrThrow(Registries.BLOCK);
            var changes=new ArrayList<Change>();
            for(var row:rows) {
                for(String name:List.of(row.before,row.after))
                    if(!states.containsKey(name)) states.put(name,BlockStateParser.parseForBlock(registry,name,false).blockState());
                changes.add(new Change(new BlockPos(row.x,row.y,row.z),states.get(row.before),states.get(row.after)));
            }
            director.mc.execute(()->{
                batch=changes;
                cursor=applied=0;
                busy=false;
                error="";
            });
        } catch(Exception e) { fail(e); }
    }
    private void apply(MinecraftServer server,LiveAssets assets) {
        try {
            if(Director.active!=director || server.isPublished()) return;
            var world=server.overworld();
            int end=Math.min(batch.size(),cursor+512);
            int count=0;
            for(int i=cursor;i<end;i++) {
                var c=batch.get(i);
                if(!world.isInWorldBounds(c.pos) || !world.hasChunkAt(c.pos) ||
                    c.before.hasBlockEntity() || c.after.hasBlockEntity() ||
                    world.getBlockState(c.pos)!=c.before) continue;
                if(world.setBlock(c.pos,c.after,Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE|Block.UPDATE_SUPPRESS_DROPS)) count++;
            }
            if(end==batch.size()) Files.deleteIfExists(file);
            int changed=count;
            director.mc.execute(()->{
                cursor=end;
                applied+=changed;
                busy=false;
                if(cursor==batch.size()) {
                    assets.done("地图 "+applied+" 块，跳过 "+(cursor-applied)+" 块，",start);
                    batch=null;
                }
            });
        } catch(Exception e) { fail(e); }
    }
    private void fail(Exception e) {
        e.printStackTrace();
        try { Files.move(file,file.resolveSibling("blocks.failed"),StandardCopyOption.REPLACE_EXISTING); }
        catch(java.io.IOException failure) { failure.printStackTrace(); }
        director.mc.execute(()->{ batch=null; busy=false; error="地图更新失败，请检查生成结果"; });
    }
}
