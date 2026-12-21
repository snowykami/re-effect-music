package rem.api;

import static java.lang.Math.*;

/** 将局部圆周从 XY 平面旋转到轨迹法平面，前进方向为正 Z。 */
public final class Orbit {
    private Orbit() {}
    public record Offset(double x,double y,double z) {}
    public static Offset offset(double dx,double dy,double dz,double phase,double radius) {
        double length=sqrt(dx*dx+dy*dy+dz*dz);
        double a=radius*cos(phase),b=radius*sin(phase);
        if(length==0 || length+dz<=1e-12*length) return new Offset(a,dz<0?-b:b,0);
        double z=-(dx*a+dy*b)/length;
        double k=z/(length+dz);
        return new Offset(a+dx*k,b+dy*k,z);
    }
}
