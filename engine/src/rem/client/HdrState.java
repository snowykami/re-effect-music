package rem.client;

/** 共享的 HDR 运行状态：离线导出直接激活，实时窗口模式由 Vulkan HDR Swapchain 协商成功后激活，否则自动回退 SDR。 */
public final class HdrState {
    public static final boolean REQUESTED = Boolean.getBoolean("rem.hdr");
    public static final boolean LIVE = Boolean.getBoolean("rem.liveHdr");
    public static final boolean REQUESTED_PQ = "pq".equalsIgnoreCase(System.getProperty("rem.hdrMode", "hlg"));

    /** 当前渲染管线是否处于 HDR 模式（离线导出立即生效；实时预览待 Vulkan Swapchain 确认后开启）。 */
    public static volatile boolean active = REQUESTED && !LIVE;
    /** 当前实际生效的传输曲线是否为 PQ（false 表示 HLG）。 */
    public static volatile boolean activePq = REQUESTED_PQ;

    private HdrState() {}
}
