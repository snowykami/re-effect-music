package rem.cyrene;

import rem.api.Project.Models;
import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;

/** 以白键宽度为单位，落音、拖尾和琴键共用同一坐标。 */
record Piano(double x,double y,double z,double unit) {
    static Piano at(double t) {
        if(t<31.111 || t>=172) return new Piano(110.5,2.16,-148.55,.052);
        if(t>=130.667 && t<172) {
            double u=Cyrene.Score.smooth((t-130.667)/23.111);
            return new Piano(110,95+8*u,255+17*u,.52);
        }
        return null;
    }
    private static boolean black(int pitch) {
        return switch(pitch%12){case 1,3,6,8,10 -> true; default -> false;};
    }
    private static final double[] X=new double[109];
    static {
        int white=0;
        for(int k=21;k<=108;k++) X[k]=26-(black(k)?white:white++ + .5);
    }
    static void scoreBook(Models m,double t) {
        double scale=MusicStand.SCALE, angle=MusicStand.ANGLE;
        double x=MusicStand.X,y=MusicStand.Y,z=MusicStand.Z;
        double c=cos(angle),s=sin(angle);
        // 方块绕后上沿旋转。以书脊底面为原点，沿斜面定位背板和挡边。
        m.block("dark_oak_planks",x-1.09*scale,y+.78*scale*s,z+.78*scale*c-1.56*scale,2.18*scale,.06,1.56*scale,-angle);
        m.block("waxed_cut_copper",x-1.105*scale,y-.756*scale*s+.065*c,z-.756*scale*c-.065*s-.075,
                2.21*scale,.122,.075,-angle);
        // 铭牌沿挡边前表面嵌入，随谱架一起倾斜。
        m.prop("rem_cyrene:maker",x,y-.756*scale*s+.004*c-.077*s,
                z-.756*scale*c-.004*s-.077*c,toDegrees(angle),180,0,.92,0);
        m.block("dark_oak_planks",x-.71,2.06,z+.14,1.42,.06,.42,0);
        double top=y+.30*tan(angle)-.055/c;
        for(int side:new int[]{-1,1}) {
            double left=x+side*.54-.05;
            m.block("dark_oak_planks",left,top,z+.30,.1,top-2.06,.1,0);
            m.block("gold_block",left-.012,2.13,z+.288,.124,.07,.124,0);
        }
        m.prop("rem_cyrene:score",x,y,z,37,180,0,scale,MusicStand.turn(t));
    }
    // 浇筑前沿从中央向外移。首和弦落下时中央已成形，第二组落键前铺到第 16 格。
    private static double castAge(double t,double lane) {
        double r=abs(lane);
        return t-130.667-(r<=16 ? .062*(r-16) : .34*(r-16));
    }
    private static double fill(double age) { return Cyrene.Score.smooth((age+.31)/.68); }
    private static double depth(boolean sharp) { return sharp?3.5:6; }

    void stardust(Points p,double t) {
        if(t>=138) return;
        // 最后几颗余星在键面上方拉出弧线，向星图第一笔靠拢。
        double after=Cyrene.Score.smooth((t-132)/2)*Cyrene.Score.smooth((138-t)/1.4);
        if(after>0) for(int j=0;j<320;j++) {
            double a=j*2.4;
            double u=(t-132)*.18+j/320.;
            u-=floor(u);
            double dx=(17-13*u)*sin(a)+1.7*sin(t+6*u);
            double h=u*(8+5*cos(3.2*a));
            p.dot(x+dx,y+h,z+2+3*cos(a),.05+.026*cos(j*5),
                j%3==0?Stage.PINK:Stage.ICE,.68*after*sin(PI*u));
        }
        if(t>=135) return;
        for(int k=21;k<=108;k++) {
            double lane=X[k],age=castAge(t,lane);
            if(age>=1.05) continue;
            boolean sharp=black(k);
            int color=lane>0?Stage.ICE:Stage.PINK;
            double width=sharp?.58:.96, depth=depth(sharp);
            // 每颗星有固定落点。沿键长错开下降，先铺出颗粒表面，再融入亮键。
            for(int j=0;j<96;j++) {
                double a=2.4*j+4.2*k, along=(j/4+.5+.32*sin(a))/24;
                double local=age+.31-.68*along;
                if(local>.55 || (local<-.86 && j%6!=0)) continue;
                double flight=Cyrene.Score.smooth((-local-.23)/.63);
                double alpha=(1-Cyrene.Score.smooth((local-.08)/.47))*
                    (j%6==0?.82:.67*Cyrene.Score.smooth((local+.86)/.55));
                double dx=width*((j%4+.5+.22*cos(a))/4-.5)+flight*(2*sin(a+t)-.21*lane);
                double h=.048+flight*(6+4*cos(a*2+t)+.23*abs(lane));
                double z0=z-unit*(depth*along+flight*4*cos(a));
                p.dot(keyX(k)+unit*dx,y+unit*(h+(sharp?.55:0)),z0,unit*(.119+.023*flight),
                    j%5==0?0xffdc99:color,alpha);
            }
        }
    }

    void models(Models m,double t,double[][] notes) {
        double[] pulse=new double[109];
        for(int idx=Cyrene.Score.firstNoteAt(notes,t-.36);idx<notes.length;idx++) {
            var n=notes[idx];
            double age=t-n[0];
            if(age<0) break;
            if(age<.35) pulse[(int)n[1]]=(1-age/.35)*n[2]/90;
        }
        if(t<31.111 || t>=172) {
            // 岸边的三格石台。琴身、铜嵌边和两盏小提灯避开键面与书页。
            double front=z-6*unit;
            m.block("dark_oak_planks",x-1.47,y-.039,front-.026,2.94,.121,.462,0);
            m.block("gold_block",x-1.47,y-.064,front-.034,2.94,.014,.01,0);
            m.block("waxed_cut_copper",x-1.51,2.024,-149.012,3.02,.066,.13,0);
            m.block("dark_prismarine",x-1.515,1.957,-149.018,3.03,.12,.056,0);
            m.block("gold_block",x-1.515,1.84,-149.021,3.03,.02,.06,0);
            for(int side:new int[]{-1,1}) {
                double post=x+side*1.29;
                m.block("dark_oak_planks",x+side*1.414-.056,y+.024,front,.112,.08,.362,0);
                m.block("waxed_cut_copper",post-.16,2.054,-148.075,.32,.054,.32,0);
                m.block("dark_prismarine",post-.12,2.124,-148.035,.24,.07,.24,0);
                m.block("gold_block",post-.14,2.154,-148.055,.28,.03,.28,0);
                m.luminous("ochre_froglight",post-.095,2.425,-148.01,.19,.271,.19,0,.77);
                for(int a:new int[]{-1,1}) for(int b:new int[]{-1,1})
                    m.block("dark_prismarine",post+.099*a-.014,2.43,-147.929+.099*b,.028,.28,.028,0);
                m.block("dark_prismarine",post-.14,2.466,-148.055,.28,.041,.28,0);
                m.block("waxed_cut_copper",post-.104,2.515,-148.019,.208,.049,.208,0);
                m.block("gold_block",post-.038,2.57,-147.953,.076,.055,.076,0);
                m.block("gold_block",post-.05,1.946,-149.028,.1,.1,.028,0);
            }
        }
        double half=t>=130.667 && t<135 ? min(26.4,16.8+(t-130.667+.31)/.34) : 26.4;
        m.block("dark_oak_planks",x-half*unit,y-.36*unit,z-6*unit,2*half*unit,.48*unit,6.4*unit,0);
        for(int k=21;k<=108;k++) {
            boolean b=black(k);
            double age=t>=130.667 && t<135?castAge(t,X[k]):2;
            double w=(b?.58:.96)*unit,d=depth(b)*unit;
            double left=x+X[k]*unit-w/2, top=y+((b?.55:0)-pulse[k]*.24)*unit;
            String material=b?"black_concrete":"smooth_quartz";
            if(pulse[k]>0) {
                // 演奏优先，起音时始终按下完整琴键。
                m.luminous("pearlescent_froglight",left,top,z-d,w,.38*unit,d,0,pulse[k]);
                continue;
            }
            double front=d*fill(age), solid=d*fill(age-.46);
            if(solid>0) m.block(material,left,top,z-solid,w,.38*unit,solid,0);
            if(front>solid) m.luminous("smooth_quartz",left,top,z-front,w,.38*unit,front-solid,
                                      0,.21*(1-Cyrene.Score.smooth((age-.26)/.57)));
        }
    }
    double keyX(int pitch) { return x+unit*X[pitch]; }
    // 按改编谱的局部拍长把实际按键秒数映射到最近的可用符号。
    private static final int[] TICKS={48,120,240,360,480,720,960,1200,1440,1680,1920};
    private static final Sprite[] GLYPHS={Sprite.NOTE_48,Sprite.NOTE_120,Sprite.NOTE_240,
        Sprite.NOTE_360,Sprite.NOTE_480,Sprite.NOTE_720,Sprite.NOTE_960,Sprite.NOTE_1200,
        Sprite.NOTE_1440,Sprite.NOTE_1680,Sprite.NOTE_1920};
    static Sprite glyph(double onset,double seconds) {
        double beat=onset<176?.888889:onset<179.78?.945:onset<181.78?1:1.1;
        double ticks=seconds*480/beat;
        int i=0;
        while(i+1<TICKS.length && 2*ticks>TICKS[i]+TICKS[i+1]) i++;
        return GLYPHS[i];
    }
    // 以键宽统一两座琴的尺度。向两侧散开，中间留给弹起的音符。
    private void bloom(Points p,double age,double px,double py,double pz,double power,int color,double seed) {
        if(age>=.72) return;
        int count=12+(int)(12*power);
        for(int j=0;j<count;j++) {
            double a=seed+j*2.399963;
            double u=age/(.56+.16*sin(a*3));
            if(u>=1) continue;
            double spread=unit*(1.56+power)*(1-exp(-3*u));
            double dx=(j%2==0?1:-1)*(.72+.54*cos(a));
            double h=unit*(3.2+power)*(1.14-.63*abs(dx))*4*u*(1-u);
            double alpha=(1-u*u)*(.62+.3*power);
            double r=unit*(.145+.053*sin(a*7))*(1-.45*u);
            double x=px+spread*dx,z=pz+spread*.75*sin(a);
            if(j%6==0) p.sprite(Sprite.STAR,x,py+h,z,2.15*r,0xffedc6,alpha);
            else p.sprite(Sprite.CORE,x,py+h,z,r,color,alpha);
        }
    }
    void draw(Points p,double t,double[] n) {
        int k=(int)n[1],color=n[3]==0?Stage.PINK:Stage.ICE;
        double age=t-n[0],power=min(1,n[2]/90.),length=n.length>4?n[4]:.444;
        boolean sharp=black(k), sky=t>=130.667 && t<172;
        double px=keyX(k),pz=z-(sharp?2:4)*unit;
        double press=age<0?0:max(0,1-age/.35)*n[2]/90.;
        double py=y+((sharp?.55:0)+.07-.24*press)*unit;

        // 岸边从上画框外进入。星图出现时逐渐降低发光上限，留出上方轮廓。
        if(age>=-1.8 && age<.11) {
            double mask=sky?Cyrene.Score.smooth((t-137.5)/1.5):0;
            double ceiling=sky?39-29*mask:66;
            double head=max(0,-age)*(sky?24:40);
            if(head>=ceiling) return;
            double tail=1-Cyrene.Score.smooth(age/.11);
            double span=Math.clamp(2.2+length*4,2.5,7)*tail;
            double gain=(.51+.26*power)*tail;
            int count=max(2,(int)ceil(span/.066));
            for(int j=0;j<=count;j++) {
                double u=(double)j/count,h=head+u*span;
                if(h>=ceiling) break;
                double fade=Cyrene.Score.smooth((ceiling-h)/(sky?4:7));
                double alpha=gain*fade*(1-Cyrene.Score.smooth((u-.22)/.78));
                double radius=(sharp?.16:.20)*unit*(1-.36*u);
                p.sprite(Sprite.CORE,px,py+unit*h,pz,radius,color,alpha);
                if(j%4==0) p.sprite(Sprite.HALO,px,py+unit*h,pz,radius*2.4,color,.22*alpha);
            }
        }
        if(age<0 || age>=1.1) return;
        if(age<.48) p.pointLight(px,py+unit*2,pz,color,.72*power*exp(-8*age),unit*11);
        bloom(p,age,px,py,pz,power,color,k*1.37+n[0]*4);
        double hit=exp(-9*age);
        p.sprite(Sprite.HALO,px,py,pz,unit*(.48+.55*hit),color,.65*exp(-5*age));
        p.sprite(Sprite.STAR,px,py,pz,unit*(.21+.56*hit),0xfff5dc,exp(-6*age));
        // 琴键按下后才弹出符号，向键盘前缘漂移，避开同键后续落条。
        double u=(age-.04)/Math.clamp(.56+.42*length,.62,1.04);
        if(u<=0 || u>=1) return;
        double rise=1-pow(1-min(1,u/.84),3),side=tanh(X[k]/5);
        double drift=Cyrene.Score.smooth(u/.85);
        double alpha=Cyrene.Score.smooth(u/.11)*(1-Cyrene.Score.smooth((u-.6)/.4));
        Sprite symbol=glyph(n[0],length);
        p.rotatedSprite(symbol,px+unit*.8*side*drift,py+unit*(.28+3.1*rise),
            pz-unit*(.65+1.22*rise),unit*(symbol==Sprite.NOTE_48?.68:1.03),
            color,.93*alpha,.15*side*drift);
    }
}
