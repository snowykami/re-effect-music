package rem.export;

import net.minecraft.client.renderer.texture.TextureAtlas;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** 方块贴图只在导出器请求下一演出刻时更新。 */
@Mixin(TextureAtlas.class)
abstract class StageAtlas {
    @Inject(method="tick",at=@At("HEAD"),cancellable=true)
    private void remTick(CallbackInfo ci) {
        if(TextureAtlas.LOCATION_BLOCKS.equals(((TextureAtlas)(Object)this).location())) ci.cancel();
    }
}
