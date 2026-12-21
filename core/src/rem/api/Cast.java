package rem.api;

import java.util.*;
import static java.lang.Math.*;

/** 按出发时间分配角色，返回数组以终点编号索引。每个声部使用独立的实例。 */
public final class Cast {
    private record Last(double time,double x,double vx) {}
    private final List<Last> last=new ArrayList<>();
    private int[] previous={};
    public int[] assign(double start,double end,double[] from,double[] to,Topology.Edge[] edges) {
        if(!(end>start) || edges.length!=to.length)
            throw new IllegalArgumentException("expected one incoming edge per target");
        int[] ids=new int[to.length];
        Arrays.fill(ids,-1);
        var used=new BitSet();
        for(var e:edges) {
            if(used.get(e.to())) throw new IllegalArgumentException("duplicate target");
            used.set(e.to());
        }
        used.clear();
        // 每个分叉仅一条子线继承原角色，优先保持运动方向。
        for(int i=0;i<previous.length;i++) {
            int id=previous[i], best=-1;
            Last old=last.get(id);
            if(old.time!=start) continue;
            double cost=Double.POSITIVE_INFINITY;
            for(var e:edges) if(e.from()==i) {
                double dx=to[e.to()]-from[i];
                double turn=abs(atan(dx/(end-start))-atan(old.vx));
                double c=abs(dx)+turn;
                if(c<cost) { best=e.to(); cost=c; }
            }
            if(best>=0) { ids[best]=id; used.set(id); }
        }
        // 按回归所需的横向速度选择空闲角色，只有超过并发峰值才增加角色。
        for(var e:edges) {
            if(ids[e.to()]>=0) continue;
            int best=-1;
            double cost=Double.POSITIVE_INFINITY;
            for(int id=0;id<last.size();id++) {
                Last old=last.get(id);
                if(used.get(id) || old.time>=start) continue;
                double gap=start-old.time;
                double c=abs(old.x-from[e.from()])/gap;
                if(c<cost) { cost=c; best=id; }
            }
            if(best<0) { best=last.size(); last.add(new Last(end,0,0)); }
            ids[e.to()]=best;
            used.set(best);
        }
        for(var e:edges) {
            double x=to[e.to()];
            last.set(ids[e.to()],new Last(end,x,(x-from[e.from()])/(end-start)));
        }
        previous=ids.clone();
        return ids;
    }
}
