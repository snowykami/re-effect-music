package rem.export;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** 隐藏窗口无需交换桌面缓冲，仍提交 GPU 命令使异步回读继续推进。 */
@Mixin(targets="com.mojang.renderpearl.backend.opengl.GlSurface",remap=false)
abstract class HiddenSurface {
    @Inject(method="present",at=@At("HEAD"),cancellable=true)
    private void remFlush(CallbackInfo ci) {
        if(rem.client.Export.hidden) {
            org.lwjgl.opengl.GL11.glFlush();
            ci.cancel();
        }
    }
}
