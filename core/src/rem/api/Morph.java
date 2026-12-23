package rem.api;

import java.util.List;

/** 按行号保持角色。输入是归一化图像坐标，输出以中心为原点，向右、向上、向观众为正。 */
public final class Morph {
    public record Key(double time, double[][] points) {}
    @FunctionalInterface
    public interface Sink { void point(int id, double x, double y, double z); }

    private final double[] times, phase;
    private final double[][] xy;
    private final double bend, depth;

    public Morph(List<Key> keys, double bend, double depth) {
        if(keys.size()<2 || !(Math.abs(bend)<=2 && Math.abs(depth)<=1))
            throw new IllegalArgumentException("请检查变形关键帧、弧度或纵深");
        this.bend=bend;
        this.depth=depth;
        int n=keys.getFirst().points().length;
        if(n<1 || n>Project.MAX_POINTS) throw new IllegalArgumentException("粒子数量超出范围");
        times=new double[keys.size()];
        xy=new double[times.length][2*n];
        phase=new double[n];
        for(int i=0;i<n;i++) phase[i]=Math.sin(i*2.399963229728653);
        int k=0;
        for(var key:keys) {
            if(!Double.isFinite(key.time()) || key.time()<0 || k>0 && key.time()<=times[k-1] || key.points().length!=n)
                throw new IllegalArgumentException("关键帧时间必须递增且点数必须相同");
            times[k]=key.time();
            for(int i=0;i<n;i++) {
                double[] p=key.points()[i];
                if(p.length!=2 || !(p[0]>=0 && p[0]<=1 && p[1]>=0 && p[1]<=1))
                    throw new IllegalArgumentException("粒子坐标应在零到一之间");
                xy[k][2*i]=p[0]-.5;
                xy[k][2*i+1]=.5-p[1];
            }
            k++;
        }
    }

    public void draw(Frame frame, Sink sink) {
        double t=frame.seconds();
        if(t<times[0] || t>times[times.length-1]) return;
        int k=1;
        while(t>times[k]) k++;
        double u=(t-times[k-1])/(times[k]-times[k-1]);
        // s 采用 Khronos GLSL.std.450 的 SmoothStep，peak 是 REM 的弧线与纵深包络。
        // https://registry.khronos.org/SPIR-V/specs/unified1/GLSL.std.450.pdf#page=19
        double s=u*u*(3-2*u), peak=4*s*(1-s);
        double[] a=xy[k-1], b=xy[k];
        for(int i=0,j=0;i<phase.length;i++,j+=2) {
            double dx=b[j]-a[j], dy=b[j+1]-a[j+1];
            sink.point(i,a[j]+s*dx+peak*bend*dy,a[j+1]+s*dy-peak*bend*dx,
                peak*depth*phase[i]*Math.min(1,4*Math.sqrt(dx*dx+dy*dy)));
        }
    }
}
