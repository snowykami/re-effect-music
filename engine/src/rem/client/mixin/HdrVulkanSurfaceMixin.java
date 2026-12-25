package rem.client.mixin;

import com.mojang.renderpearl.backend.vulkan.VulkanGpuSurface;
import org.lwjgl.vulkan.VkSurfaceFormatKHR;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyArg;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import rem.client.HdrState;

/** 实时 HDR 预览模式下协商 HDR Swapchain 格式与色彩空间（HLG / PQ），不支持时自动回退 SDR。 */
@Mixin(value = VulkanGpuSurface.class, remap = false)
abstract class HdrVulkanSurfaceMixin {
    private static final int VK_COLOR_SPACE_SRGB_NONLINEAR_KHR = 0;
    private static final int VK_COLOR_SPACE_HDR10_ST2084_EXT = 1000104008;
    private static final int VK_COLOR_SPACE_HDR10_HLG_EXT = 1000104012;

    private static final int VK_FORMAT_A2R10G10B10_UNORM_PACK32 = 58;
    private static final int VK_FORMAT_A2B10G10R10_UNORM_PACK32 = 64;
    private static final int VK_FORMAT_R16G16B16A16_SFLOAT = 97;

    @Unique
    private int remSwapchainColorSpace = VK_COLOR_SPACE_SRGB_NONLINEAR_KHR;

    @Unique
    private static VkSurfaceFormatKHR findFormat(VkSurfaceFormatKHR.Buffer formats, int colorSpace) {
        // macOS CAMetalLayer 开启真 EDR (>1.0 高光亮度) 要求 MTLPixelFormatRGBA16Float (VK_FORMAT_R16G16B16A16_SFLOAT)；
        // Windows HDR10 优先 10-bit UNORM，再回退 16-bit 浮点。
        boolean mac = System.getProperty("os.name", "").toLowerCase(java.util.Locale.ROOT).contains("mac");
        int[] preferred = mac
            ? new int[] {
                VK_FORMAT_R16G16B16A16_SFLOAT,
                VK_FORMAT_A2B10G10R10_UNORM_PACK32,
                VK_FORMAT_A2R10G10B10_UNORM_PACK32
            }
            : new int[] {
                VK_FORMAT_A2B10G10R10_UNORM_PACK32,
                VK_FORMAT_A2R10G10B10_UNORM_PACK32,
                VK_FORMAT_R16G16B16A16_SFLOAT
            };
        for (int fmt : preferred) {
            for (int i = 0; i < formats.remaining(); i++) {
                VkSurfaceFormatKHR candidate = formats.get(formats.position() + i);
                if (candidate.colorSpace() == colorSpace && candidate.format() == fmt) {
                    return candidate;
                }
            }
        }
        return null;
    }

    @Inject(method = "pickSwapchainSurfaceFormat", at = @At("HEAD"), cancellable = true)
    private void remPickHdrSurfaceFormat(VkSurfaceFormatKHR.Buffer formats, CallbackInfoReturnable<VkSurfaceFormatKHR> cir) {
        if (!HdrState.LIVE) return;

        int primary = HdrState.REQUESTED_PQ ? VK_COLOR_SPACE_HDR10_ST2084_EXT : VK_COLOR_SPACE_HDR10_HLG_EXT;
        int secondary = HdrState.REQUESTED_PQ ? VK_COLOR_SPACE_HDR10_HLG_EXT : VK_COLOR_SPACE_HDR10_ST2084_EXT;

        VkSurfaceFormatKHR chosen = findFormat(formats, primary);
        if (chosen == null) {
            chosen = findFormat(formats, secondary);
        }

        if (chosen != null) {
            this.remSwapchainColorSpace = chosen.colorSpace();
            HdrState.active = true;
            HdrState.activePq = (chosen.colorSpace() == VK_COLOR_SPACE_HDR10_ST2084_EXT);
            String curve = HdrState.activePq ? "PQ (ST.2084)" : "HLG (ARIB STD-B67)";
            System.out.println("[REM HDR] 实时窗口已启用 HDR Swapchain: format=" + chosen.format() + ", colorSpace=" + curve);
            cir.setReturnValue(chosen);
        } else {
            this.remSwapchainColorSpace = VK_COLOR_SPACE_SRGB_NONLINEAR_KHR;
            HdrState.active = false;
            System.out.println("[REM HDR] 当前显示器或驱动未暴露 HDR Swapchain 格式，已自动回退 SDR（枚举格式数=" + formats.remaining() + "）");
        }
    }

    @ModifyArg(
        method = "configure",
        at = @At(
            value = "INVOKE",
            target = "Lorg/lwjgl/vulkan/VkSwapchainCreateInfoKHR;imageColorSpace(I)Lorg/lwjgl/vulkan/VkSwapchainCreateInfoKHR;"
        ),
        index = 0
    )
    private int remApplyHdrColorSpace(int originalColorSpace) {
        return HdrState.LIVE ? this.remSwapchainColorSpace : originalColorSpace;
    }
}
