package rem.cyrene;

import rem.api.Project.Models;
import rem.api.Project.Points;
import rem.api.Project.Sprite;
import java.util.ArrayList;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 在固定步长下预积分散页轨迹，播放和跳转只按绝对时间取样。 */
final class Pages {
    private static final double START=125.333, END=130.667, RATE=120;
    private static final double SCALE=.94, PEEL=.33;
    private static final double[] TURNS={120,121.556,122.667,123.556,124.222,124.667,125};
    static double swing(double t) {
        return .52*sin((t-111.111)*PI/(Stage.BEAT*2))*exp(-(t-111.111)/10);
    }

    private record Sample(double x,double y,double z,double pitch,double yaw,double roll) {}
    private record Flight(double onset,int pitch,Sample[] path) {
        Sample at(double age) {
            int i=(int)(age*RATE);
            double s=age*RATE-i,q=1-s;
            Sample a=path[i],b=path[i+1];
            return new Sample(q*a.x+s*b.x,q*a.y+s*b.y,q*a.z+s*b.z,
                q*a.pitch+s*b.pitch,q*a.yaw+s*b.yaw,q*a.roll+s*b.roll);
        }
    }
    private static double[][] source;
    private static Flight[] cache;

    private static synchronized Flight[] flights(double[][] notes){
        if(source==notes && cache!=null) return cache;
        var list=new ArrayList<Flight>();
        double last=-1;
        for(var n:notes) {
            if(n[0]<START || n[0]>=END || n[0]-last<.18) continue;
            list.add(new Flight(n[0],(int)n[1],null));
            last=n[0];
        }
        Flight[] result=list.toArray(Flight[]::new);
        for(int i=0;i<result.length;i++) {
            Flight f=result[i];
            result[i]=new Flight(f.onset,f.pitch,simulate(f,i,bookY(result,f.onset)));
        }
        source=notes;
        return cache=result;
    }

    // 每张纸离开时书芯沉下一层，封皮始终落在秋千上。
    private static double bookY(Flight[] pages,double t) {
        double lost=0;
        for(var f:pages) lost+=smooth((t-f.onset)/.21);
        return 3.45-.062*lost/max(1,pages.length);
    }

    // 从纸面中心沿六节骨骼走到内缘，反推中心位置，页根在放手前固定在书脊上。
    private static Sample bound(double t,double base,double roll,double curl) {
        double x=110.5, y=base+.177*SCALE, angle=roll;
        for(int bone=0;bone<6;bone++) {
            angle+=curl*toRadians(3+5*sin(-bone*.48));
            x-=SCALE*.08*cos(angle);
            y-=SCALE*.08*sin(angle);
        }
        return new Sample(x,y,266.5+swing(t),0,0,toDegrees(roll));
    }

    private static Sample[] simulate(Flight f,int id,double base){
        double dt=1/RATE, phase=id*2.4, side=(id%2==0?1:-1);
        Sample[] frames=new Sample[2+(int)((END-f.onset)*RATE)];
        Sample root=bound(f.onset,base,-.61,1);
        double x=root.x, y=root.y, z=root.z;
        double vx=.98, vy=1.48, vz=(swing(f.onset+dt)-swing(f.onset-dt))/(2*dt);
        double pitch=0, yaw=0, roll=-.61, spin=-3.5;
        for(int i=0;i<frames.length;i++){
            double age=i*dt;
            frames[i]=new Sample(x,y,z,toDegrees(pitch),toDegrees(yaw),toDegrees(roll));
            // 旋转顺序 XYZ。以纸张两面相对来流的法向投影计算动压。
            double nx=cos(roll)*sin(yaw)*sin(pitch)-sin(roll)*cos(pitch);
            double ny=sin(roll)*sin(yaw)*sin(pitch)+cos(roll)*cos(pitch);
            double nz=cos(yaw)*sin(pitch);
            double fan=smooth(age/.86);
            double u=1.04+fan*(side*.86-2.35)+1.12*sin(.81*y+age*2.2+phase)-vx;
            double v=4.35+.7*cos(x*.8+z*.4+age*2.7+phase)-vy;
            double w=.65+.9*cos(1.53*age+phase)-vz;
            double normal=u*nx+v*ny+w*nz;
            // 轻纸有效阻力系数包含空气密度、迎风面积和质量，单位为米与秒。
            double pressure=1.25*normal*abs(normal);
            double drag=.28*sqrt(u*u+v*v+w*w);
            vx+=dt*(pressure*nx+drag*u);
            vy+=dt*(pressure*ny+drag*v-9.81);
            vz+=dt*(pressure*nz+drag*w);
            x+=dt*vx; y+=dt*vy; z+=dt*vz;
            spin+=dt*(.32*pressure*cos(age*5+phase)-3*spin-11*roll);
            roll+=spin*dt;
            pitch+=dt*(.22*w+1.6*sin(age*4+phase)-4*pitch);
            yaw+=dt*(side*(.66+f.pitch/160.)+.28*u);
        }
        return frames;
    }

    static void models(Models m,double t,double[][] notes){
        double z=266.5+swing(t);
        Flight[] pages=flights(notes);
        double base=bookY(pages,t);
        m.prop("rem_cyrene:binding",110.5,3.45,z,0,180,0,SCALE,0);
        m.prop("rem_cyrene:leaves",110.5,base,z,0,180,0,SCALE,0);
        // 风先试探页角，随后每次翻过一页的时间缩短。
        if(t>=118.667 && t<TURNS[0]) {
            double gust=sin(PI*(t-118.667)/(TURNS[0]-118.667));
            sheet(m,bound(t,base,-.16*gust*gust,0),0);
        }
        for(int i=1;i<TURNS.length;i++) {
            if(t<TURNS[i-1] || t>=TURNS[i]) continue;
            double u=(t-TURNS[i-1])/(TURNS[i]-TURNS[i-1]);
            double curl=sin(PI*u);
            sheet(m,bound(t,base,-PI*smooth(u),curl),curl);
        }
        for(var f:pages) {
            double age=t-f.onset;
            if(age< -PEEL) break;
            if(age<0) {
                double u=1+age/PEEL;
                sheet(m,bound(t,base,-.61*u*u,smooth(u)),smooth(u));
            } else sheet(m,f.at(age),1+age%(2./3));
        }
    }

    private static void sheet(Models m,Sample a,double flutter) {
        m.prop("rem_cyrene:loose",a.x,a.y,a.z,a.pitch,a.yaw,a.roll,SCALE,flutter);
    }

    // 每行三点，共五行。用点阵在纸面上写字，飘起时逐渐转向镜头。
    private static final int[][] RUNES={
        {7,4,5,1,3}, {2,7,2,6,2}, {5,5,7,1,1}, {7,1,3,4,7},
        {4,6,5,6,4}, {1,3,5,3,1}, {2,5,2,2,6}, {6,4,7,1,3}
    };

    static void draw(Points p,double t,double[][] notes) {
        double warmth=smooth((t-117.55)/.6)*smooth((END-t)/1.2);
        p.pointLight(110.5,3.96,266.5+swing(t),0xffcd94,.38*warmth,2.2);
        // 横风先卷过樱花，再掀动纸面。花瓣与书页沿同一方向越过秋千。
        for(int i=0;i<48;i++) {
            double start=117.55+i*.205+.12*sin(i*1.7);
            double speed=2.25+2*smooth((start-118)/7);
            double u=(t-start)*speed/12;
            if(u<=0 || u>=1) continue;
            double phase=i*2.4+u*10;
            double x=104.5+12*u;
            double y=4.18+.49*sin(i*4.7)+.29*cos(phase)+1.8*(u-.5)*(u-.5);
            double z=266.5+1.76*sin(i*1.8)+.32*sin(phase);
            double opacity=.74*smooth(u*5)*smooth((1-u)*5);
            for(int j=-2;j<=2;j++) {
                double a=phase*.67;
                p.sprite(Sprite.CORE,x+.027*j*cos(a),y+.027*j*sin(a),z+.016*j*sin(phase),
                         .064-.009*abs(j),j>0?0xffb1bf:0xffdfdb,opacity);
            }
        }
        if(t<START || t>=END || notes==null) return;
        for(var f:flights(notes)) {
            double age=t-f.onset;
            if(age<0) break;
            if(age>=3.12) continue;
            Sample a=f.at(age);
            double rx=toRadians(a.pitch),ry=toRadians(a.yaw),rz=toRadians(a.roll);
            double cx=cos(rx),sx=sin(rx),cy=cos(ry),sy=sin(ry),cz=cos(rz),sz=sin(rz);
            for(int j=0;j<4;j++) {
                // 每隔四分之一拍脱开一个字，沿着这张纸的气流继续上升。
                double wind=max(0,age-(2+j)*2./9);
                if(wind>=2) continue;
                double turn=min(1,wind/.52);
                turn=turn*turn*(3-2*turn);
                double alpha=min(1,age*7)*min(1,(2-wind)*1.8)*min(1,(END-t)*5);
                int side=(j%2==0?-1:1);
                int[] rune=RUNES[(f.pitch+j*3)%RUNES.length];
                double phase=f.pitch*1.7+j*2.4+wind*2.6;
                double twist=.52*sin(phase);
                double drift=side*wind*(.85+.42*cos(phase))+.4*wind*sin(phase);
                double up=wind*(1.65+.34*sin(phase));
                double size=.035+.022*min(1,wind);
                // 与 scene/loose.py 一致，每侧从装订线起六段，逐段累加骨骼转角。
                double k=age%(2./3)*12,frame=floor(k),mix=k-frame;
                for(int col=-1;col<=1;col++) {
                    double reach=.18-col*side*.037*(1-turn),angle=0,x=0,y=0;
                    for(int bone=0;reach>0;bone++,reach-=.08) {
                        double phi=frame*PI/4-bone*.48;
                        double wave=(1-mix)*sin(phi)+mix*sin(phi+PI/4);
                        angle+=toRadians(side*(3+5*wave));
                        x+=side*min(.08,reach)*cos(angle);
                        y+=side*min(.08,reach)*sin(angle);
                    }
                    for(int row=0;row<5;row++) {
                        if((rune[row]&(4>>(col+1)))==0) continue;
                        double z=(j<2?-.27:.27)+(row-2)*.037*(1-turn);
                        // 先跟随纸的三轴姿态，再让笔画正对镜头，保持字形可读。
                        double py=(y+.012)*cx-z*sx;
                        double pz=(y+.012)*sx+z*cx;
                        double px=x*cy+pz*sy;
                        double lx=SCALE*(px*cz-py*sz),ly=SCALE*(px*sz+py*cz);
                        double lz=SCALE*(pz*cy-x*sy);
                        double dx=size*(col*cos(twist)-(row-2)*sin(twist));
                        double dy=size*(col*sin(twist)+(row-2)*cos(twist));
                        p.dot(a.x+lx+turn*(drift+dx),
                              a.y+ly+turn*(up+dy),
                              a.z+lz-turn*.42*wind,
                              .014+.013*turn,j%2==0?0xffcf68:0xfff6dc,alpha*.83);
                    }
                }
            }
        }
    }
}
