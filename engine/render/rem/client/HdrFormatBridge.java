package rem.client;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.renderpearl.api.GpuFormat;
import com.mojang.renderpearl.api.commands.RenderPassDescriptor;
import com.mojang.renderpearl.api.pipeline.BindGroupLayout;
import com.mojang.renderpearl.api.pipeline.ColorTargetState;
import com.mojang.renderpearl.api.pipeline.CompiledRenderPipeline;
import com.mojang.renderpearl.api.pipeline.DepthStencilState;
import com.mojang.renderpearl.api.pipeline.PolygonMode;
import com.mojang.renderpearl.api.pipeline.PrimitiveTopology;
import com.mojang.renderpearl.api.pipeline.RenderPipeline;
import com.mojang.renderpearl.api.pipeline.ShaderType;
import com.mojang.renderpearl.api.vertex.VertexFormat;
import com.mojang.renderpearl.frontend.FrontendRenderPipeline;
import java.util.Collection;
import java.util.Collections;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import net.minecraft.client.renderer.ShaderDefines;
import net.minecraft.resources.Identifier;
import org.joml.Vector4fc;

/** 按当前 RenderPass 绑定的颜色附件实际位深，按需将绘制到 16-bit MainTarget 的原版 2D 管线克隆编译为 RGBA16_UNORM 变体。 */
public final class HdrFormatBridge {
    private static final boolean HDR = Boolean.getBoolean("rem.hdr");
    private static final Map<CompiledRenderPipeline, RenderPipeline> SOURCES =
        Collections.synchronizedMap(new IdentityHashMap<>());
    private static final Map<CompiledRenderPipeline, CompiledRenderPipeline> ADAPTED =
        Collections.synchronizedMap(new IdentityHashMap<>());

    private HdrFormatBridge() {}

    public static void record(RenderPipeline rp, CompiledRenderPipeline cp) {
        if (HDR && rp != null && cp != null) {
            SOURCES.put(cp, rp);
        }
    }

    public static CompiledRenderPipeline adapt(
        CompiledRenderPipeline cp,
        List<RenderPassDescriptor.Attachment<Optional<Vector4fc>>> attachments
    ) {
        if (!HDR || cp == null || attachments == null || attachments.size() != 1) {
            return cp;
        }
        var att = attachments.get(0);
        if (att == null || att.textureView().texture().getFormat() != GpuFormat.RGBA16_UNORM) {
            return cp;
        }
        if (!(cp instanceof FrontendRenderPipeline fp)) {
            return cp;
        }
        var states = fp.colorTargetStates();
        if (states.size() != 1 || states.get(0) == null || states.get(0).format() == GpuFormat.RGBA16_UNORM) {
            return cp;
        }
        var cached = ADAPTED.get(cp);
        if (cached != null && !cached.isClosed()) {
            return cached;
        }
        var s0 = states.get(0);
        var hdrState = new ColorTargetState(s0.blendFunction(), GpuFormat.RGBA16_UNORM, s0.writeMask());
        var rp = SOURCES.get(cp);
        if (rp == null) {
            var wrapped = new FrontendRenderPipeline(
                fp.name(),
                fp.backendRenderPipeline(),
                fp.vertexFormats(),
                fp.uniformIndices(),
                fp.uniforms(),
                List.of(hdrState),
                fp.wantsDepthTexture(),
                fp.pushConstantSize()
            );
            ADAPTED.put(cp, wrapped);
            return wrapped;
        }
        var hdrTargets = new ColorTargetState[] { hdrState };
        var vfs = rp.getVertexFormatBindings().toArray(VertexFormat[]::new);
        var hdrRp = new HdrVariant(
            rp.getLocation().withSuffix("_rem_hdr16"),
            rp.getShaders(),
            rp.getShaderDefines(),
            rp.getBindGroupLayouts(),
            hdrTargets,
            rp.getDepthStencilState(),
            rp.getPolygonMode(),
            rp.isCull(),
            vfs,
            rp.getPrimitiveTopology(),
            rp.pushConstantSize(),
            rp.getSortKey()
        );
        var compiled = RenderSystem.getCompiledPipeline(hdrRp);
        ADAPTED.put(cp, compiled);
        return compiled;
    }

    private static final class HdrVariant extends RenderPipeline {
        HdrVariant(
            Identifier location,
            Map<ShaderType, Identifier> shaders,
            ShaderDefines shaderDefines,
            Collection<BindGroupLayout> bindGroupLayouts,
            ColorTargetState[] colorTargetStates,
            DepthStencilState depthStencilState,
            PolygonMode polygonMode,
            boolean cull,
            VertexFormat[] vertexFormats,
            PrimitiveTopology primitiveTopology,
            int pushConstantSize,
            int sortKey
        ) {
            super(
                location,
                shaders,
                shaderDefines,
                bindGroupLayouts,
                colorTargetStates,
                depthStencilState,
                polygonMode,
                cull,
                vertexFormats,
                primitiveTopology,
                pushConstantSize,
                sortKey
            );
        }
    }
}
