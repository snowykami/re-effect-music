package rem.client.mixin;

import net.minecraft.client.renderer.extract.LevelExtractor;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import rem.client.Director;

@Mixin(LevelExtractor.class)
abstract class StageReloadMixin {
    @Shadow private boolean shouldInvalidateCompiledGeometry;

    // REM-Stage 的方块编号和顶点格式固定，避免 macOS 驱动重新分配旧管线的区块缓冲。
    @Inject(method="extract",at=@At(value="FIELD",target="Lnet/minecraft/client/renderer/extract/LevelExtractor;shouldInvalidateCompiledGeometry:Z",ordinal=0))
    private void remKeepStageGeometry(CallbackInfo ci) {
        if(Director.keepStageFrames>0) shouldInvalidateCompiledGeometry=false;
    }
}
