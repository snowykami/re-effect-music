package rem.client.mixin;

import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.renderpearl.api.textures.FilterMode;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.LoadingOverlay;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.resources.ReloadInstance;
import net.minecraft.util.Util;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** 只替换首次资源加载的绘制，完成回调、异常检查和后续重载仍交给原版。 */
@Mixin(LoadingOverlay.class)
abstract class StartupMixin {
    @Shadow @Final private boolean fadeIn;
    @Shadow @Final private ReloadInstance reload;
    @Shadow private long fadeOutStart;
    @Unique private boolean remReady, remFailed;
    @Unique private static final Identifier REM_START=Identifier.parse("rem_engine:startup");

    @ModifyArg(method="extractRenderState",at=@At(value="INVOKE",
        target="Lnet/minecraft/client/gui/GuiGraphicsExtractor;fill(IIIII)V"),index=4)
    private int remFade(int color) {
        return remReady ? 0 : color;
    }

    @Inject(method="extractRenderState",at=@At(value="INVOKE",ordinal=0,
        target="Lnet/minecraft/client/gui/GuiGraphicsExtractor;blit(Lcom/mojang/renderpearl/api/pipeline/RenderPipeline;Lnet/minecraft/resources/Identifier;IIFFIIIIIII)V"),
        cancellable=true)
    private void remStartup(GuiGraphicsExtractor g,int mouseX,int mouseY,float delta,CallbackInfo ci) {
        if(fadeIn || remFailed) return;
        var textures=Minecraft.getInstance().getTextureManager();
        long elapsed=fadeOutStart<0 ? 0 : Util.getMillis()-fadeOutStart;
        if(elapsed>=2000) {
            if(remReady) textures.release(REM_START);
            return; // 原版在这一帧移除覆盖层。
        }
        if(!remReady) {
            try(var in=LoadingOverlay.class.getResourceAsStream("/rem-startup.png")) {
                if(in==null) { remFailed=true; return; }
                var pixels=NativeImage.read(in);
                textures.register(REM_START,new DynamicTexture(()->"REM 启动页",pixels) {
                    { sampler=RenderSystem.getSamplerCache().getClampToEdge(FilterMode.LINEAR); }
                });
                remReady=true;
            } catch(java.io.IOException | RuntimeException e) {
                remFailed=true;
                System.err.println("REM 启动页加载失败："+e);
                return;
            }
        }
        ci.cancel();
        int w=g.guiWidth(), h=g.guiHeight();
        int alpha=Math.clamp((2000-elapsed)*255/1000,0,255)<<24;
        int size=Math.min(h,w*3/2), width=Math.round(size*2400f/1080);
        int left=(w-width)/2, top=(h-size)/2;
        if(width<w || size<h) g.fill(0,0,w,h,alpha|0x060b1c);
        g.blit(RenderPipelines.GUI_TEXTURED,REM_START,left,top,0,0,width,size,2400,1080,2400,1080,alpha|0xffffff);
        int x=w/2, y=top+size*71/100, span=size/4;
        float progress=fadeOutStart>=0 ? 1 : Math.clamp(reload.getActualProgress(),0,1);
        int end=x-span+Math.round(2*span*progress);
        g.fill(x-span,y,x+span,y+1,alpha|0x364361);
        g.fill(x-span,y,end,y+1,alpha|0x91ecff);
        g.fill(end-1,y-1,end+1,y+2,alpha|0xffffff);
        int half=Math.max(12,size/18);
        for(int i=0;i<2;i++) {
            g.blit(RenderPipelines.MOJANG_LOGO,LoadingOverlay.MOJANG_STUDIOS_LOGO_LOCATION,
                x+(i-1)*half,top+size*89/100,i==0?-.0625f:.0625f,i*60,half,half/2,
                120,60,120,120,alpha|0xffffff);
        }
    }
}
