package rem.dreams;

import java.util.Arrays;
import java.util.function.DoubleFunction;
import org.joml.Quaterniond;
import org.joml.Vector3d;
import rem.api.Frame;
import rem.dreams.Dreams.Score.Point;
import static java.lang.Math.*;
import static rem.dreams.Dreams.Score.DUST_HZ;

/** 每条入边保存独立的姿态。端点继承父线，内部采样与星尘共用歌曲时间网格。 */
final class FlightPath {
    private static final double HALF_WINDOW=.16, RESPONSE=.18, TURN_RATE=toRadians(105);
    private final long first;
    private final double[] times;
    private final Quaterniond[] planes, bodies;

    FlightPath(FlightPath parent,Quaterniond body,double start,double end,DoubleFunction<Point> curve) {
        first=Frame.firstSample(start,DUST_HZ);
        int count=Math.toIntExact(Frame.firstSample(end,DUST_HZ)-first);
        times=new double[count+2];
        planes=new Quaterniond[times.length];
        bodies=new Quaterniond[times.length];
        times[0]=start;
        for(int i=0;i<count;i++) times[i+1]=(first+i)/(double)DUST_HZ;
        times[count+1]=end;
        Quaterniond plane=parent==null?new Quaterniond():parent.arrival();
        Vector3d prev=plane.transformPositiveZ(new Vector3d());
        for(int i=0;i<times.length;i++) {
            double u=(times[i]-start)/(end-start);
            Point a=curve.apply(max(0,u-1e-5)), b=curve.apply(min(1,u+1e-5));
            var dir=new Vector3d(b.x()-a.x(),b.y()-a.y(),b.z()-a.z());
            if(dir.lengthSquared()<1e-22) dir.set(prev);
            else dir.normalize();
            // 只旋转新旧切向之间的夹角，不在音符边界重置螺旋的零相位。
            plane=new Quaterniond().rotationTo(prev,dir).mul(plane).normalize();
            planes[i]=plane;
            // 蝶身看一段弦的走向。短音取整段，分叉处不跨入其他分支。
            double span=HALF_WINDOW/(end-start);
            Point from=curve.apply(max(0,u-span)), to=curve.apply(min(1,u+span));
            double dx=to.x()-from.x(), dy=to.y()-from.y(), dz=to.z()-from.z();
            double yaw=atan2(dx,dz), pitch=atan2(dy,hypot(dx,dz));
            if(body==null) body=new Quaterniond().rotationYXZ(yaw,-pitch,0);
            else if(i>0 && times[i]>times[i-1]) {
                double dt=times[i]-times[i-1];
                var forward=body.transformPositiveZ(new Vector3d());
                double bank=-.16*sin(yaw-atan2(forward.x,forward.z));
                var target=new Quaterniond().rotationYXZ(yaw,-pitch,bank);
                // 按秒限制整体转角，急弯和换音都不会突然甩头。
                double angle=2*acos(min(1,abs(body.dot(target))));
                double blend=min(1-exp(-dt/RESPONSE),TURN_RATE*dt/max(angle,1e-9));
                body=new Quaterniond(body).slerp(target,blend).normalize();
            }
            bodies[i]=body;
            prev=dir;
        }
    }
    Quaterniond arrival() { return planes[planes.length-1]; }
    Quaterniond plane(long tick) { return planes[(int)(tick-first)+1]; }
    Quaterniond body(double t) {
        int i=Arrays.binarySearch(times,t);
        if(i>=0) return bodies[i];
        i=-i-1;
        double f=(t-times[i-1])/(times[i]-times[i-1]);
        return new Quaterniond(bodies[i-1]).slerp(bodies[i],f).normalize();
    }
}
