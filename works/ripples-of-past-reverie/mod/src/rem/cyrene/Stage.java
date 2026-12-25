package rem.cyrene;

import rem.api.Project.Models;
import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;

/** 世界坐标均与 scene/reverie.py 共用，回看时从谱面重建。 */
final class Stage {
    static final double BEAT=.888889;
    static final int PINK=0xff96bd, ICE=0x89efff;

    static void models(Models m,double t,double[][] notes,String language) {
        if(Ensemble.active(t)) { Ensemble.models(m,t,language,notes); return; }
        var piano=Piano.at(t);
        if(t<50.667) Opening.models(m,t);
        if(piano!=null) piano.models(m,t,notes);
        if(t<31.111 || t>=172) {
            Piano.scoreBook(m,t);
            // 水庭石台前接出木踏板，让琴凳四脚都落在实处。
            m.block("spruce_planks",109.45,1.02,-150.12,2.1,.18,1.14,0);
            m.block("dark_oak_planks",109.85,1.48,-149.92,1.3,.09,.64,0);
            m.block("blue_terracotta",109.87,1.55,-149.90,1.26,.07,.60,0);
            for(double x:new double[]{109.91,110.99}) for(double z:new double[]{-149.86,-149.44})
                m.block("dark_oak_planks",x,1.39,z,.10,.37,.10,0);
            m.block("spruce_planks",110,1.02,-149,1,.18,1,0);
            m.block("dark_oak_planks",110,2,-148.72,1,.98,.72,0);
            m.prop("rem_cyrene:snowykami",110.5,1.70,-149.54,0,0,0,1,t);
        }
        if(t>=31.111 && t<50.667) {
            Chairs.models(m,t,notes);
            m.block("cherry_planks",-111.2,11,-.85,2.4,.16,1.7,0);
            m.block("stripped_cherry_log",-110.25,10.84,-.25,.5,.84,.5,0);
            m.prop("rem_cyrene:album",-110,11,0,0,180,0,1,t-43.333);
        }
        if(t>=111.111 && t<130.667) {
            Harp.GARDEN.model(m);
            // 在树根与琴座之间留出草地，低矮花丛避开琴弦轮廓。
            for(int i=0;i<7;i++) {
                double x=112.6+i*.39,z=270.25+.32*cos(i*1.8);
                double h=.28+.17*sin(i*1.6);
                m.block("azalea_leaves",x,3+h,z,.52,h,.51,0);
                if(i%2==0) m.block("flowering_azalea_leaves",x+.04,3+h+.19,z,.41,.20,.43,0);
            }
            double swing=Pages.swing(t);
            for(double x:new double[]{109,112})
                for(int i=0;i<40;i++)
                    m.block("stripped_spruce_log",x,13-i*.24,266.5+swing*i/40,.075,.26,.075,0);
            m.block("cherry_planks",108.8,3.45,265.75+swing,3.4,.22,1.5,0);
            Pages.models(m,t,notes);
        }
    }

    private static void splash(Points p,double age,double pitch,double power,int color) {
        double x=110.5+(88-pitch)*.14;
        if(age>=1.35) return;
        if(age<0) {
            p.sprite(Sprite.CORE,x,.045-6*age,-154,.065,color,power);
            return;
        }
        p.waterRipple(x,.045,-154,color,.98*power,age);
        for(int j=0;j<18;j++) {
            double u=age*(1.4+.48*cos(j*4));
            if(u>=1) continue;
            p.dot(x+u*.36*sin(j*2.4),-.065+u*(1-u)*power,-154+u*.36*cos(j*2.4),
                  .023,color,(1-u)*power);
        }
    }

    static double rail(double t) {
        return 52+31*Cyrene.Score.smooth((t-76)/19.333)+12*Cyrene.Score.smooth((t-95.333)/15.778);
    }
    static double wave(double t,double u) { return sin(u*PI*2-t*PI/(4*BEAT)); }

    static double pageX(boolean melody,double pitch) {
        double fraction=Math.clamp(melody?(pitch-65)/26:(pitch-36)/34,0,1);
        return (melody?-.15:.8)-.65*fraction;
    }

    static void draw(Points p,double t,double[][] notes,double[][] pins,rem.api.Morph.Key[] stars,double[] strokes,Constellations.Butterfly[] flock) {
        if(Ensemble.active(t)) { Ensemble.draw(p,t,notes,pins); return; }
        if(t>=111.111 && t<130.667) Harp.GARDEN.draw(p,t,notes,pins);
        if(t>=117.55 && t<130.667) Pages.draw(p,t,notes);
        if(t<31.111 || t>=172) for(int side:new int[]{-1,1})
            p.pointLight(110.5+side*1.29,2.29,-147.92,0xffbf78,.32,1.85);
        if(t<31.111) Opening.draw(p,t);
        if(t>=172) Farewell.draw(p,t,notes);
        if(t>=31.111 && t<50.667) {
            Chairs.draw(p,t,notes);
            return;
        }
        var piano=Piano.at(t);
        if(t>=130.667 && t<172) {
            piano.stardust(p,t);
            Constellations.prelude(p,t,piano,notes);
            if(t>=166.666687) Constellations.depart(p,t,stars[1].points(),flock);
            else if(t>=138) Constellations.rise(p,t,notes,piano,stars,strokes);
            // 星带随拍点呼吸，留出中央的琴键落音区。
            for(int i=0;i<1600;i++) {
                double x=44*sin(i*12.13);
                double h=109+.26*x+13*cos(i*2.4)*sin(i*3.21);
                p.dot(110+x,h,296+sin(i*6.78)*9,.036+(i%7)*.009,
                      i%3==0?PINK:ICE,.35+.22*cos(t*PI/BEAT+i));
            }
        }
        double rail=rail(t);
        double lift=-6.4*Cyrene.Score.smooth((t-90.667)/5.8)
                +3.7*Cyrene.Score.smooth((t-98.889)/6.5);
        double story=Cyrene.Score.smooth((t-90.5)/1.5);
        if(t>=76 && t<111.111) {
            Origins.draw(p,t);
            Bloom.draw(p,t);
            Candle.draw(p,t);
            double quiet=Cyrene.Score.smooth((t-92.55)/.45)*Cyrene.Score.smooth((99.5-t)/.5);
            for(int i=0;i<=300;i++) {
                double u=i/300.,x=115.5+10*(2*u-1);
                double wave=wave(t,u);
                for(int line=-2;line<=2;line++)
                    p.dot(x,9.5+lift+line*.29+.46*wave,rail+10+3*wave,.043,0xffdda2,(.44-.3*story)*sin(PI*u)*(1-.32*quiet*Cyrene.Score.smooth((5-abs(x-115.5))/2)));
            }
        }
        for(int idx=Cyrene.Score.firstNoteAt(notes,t-2.61);idx<notes.length;idx++) {
            var n=notes[idx];
            double age=t-n[0],pitch=n[1],power=n[2]/90.;
            if(age>2.6) continue;
            if(age< -1.8) break;
            boolean high=n[3]==0;
            int color=high?PINK:ICE;
            if(piano!=null) {
                if(t<31.111 && n[0]>=31.111 || t>=130.667 && t<172 && (n[0]<130.6665 || n[0]>=172)
                        || t>=172 && n[0]<172) continue;
                piano.draw(p,t,n);
                if((t<5 || t>=177) && (n[0]<3 || n[0]>=177 && n!=notes[notes.length-1]))
                    splash(p,age,pitch,power,color);
                continue;
            }
            double fade=age<0?Cyrene.Score.smooth(1+age/.8):1-age/2.6;
            if(t<111.111) {
                if(n[0]<76 || n[0]>=111.111 || age<-.8) continue;
                // 起音穿过五线谱中线，沿水道向远处延伸。
                double dx=(64-pitch)*.32;
                double x=115.5+dx+story*copySign(3.4-.24*abs(dx),dx);
                fade*=1-.42*story;
                double wave=sin((x-105.5)*PI/10-t*PI/(4*BEAT));
                double z=rail+10+3*wave+age*4;
                double y=9.5+lift+.46*wave+age*2.25;
                p.rotatedSprite(high?Sprite.NOTE_240:Sprite.NOTE_480,x,y,z,.58,color,fade,.18*sin(pitch+age));
                if(age>=0 && age<.74) {
                    for(int j=0;j<36;j++) {
                        double a=2*PI*j/36;
                        double r=.19+age*(.7+power);
                        p.dot(x+cos(a)*r,y+sin(a)*r,z,.047,color,(1-age/.74)*(1-.65*story));
                    }
                }
            } else {
                if(!high || age<0 || n[0]<111.111 || n[0]>=130.6665) continue;
                double pageZ=266.5+Pages.swing(t);
                if(age<.32) p.sprite(Sprite.STAR,110.5+pageX(high,pitch),3.66,pageZ,.32,color,exp(-10*age));
                for(int j=0;j<68;j++) {
                    double u=age-j*.014;
                    if(u<0) break;
                    double x=110.5+pageX(high,pitch)+(68-pitch)*.12*u;
                    double y=3.66+u*(1.6+power)+.24*sin(u*4);
                    double z=pageZ+u*cos(pitch);
                    if(j==0) {
                        Constellations.flower(p,x,y,z,.06+.28*min(1,u),color,fade);
                        continue;
                    }
                    p.dot(x,y,z,.038,color,fade*(1-j/68.));
                }
            }
        }
    }
}
