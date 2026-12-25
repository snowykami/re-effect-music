package rem.client.mixin;

import com.mojang.blaze3d.pipeline.MainTarget;
import com.mojang.renderpearl.api.GpuFormat;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;
import rem.client.HdrState;

/** HDR 模式下仅将主帧缓冲升级为 16 位无符号归一化纹理（RGBA16_UNORM），保留动态图集等内部 8 位目标不变。 */
@Mixin(MainTarget.class)
abstract class HdrTarget {
    @Redirect(
        method = "<init>",
        at = @At(
            value = "FIELD",
            target = "Lcom/mojang/renderpearl/api/GpuFormat;RGBA8_UNORM:Lcom/mojang/renderpearl/api/GpuFormat;"
        )
    )
    private static GpuFormat remHdrColorFormat() {
        return HdrState.active ? GpuFormat.RGBA16_UNORM : GpuFormat.RGBA8_UNORM;
    }
}
