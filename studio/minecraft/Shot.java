package rem;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.*;
import net.minecraft.client.gui.screens.PauseScreen;
import net.minecraft.client.particle.Particle;
import java.util.concurrent.*;
import java.nio.*;
import com.mojang.blaze3d.platform.NativeImage;
public class Shot implements ClientModInitializer {
 // 从游戏帧缓冲读回，独立于桌面窗口遮挡。逐帧送给编码器，避免在内存中堆积截图。
 private void record(Minecraft m) throws Exception {
  var particles=new Particle[2*585*13];
  var encoder=new ProcessBuilder("ffmpeg","-v","error","-f","rawvideo","-pix_fmt","rgba",
    "-s","1920x1080","-r","24","-i","-","-an","-c:v","libx264","-preset","veryfast",
    "-crf","16","-g","12","-pix_fmt","yuv420p","-movflags","+faststart","lake.mp4")
    .redirectError(ProcessBuilder.Redirect.INHERIT).start();
  var bytes=ByteBuffer.allocate(1920*1080*4).order(ByteOrder.LITTLE_ENDIAN);
  try(var stream=encoder.getOutputStream()){
   for(int frame=0;frame<480;frame++){
    double t=(Boolean.getBoolean("rem.returning")?209.17:15)+frame/24.;
    m.execute(()->{
     if(m.gui.screen() instanceof PauseScreen)m.gui.setScreen(null);
     Aurora.draw(m,t,particles);
    });
    Thread.sleep(frame==0?500:22);
    var ready=new CompletableFuture<NativeImage>();
    m.execute(()->Screenshot.takeScreenshot(m.gameRenderer.mainRenderTarget(),ready::complete));
    try(var image=ready.get(10,TimeUnit.SECONDS)){
     if(image.getWidth()!=1920 || image.getHeight()!=1080)
      throw new IllegalStateException("Unexpected framebuffer "+image.getWidth()+"x"+image.getHeight());
     bytes.asIntBuffer().put(image.getPixelsABGR());
     stream.write(bytes.array());
    }
    if(frame%48==0)System.out.println("REM frame "+frame);
   }
  }
  if(encoder.waitFor()!=0)throw new IllegalStateException("ffmpeg");
  System.out.println("REM capture complete");
 }
 public void onInitializeClient(){
  if (!Boolean.getBoolean("rem.isolatedCapture")) return;
  new Thread(()->{try {
   Minecraft m=Minecraft.getInstance();
   while(!m.isGameLoadFinished())Thread.sleep(250);
   Thread.sleep(2500);
   m.execute(()->{
    m.options.pauseOnLostFocus=false;
    if(Boolean.getBoolean("rem.video"))org.lwjgl.sdl.SDLVideo.SDL_HideWindow(m.getWindow().handle());
    m.options.fov().set(49);
    // 旁观飞行默认把视场角放大到 1.1 倍，会让实拍琴键和预览落点错开。
    m.options.fovEffectScale().set(0.0);
    System.out.println("REM start "+m.gui.screen());
    m.createWorldOpenFlows().openWorld("Midnight",m::stop);
   });
   while(m.player==null)Thread.sleep(500);
   Thread.sleep(3500);
   m.execute(()->{
    if(!m.gui.hud.isHidden())m.gui.hud.toggle();
    m.getConnection().sendCommand(Boolean.getBoolean("rem.returning")?"function rem:returning":"function rem:piano");
   });
   Thread.sleep(10000);
   if(Boolean.getBoolean("rem.video")){
    try{
     record(m);
     m.execute(()->m.getConnection().sendCommand("function rem:play"));
     Thread.sleep(1800);
     m.execute(()->{
      System.out.println("REM tour "+m.player.position());
      m.getConnection().sendCommand("function rem:stop");
     });
     Thread.sleep(500);
    }finally{m.execute(m::stop);}
    return;
   }
   m.execute(()->Aurora.draw(m,19)); Thread.sleep(510);
   m.execute(()->Screenshot.grab(m,false));
   Thread.sleep(2500);
   m.execute(()->m.getConnection().sendCommand("tp @s 12.5 8.38 -12.0 23 14"));
   Thread.sleep(2500);
   m.execute(()->Aurora.draw(m,23));
   Thread.sleep(510);
   m.execute(()->Screenshot.grab(m,false));
   for(String chapter:new String[]{"bridge","river","rain","islands","twins","returning"}){
    Thread.sleep(1500);
    m.execute(()->{
     if(m.gui.screen() instanceof PauseScreen)m.gui.setScreen(null);
     m.options.fov().set(switch(chapter){
      case "bridge" -> 59;
      case "river" -> 68;
      case "rain" -> 48;
      case "islands" -> 57;
      case "twins" -> 72;
      default -> 49;
     });
     m.getConnection().sendCommand("function rem:"+chapter);
    });
    Thread.sleep(3200);
    m.execute(()->Aurora.draw(m,23));
    Thread.sleep(510);
    m.execute(()->Screenshot.grab(m,false));
   }
   Thread.sleep(4000);
   m.execute(m::stop);
  }catch(Exception e){e.printStackTrace();}},"REM").start();
 }
}
