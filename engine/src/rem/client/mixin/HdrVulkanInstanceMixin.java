package rem.client.mixin;

import com.mojang.renderpearl.backend.vulkan.VulkanInstance;
import java.util.Set;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import rem.client.HdrState;

/** 实时 HDR 预览模式下为 Vulkan 实例启用 VK_EXT_swapchain_colorspace 扩展。 */
@Mixin(value = VulkanInstance.class, remap = false)
abstract class HdrVulkanInstanceMixin {
    private static final String EXT_SWAPCHAIN_COLORSPACE = "VK_EXT_swapchain_colorspace";

    @Shadow
    @Final
    private Set<String> enabledExtensions;

    @Shadow
    private Set<String> getSupportedInstanceExtensions() {
        throw new AssertionError();
    }

    @Inject(
        method = "<init>(IZZ)V",
        at = @At(
            value = "INVOKE",
            target = "Lcom/mojang/renderpearl/backend/vulkan/VulkanDebug;create(IZLjava/util/Set;Ljava/util/Set;)Lcom/mojang/renderpearl/backend/vulkan/VulkanDebug;",
            shift = At.Shift.AFTER
        )
    )
    private void remEnableHdrColorSpaceExtension(int debugLevel, boolean enableDebug, boolean enableValidation, CallbackInfo ci) {
        if (!HdrState.LIVE) return;
        if (this.getSupportedInstanceExtensions().contains(EXT_SWAPCHAIN_COLORSPACE)) {
            this.enabledExtensions.add(EXT_SWAPCHAIN_COLORSPACE);
            System.out.println("[REM HDR] 已启用 Vulkan 实例扩展 " + EXT_SWAPCHAIN_COLORSPACE);
        } else {
            System.out.println("[REM HDR] 当前 Vulkan 驱动不支持 " + EXT_SWAPCHAIN_COLORSPACE + "，将回退 SDR");
        }
    }
}
