package rem.export;

import net.minecraft.client.multiplayer.ClientLevel;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** 隔离导出实例不生成原版随机环境粒子，演出粒子由 REM 自行绘制。 */
@Mixin(ClientLevel.class)
abstract class StageAmbience {
    @Inject(method="animateTick",at=@At("HEAD"),cancellable=true)
    private void remAmbient(int x,int y,int z,CallbackInfo ci) { ci.cancel(); }
}
