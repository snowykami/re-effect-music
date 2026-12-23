package rem.cyrene;

import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 游标与谱面共用 scene/score.py 烘焙的页内坐标和十六段翻页骨骼。 */
final class MusicStand {
    static final double SCALE=.69, ANGLE=toRadians(37), X=110.5;
    private static final double C=cos(ANGLE), S=sin(ANGLE);
    static final double Y=2.68-.756*(1-SCALE)*S, Z=-147.55-.756*(1-SCALE)*C;
    record Mark(int index,double time,int hand,int page,int x,int y,int top,int stem) {}
    private static final double[] TURNS={64./9,128./9,192./9,256./9,176};

    // 在下一跨页首音附近越过书脊，上一页最后一音仍有时间亮起。
    static double turn(double t) {
        double result=0;
        for(double at:TURNS) result+=Math.clamp(.59+(t-at)/(at==176?.30:.65),0,1);
        return result;
    }

    private record Paper(double x,double height,double angle,double visibility) {
        void ink(Points p,double row,double radius,int rgb,double gain,Sprite type) {
            double z=(row/160-.5)*1.4;
            double lift=.009;
            double h=height+lift*cos(angle);
            p.sprite(type,X-SCALE*(x-lift*sin(angle)),Y+SCALE*(C*h-S*z),Z-SCALE*(S*h+C*z),
                     radius,rgb,gain*visibility);
        }
    }

    private static Paper paper(int page,double col,double turn) {
        boolean left=page%2==0;
        double x=col/128-(left?1:0);
        if(page==0 || page==11) return new Paper(x,.105,0,1);
        int leaf=(page-1)/2;
        double f=Math.clamp(turn-leaf,0,1);
        double h=(left?.009:.012)-.005*leaf;
        if(f==0 || f==1) return new Paper(x,.133+(left?-h:h),0,1);
        // 沿纸面走到符头所在的条带，背向镜头时隐去墨光。
        double k=f*12, lo=floor(k)/12, hi=lo+1./12;
        double wave=sin(PI*lo)+(sin(PI*hi)-sin(PI*lo))*(k-floor(k));
        double a=PI*(smooth(lo)+(smooth(hi)-smooth(lo))*(k-floor(k)))+toRadians(30)*wave;
        double px=0, py=.133;
        for(double d=abs(x);d>0;d-=1./16) {
            double w=min(d,1./16);
            px+=w*cos(a); py+=w*sin(a);
            if(d>1./16) a-=toRadians(4)*wave;
        }
        return new Paper(px-h*sin(a),py+h*cos(a),left?a-PI:a,
                         smooth((left?-1:1)*cos(a)*3));
    }

    static void draw(Points p,double t,Mark[] marks,double[][] notes) {
        if(marks==null) return;
        double turn=turn(t);
        Mark current=null,next=null;
        for(Mark m:marks) {
            if(t<m.time) { next=m; break; }
            current=m;
            double age=t-m.time, length=notes[m.index][4];
            if(age>=length || m.page/2!=(int)floor(turn+.41)) continue;
            int color=m.hand==0?0xff4f94:0x21dfff;
            double gain=(.72+.28*exp(-age*10))*smooth((length-age)/.065);
            Paper head=paper(m.page,m.x+.5,turn);
            head.ink(p,m.y+.5,.029,color,gain,Sprite.CORE);
            Paper stem=paper(m.page,m.x+.5+2*m.stem,turn);
            for(int i=1;i<=11;i++)
                stem.ink(p,m.y+.5-i*m.stem,.0068,color,gain*.92,Sprite.DOT);
        }
        if(current==null) return;
        double col=current.x+.5, lift=0;
        if(next!=null && next.page==current.page && next.top==current.top) {
            double move=smooth(1-(next.time-t)/min(.16,next.time-current.time));
            col+=(next.x-current.x)*move;
            lift=3*sin(PI*move);
        }
        Paper cursor=paper(current.page,col,turn);
        double gain=next==null?smooth((current.time+1.35-t)/.5):1;
        cursor.ink(p,current.top-8-lift,.053,0xffaa25,gain,Sprite.STAR);
        cursor.ink(p,current.top+51,.026,0xffac37,gain,Sprite.STAR);
        for(int i=0;i<=46;i++)
            cursor.ink(p,current.top+i,.0075,0xff9228,gain*.74,Sprite.DOT);
    }
}
