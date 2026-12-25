package rem.cyrene;

import rem.api.Project.Models;
import rem.api.Project.Points;
import rem.api.Project.Sprite;
import java.util.ArrayList;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 一束光沿座圈串起回忆，各席的亮点独立响应起音。 */
final class Chairs {
    private static final double SCALE=1.5, SURFACE=10+.93*SCALE;

    // 绕相册从左侧紫书往后排、右侧、前排依次摆放。朝向独立于位置。
    private record Seat(String prop,double x,double z,double yaw) {
        double facing() { return prop.equals("watch")?yaw+124:yaw; }
        double hitX() { return -110+x+.34*SCALE*sin(toRadians(yaw)); }
        double hitZ() { return z+.34*SCALE*cos(toRadians(yaw)); }
    }
    private static final Seat[] SEATS={
        new Seat("diary",      5.91,  .12, 260),
        new Seat("record",     4.48, 2.17, 220),
        new Seat("bouquet",    2.86, 3.72, 197),
        new Seat("telescope",  -.22, 4.12, 174),
        new Seat("trophy",    -3.48, 3.51, 147),
        new Seat("cat",       -5.83, 1.28, 115),
        new Seat("blade",     -4.84,-1.76,  64),
        new Seat("watch",     -2.83,-3.63,  54),
        new Seat("chart",       .31,-4.19,  -6),
        new Seat("gifts",      3.91,-2.49, -48)
    };
    // 按投影横坐标分配，左手伴奏与右手主旋律各五席。
    private static final int[] BY_PITCH={0,9,1,2,8, 3,4,7,5,6};

    private record Hit(double time, Seat seat, boolean melody, double power, double hold,
                       boolean cover) {
        double turn(double age) { return smooth(age/(cover?.53:.38)); }
    }
    private static double[][] source;
    private static Hit[] events;

    // 模型动作、飞行和落点使用同一份按键表。翻回任意时刻只由起音与延音决定。
    private static synchronized Hit[] score(double[][] notes) {
        if(source==notes && events!=null) return events;
        var list=new ArrayList<Hit>();
        boolean opened=false;
        for(int i=0;i<notes.length;i++) {
            double[] n=notes[i];
            if(n[0]<31.111 || round(n[0]*1000)>=50667) continue;
            boolean melody=n[3]==0;
            int lane=(int)round(4*Math.clamp(melody?(n[1]-70)/14.:(n[1]-38)/27.,0,1));
            // 同时按下的密集和弦按音高散到不同椅子，避免两个音头共用落点。
            int rank=0,count=1;
            int first=i;
            while(first>0 && notes[first-1][0]==n[0]) first--;
            for(int j=first;j<notes.length && notes[j][0]==n[0];j++) {
                if(j==i || notes[j][3]!=n[3]) continue;
                count++;
                if(notes[j][1]<n[1]) rank++;
            }
            if(count>1) lane=(int)round(4.*rank/(count-1));
            Seat seat=SEATS[BY_PITCH[(melody?5:0)+lane]];
            boolean cover=!opened && seat.prop.equals("diary");
            opened|=cover;
            list.add(new Hit(n[0],seat,melody,min(1,n[2]/85.),min(1.7,n[4]),cover));
        }
        source=notes;
        return events=list.toArray(Hit[]::new);
    }

    static void models(Models m,double t,double[][] notes) {
        Hit[] hits=score(notes);
        for(Seat s:SEATS) {
            double motion=0;
            for(Hit hit:hits) {
                double age=t-hit.time;
                if(age<0) break;
                if(hit.seat!=s) continue;
                switch(s.prop) {
                    case "record" -> motion+=.42*smooth(age/1.1);
                    case "watch" -> motion+=smooth(age/.18)/12;
                    case "diary" -> motion+=hit.turn(age);
                }
            }
            m.prop("rem_cyrene:chair",-110+s.x,10,s.z,0,s.yaw,0,SCALE,0);
            // 封面向左展开时让书脊移至座面中心，避免半本书悬在椅外。
            double offset=s.prop.equals("diary")?.214*SCALE*smooth(motion):0;
            double yaw=toRadians(s.yaw);
            m.prop("rem_cyrene:"+s.prop,-110+s.x+offset*cos(yaw),SURFACE+.004,s.z-offset*sin(yaw),0,s.facing(),0,SCALE,
                   s.prop.equals("diary")?motion:motion%1);
        }
    }

    private static final double Y=SURFACE+.014;
    static void draw(Points p,double t,double[][] notes) {
        if(t<31.111 || t>=50.667) return;
        Hit[] hits=score(notes);
        thread(p,t);
        for(Hit hit:hits) {
            double age=t-hit.time;
            if(age<0) break;
            if(age<hit.hold+.42) respond(p,hit,age);
        }
        gather(p,t);
    }

    // 路过近景时让光停在信物边缘。-1 表示相册，尾迹按历史时刻取样，切镜也连续。
    private static final int[] ROUTE={-1,9,8,7,6,5,4,4,3,2,1,0,0,-1};
    private static final double[] TIMES={31.22,32.889,33.778,34.667,35.556,36.444,37.333,
            38.667,39.778,40.444,40.889,41.778,42.667,Crossing.START};
    private static void thread(Points p,double t) {
        if(t>Crossing.START+.7) return;
        // 相册特写里压小光核，拉远后再逐渐展开。
        double size=.28+.72*smooth((t-31.8)/1.85);
        int k=TIMES.length-2;
        for(int i=0;i<66;i++) {
            double at=t-i*.011;
            if(at<TIMES[0]) break;
            if(at>Crossing.START) continue;
            while(k>0 && at<TIMES[k]) k--;
            int from=ROUTE[k], to=ROUTE[k+1];
            double u=(at-TIMES[k])/(TIMES[k+1]-TIMES[k]);
            double v=from<0 || to<0 || from==4 || to==4 || from==0 || to==0
                    ? smooth(u) : u;
            double arch=4*v*(1-v);
            double x,z,y;
            if(from<0 || to<0) {
                Seat seat=SEATS[max(from,to)];
                double r=from<0?v:1-v;
                x=-110+(seat.hitX()+110)*r+.38*arch;
                z=seat.hitZ()*r+.57*arch;
                y=11.25+(Y+.17-11.25)*r+.76*arch;
            } else {
                Seat a=SEATS[from],b=SEATS[to];
                double bow=from==to?1:1+.052*arch;
                x=-110+((a.hitX()+110)*(1-v)+(b.hitX()+110)*v)*bow;
                z=(a.hitZ()*(1-v)+b.hitZ()*v)*bow;
                y=Y+.17+(from==to?.035:.32)*arch;
            }
            double fade=smooth((at-31.22)/.32)*smooth((Crossing.START+.12-t)/.42);
            double life=1-i/66.;
            double sway=.074*sin(at*9)*sin(PI*life);
            double gain=fade*life*life;
            if(i==0) {
                p.sprite(Sprite.STAR,x,y,z,.26*size,0xffefbd,fade);
                p.sprite(Sprite.HALO,x,y,z,.39*size,0xffaf48,.35*fade);
                p.pointLight(x,y,z,0xffc563,.26*fade,1.25);
            } else if(from!=to || i%9==0) {
                p.dot(x+sway,y+sway*.6,z,.041*size,0xffdc85,gain);
                if(i%3==0) p.dot(x-sway,y+.09*sin(at*15),z+sway,.029*size,Stage.PINK,gain*.76);
            }
        }
    }

    // 三股光尘从不同信物回到书页，与三只蝴蝶共用起飞位置和错峰时间。
    private static final int[] SENDERS={0,3,5};
    private static void gather(Points p,double t) {
        for(int i=0;i<SENDERS.length;i++) {
            Seat s=SEATS[SENDERS[i]];
            double age=t-Crossing.start(i);
            if(age< -1.25 || age>.47) continue;
            for(int j=0;j<48;j++) {
                double u=(age+1.25-j*.009)/1.25;
                if(u<0 || u>1) continue;
                double v=smooth(u),arc=sin(PI*v);
                double x=s.hitX()+(-110-s.hitX())*v+arc*(.44*cos(i*3)+.11*sin(j*7));
                double y=Y+.12+(11.25-Y-.12)*v+arc*(.51+.13*i+.09*cos(j*5));
                double z=s.hitZ()*(1-v)+arc*.42*sin(5*v+i);
                p.dot(x,y,z,.05,Crossing.color(i),smooth(5*u)*(1-.76*j/48.)*smooth((.47-age)/.4));
            }
        }
    }

    // 微卷的花瓣随飞行侧翻，花瓣根部带一点金色。
    private static void petal(Points p,double x,double y,double z,double a,double size,double alpha) {
        for(int i=0;i<24;i++) {
            double b=i*PI/12;
            double h=size*(cos(b)-.18*pow(max(0,cos(b)),16));
            double w=size*.61*sin(b)*(1+.38*cos(b));
            p.dot(x+w*cos(a)-h*sin(a),y+h*cos(a)+w*sin(a),z+.45*w*sin(3*a),
                  size*.32,h<0?0xffc68c:Stage.PINK,.78*alpha);
        }
        p.sprite(Sprite.CORE,x,y,z,size*.82,0xffc4ca,.74*alpha);
    }

    private static void respond(Points p,Hit hit,double age) {
        Seat s=hit.seat;
        int tint=hit.melody?Stage.PINK:Stage.ICE;
        double t=hit.time+age;
        double scale=(t>=36.889 && t<39.111 || t>=41.333 && t<42.667)?.48:1;
        double light=(.6+.4*hit.power)*smooth((hit.hold+.42-age)/.47);
        p.pointLight(s.hitX(),Y+.28,s.hitZ(),tint,.38*light*exp(-4*age),1.65);
        p.sprite(Sprite.STAR,s.hitX(),Y,s.hitZ(),(hit.melody?.72:.58)*scale,tint,exp(-age*6));
        // 只留贴着椅面的半圈短涟漪，给翻页、旋转和起蝶留出轮廓。
        if(age<.52) for(int i=-18;i<=18;i++) {
            double dir=toRadians(s.yaw)+i*.087;
            double radius=.21+.36*smooth(age/.52);
            p.dot(-110+s.x+radius*sin(dir),Y+.025,s.z+radius*cos(dir),
                  .039*scale,tint,.72*light*sin(PI*age/.52)*cos(i*.083));
        }
        // 命中后沿座面向道具底部收拢。和弦各自落地，余辉只停在纪念物旁。
        double u=smooth(age/.26);
        double x=-110+s.x,z=s.z;
        p.sprite(Sprite.HALO,s.hitX()*(1-u)+x*u,Y+.05,s.hitZ()*(1-u)+z*u,.68,tint,.22*light);
        double a=toRadians(s.facing()), r=.37;
        double h=.24;
        switch(s.prop) {
            case "bouquet" -> {
                double v=age/(hit.hold+.42);
                petal(p,x+.46*v,Y+1+.35*sin(v*PI)-.44*v,z-.24*v,6*v,.14,light*smooth(age*9));
                return;
            }
            case "telescope" -> { r=-.34; h=.115; }
            case "trophy" -> {
                // 沿奖杯的两支金翼向外扫过，再在顶端汇成一颗星。
                double v=smooth(age/.23);
                for(int side=-1;side<=1;side+=2) {
                    double edge=side*.32*SCALE*sin(toRadians(27))*v;
                    p.sprite(Sprite.CORE,x+edge*cos(a),Y+SCALE*(.23+.29*v),
                             z-edge*sin(a),.17,0xffefab,light*(1-smooth(age/.38)));
                }
                r=0; h=.38+.24*v;
            }
            case "cat" -> { r=.16; h=.22; }
            case "blade" -> { r=.14-.47*smooth(age/.39); a-=toRadians(28); h=.073; }
            case "chart" -> { r=.17*sin(age*9); h=.068+.56*u; }
            case "gifts" -> { r=-.09; h=.21+.14*sin(PI*u); }
            case "record" -> { r=.25*cos(age*4); h=.32+.25*sin(age*4); }
            case "diary" -> {
                double v=hit.turn(age);
                double turn=toRadians(hit.cover?170:166)*v;
                double length=hit.cover?.448:.408;
                r=length*cos(turn)-(hit.cover?.224-.214*v:.002);
                h=.12+length*sin(turn);
            }
            case "watch" -> { r=0; h=.33; }
        }
        double front=s.prop.equals("record")?.025:0;
        p.sprite(Sprite.STAR,x+SCALE*(r*cos(a)+front*sin(a)),Y+SCALE*h,
                z+SCALE*(front*cos(a)-r*sin(a)),(.33+.12*hit.power)*scale,0xffde99,light*smooth(age/.14));
    }
}
