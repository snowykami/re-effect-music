package rem.export;

import net.minecraft.client.MouseHandler;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** 仅隔离导出实例加载，禁止游戏接管桌面光标。 */
@Mixin(MouseHandler.class)
abstract class ExportMouse {
    @Inject(method="grabMouse",at=@At("HEAD"),cancellable=true)
    private void remKeepCursor(CallbackInfo ci) { ci.cancel(); }
}
