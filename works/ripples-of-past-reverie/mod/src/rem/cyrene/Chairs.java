package rem.cyrene;

import rem.api.Project.Models;
import rem.api.Project.Points;
import rem.api.Project.Sprite;
import java.util.ArrayList;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 从页边提前飞出，起音时恰好触及道具前方的座面。 */
final class Chairs {
    private static final double SCALE=1.5, SURFACE=10+.93*SCALE;
    private static final double FLIGHT=.58, DROP=.245;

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

    private record Hit(double time, Seat seat, boolean melody, double startX, double power, double hold,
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
            list.add(new Hit(n[0],seat,melody,Stage.pageX(melody,n[1]),min(1,n[2]/85.),min(1.7,n[4]),cover));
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
        for(Hit hit:hits) {
            double age=t-hit.time;
            if(age< -FLIGHT) break;
            if(age<0) {
                if(hit.melody) drift(p,hit,1+age/FLIGHT);
                else if(age>=-DROP) {
                    double u=1+age/DROP;
                    p.sprite(Sprite.STAR,hit.seat.hitX(),Y+.89*(1-u*u),hit.seat.hitZ(),
                             .29,Stage.ICE,smooth(u*3)*.89);
                }
            } else if(age<hit.hold+.42) respond(p,hit,age);
        }
        // 长音的间隙与两个收束和弦，把刚才亮起的几席牵回相册。
        recall(p,t,hits,33.77778);
        recall(p,t,hits,42.66667);
        // 从首次起音重建每席的余光，倒放或跳转时也不会提前点亮。
        for(Seat seat:SEATS) {
            for(Hit hit:hits) {
                if(hit.time>t) break;
                if(hit.seat!=seat) continue;
                ember(p,seat,t,hit.time,hits[hits.length-1].time);
                break;
            }
        }
    }

    private static void ember(Points p,Seat s,double t,double onset,double last) {
        double glow=smooth((t-onset)/.35)*(.8+.2*cos(3*(t-onset)));
        double u=smooth((t-last)/(50.667-last));
        double x=s.hitX()+u*(.85-.38*s.x), z=s.hitZ()+u*(1.6-.33*s.z);
        double y=Y+.12+u*(2.45+.65*sin(s.yaw));
        p.sprite(Sprite.HALO,x,y,z,.55+.31*u,0xffc363,.38*glow);
        p.sprite(Sprite.CORE,x,y,z,.12+.09*u,0xffdf91,glow);
        if(u>0) p.sprite(Sprite.STAR,x,y,z,.42,0xffecae,u*glow);
    }

    private static void drift(Points p,Hit hit,double u) {
        for(int i=0;i<22;i++) {
            double v=u-i*.014;
            if(v<0) break;
            double arch=4*v*(1-v);
            double x=(-110+hit.startX)*(1-v)+hit.seat.hitX()*v+.19*arch*sin(PI*v);
            double z=.08*(1-v)+hit.seat.hitZ()*v;
            double y=11.21*(1-v)+Y*v+1.25*arch;
            double strength=smooth(v*7)*(.62+.38*hit.power);
            if(i==0) petal(p,x,y,z,PI*v+.55,.19,strength);
            else p.dot(x,y,z,.047,0xffc7ae,strength*pow(1-i/22.,1.6)*smooth((1-u)*5));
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
        // 从前缘沿两侧绕过纪念物，让俯视时被椅背挡住的落点也能看见。
        double reach=smooth(age/.24);
        for(int i=0;i<30*reach;i++) {
            double angle=PI*i/30, radius=.51+.17*reach;
            double angle0=toRadians(s.yaw);
            double gain=light*(.52+.48*exp(-6*(reach-i/30.)))*(1-smooth(age/.78));
            for(int side=-1;side<=1;side+=2) {
                double dir=angle0+side*angle;
                p.dot(-110+s.x+radius*sin(dir),Y+.04+.21*reach,s.z+radius*cos(dir),
                      .071*scale,tint,gain);
            }
        }
        // 命中后沿座面向道具底部收拢。和弦各自落地，余辉只停在纪念物旁。
        double u=smooth(age/.26);
        double x=-110+s.x,z=s.z;
        p.sprite(Sprite.HALO,s.hitX()*(1-u)+x*u,Y+.05,s.hitZ()*(1-u)+z*u,.68,tint,.22*light);
        // 起音处向上挑出短促的星芒，俯视时仍能越过明亮椅面和前排椅背。
        double lift=1-pow(1-min(1,age/.55),2);
        for(int i=0;i<(hit.melody?5:3);i++) {
            double angle=2.4*i+s.yaw*.1;
            double rise=lift*(1.12+.27*cos(i*4));
            double radius=lift*(.28+.14*sin(i*5));
            double gain=smooth(age/.06)*smooth((.58-age)/.43);
            p.sprite(Sprite.STAR,s.hitX()+radius*cos(angle),Y+rise,s.hitZ()+radius*sin(angle),
                     (i==0?.30:.16)*scale,i==0?0xffebad:tint,gain);
        }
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

    private static void recall(Points p,double t,Hit[] hits,double end) {
        double age=t-end;
        if(age<.08 || age>.86) return;
        double u=smooth((age-.08)/.65);
        for(Hit hit:hits) {
            if(abs(hit.time-end)>.001) continue;
            for(int i=0;i<40;i++) {
                double v=u-i*.014;
                if(v<0) break;
                double x=hit.seat.hitX()*(1-v)+(-110+hit.startX)*v;
                double y=Y*(1-v)+11.21*v+1.28*v*(1-v);
                double gain=smooth((.86-age)/.2)*smooth(v*6)*(1-i/40.);
                double z=hit.seat.hitZ()*(1-v)+.08*v;
                p.dot(x,y,z,.042,0xffdc97,gain*.84);
                if(i==0) p.sprite(Sprite.STAR,x,y,z,.17,0xffdc97,gain);
            }
        }
    }
}
