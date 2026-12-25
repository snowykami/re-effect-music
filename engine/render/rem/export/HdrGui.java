package rem.export;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

/** 将 2D 字幕、片头书签与转场的 sRGB 颜色转换至 Rec.2020 203-nit 参考纸白（HLG / PQ），防止纯白字幕过亮刺眼或色域偏移。 */
@Mixin(GuiGraphicsExtractor.class)
abstract class HdrGui {
    @Unique private static final boolean HDR = Boolean.getBoolean("rem.hdr");
    @Unique private static final boolean PQ = "pq".equalsIgnoreCase(System.getProperty("rem.hdrMode", "hlg"));

    @Unique
    private static double srgbToLinear(int channel) {
        double c = (channel & 255) / 255.0;
        return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
    }

    @Unique
    private static double encodePq(double norm1000) {
        double L = Math.clamp(norm1000 * 0.1, 0.0, 1.0);
        double lm = Math.pow(L, 0.1593017578125);
        return Math.pow((0.8359375 + 18.8515625 * lm) / (1.0 + 18.6875 * lm), 78.84375);
    }

    @Unique
    private static double encodeHlgChannel(double e) {
        e = Math.clamp(e, 0.0, 1.0);
        if (e <= 1.0 / 12.0) return Math.sqrt(3.0 * e);
        return 0.17883277 * Math.log(12.0 * e - 0.28466892) + 0.55991073;
    }

    @Unique
    private static int mapToHdrReferenceWhite(int argb) {
        if (!HDR) return argb;
        int a = argb & 0xff000000;
        double r709 = srgbToLinear(argb >> 16);
        double g709 = srgbToLinear(argb >> 8);
        double b709 = srgbToLinear(argb);
        // Rec.709 -> Rec.2020 (ITU-R BT.2087), anchored at 190 nits comfortable subtitle white (0.19 of 1000 nits)
        final double refNitsNorm = 0.190;
        double r = Math.max(0.0, 0.6274040 * r709 + 0.3292820 * g709 + 0.0433136 * b709) * refNitsNorm;
        double g = Math.max(0.0, 0.0690970 * r709 + 0.9195400 * g709 + 0.0113612 * b709) * refNitsNorm;
        double b = Math.max(0.0, 0.0163916 * r709 + 0.0880132 * g709 + 0.8955950 * b709) * refNitsNorm;
        double er, eg, eb;
        if (PQ) {
            er = encodePq(r);
            eg = encodePq(g);
            eb = encodePq(b);
        } else {
            double y = Math.max(1e-6, 0.2627 * r + 0.6780 * g + 0.0593 * b);
            double invOotf = Math.pow(y, -1.0 / 6.0);
            er = encodeHlgChannel(r * invOotf);
            eg = encodeHlgChannel(g * invOotf);
            eb = encodeHlgChannel(b * invOotf);
        }
        int ir = (int) Math.round(Math.clamp(er, 0.0, 1.0) * 255.0);
        int ig = (int) Math.round(Math.clamp(eg, 0.0, 1.0) * 255.0);
        int ib = (int) Math.round(Math.clamp(eb, 0.0, 1.0) * 255.0);
        return a | (ir << 16) | (ig << 8) | ib;
    }

    @ModifyVariable(
        method = "fill(Lcom/mojang/renderpearl/api/pipeline/RenderPipeline;IIIII)V",
        at = @At("HEAD"),
        argsOnly = true,
        ordinal = 4
    )
    private int remHdrFillColor(int color) {
        return mapToHdrReferenceWhite(color);
    }

    @ModifyVariable(
        method = "blit(Lcom/mojang/renderpearl/api/pipeline/RenderPipeline;Lnet/minecraft/resources/Identifier;IIFFIIIIIII)V",
        at = @At("HEAD"),
        argsOnly = true,
        ordinal = 8
    )
    private int remHdrBlitColor(int color) {
        return mapToHdrReferenceWhite(color);
    }
}
