package rem.api;

/** 同一帧内的镜头和特效共享绝对时间。离散模拟可按自己的频率查找相邻状态。 */
public record Frame(double seconds) {
    public Frame {
        if (!Double.isFinite(seconds) || seconds < 0) throw new IllegalArgumentException("seconds");
    }
    public static Frame at(long index, double fps) {
        if (!Double.isFinite(fps) || fps <= 0) throw new IllegalArgumentException("fps");
        return new Frame(index / fps);
    }
    /** 返回半开时间区间的首个采样序号，跨段共享网格，边界样本仅归下一段。 */
    public static long firstSample(double seconds,int hz) {
        if(!Double.isFinite(seconds) || seconds<0 || hz<=0) throw new IllegalArgumentException("sample");
        long index=(long)(seconds*hz);
        return index/(double)hz<seconds ? index+1 : index;
    }
    /** 仅枚举仍可见的历史事件，按绝对秒数定位，跳转时无需推进游戏刻。 */
    public record Samples(long first,long end,int hz) {
        public double time(long index) { return index/(double)hz; }
    }
    public Samples samples(int hz,double lifetime,double start,double end) {
        if(!(lifetime>=0 && start>=0 && end>=start)) throw new IllegalArgumentException("window");
        long first=firstSample(Math.max(start,seconds-lifetime),hz);
        long limit=firstSample(Math.min(end,Math.nextUp(seconds)),hz);
        return new Samples(first,Math.max(first,limit),hz);
    }
    public record Step(long index, double fraction) {}
    public Step step(double tps) {
        if (!Double.isFinite(tps) || tps <= 0) throw new IllegalArgumentException("tps");
        double t = seconds * tps;
        return new Step((long)t, t - Math.floor(t));
    }
}
