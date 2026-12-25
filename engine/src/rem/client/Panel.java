package rem.client;

import java.util.Locale;
import net.minecraft.client.gui.components.ChatComponent.ChatMethod;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.*;
import net.minecraft.network.chat.Component;
import static com.mojang.blaze3d.platform.InputConstants.*;

final class Panel extends Screen {
    private final Director d;
    private boolean restart;
    private static final int MINT=0xff79ead6, TEXT=0xffdae6fa;

    Panel(Director d) {
        super(Component.literal("REM 导演模式"));
        this.d=d;
    }
    @Override public void extractBackground(GuiGraphicsExtractor g,int mx,int my,float delta) {}
    @Override public boolean isPauseScreen() { return false; }
    private int x(double t) { return 10+(int)((width-20)*t/d.show.duration()); }
    boolean help,compact;
    private int barY() { return height-(compact?4:31); }
    private boolean overBar(double mx,double my) {
        int y=barY();
        return mx>=6 && mx<=width-6 && my>=y-9 && my<=(compact?height:y+8);
    }
    private static final String[][] SHORTCUTS = {
        {"空格","播放或暂停","M","切换并记住音轨"},
        {"1–9","跳到对应章节","C","原地脱离或归位"},
        {"← →","前后逐帧","P","开关粒子"},
        {"Shift+I","设置入点","O","设置出点"},
        {"R","切换倍速","L","开关区间循环"},
        {"I","展开或收起","Esc","收起或暂停菜单"},
        {"Home","回到开头","H","快捷键帮助"},
        {"拖动","定位到时间","X","退出导演模式"},
        {"F","全屏或窗口","自由飞行","空格和数字归 MC"},
        {"/rem:tp","列出传送点","save","保存当前机位"}
    };
    private static String time(double seconds) {
        long ms=Math.round(seconds*1000);
        return String.format(Locale.ROOT,"%02d:%02d.%03d",ms/60000,ms/1000%60,ms%1000);
    }
    private boolean overHelp(double mx,double my) {
        return mx>=width-68 && mx<=width-6 && my>=height-22 && my<height-6;
    }
    private void shortcuts(GuiGraphicsExtractor g,int bottom) {
        int w=Math.min(310,width-12),left=(width-w)/2,top=bottom-(24+13*SHORTCUTS.length);
        g.fill(left,top,left+w,bottom,0xf5091321);
        g.fill(left,top,left+w,top+1,MINT);
        g.text(font,"快捷键 · 收起后可拖动底栏",left+10,top+7,MINT);
        g.text(font,"H  收起",left+w-48,top+7,TEXT);
        for(int i=0;i<SHORTCUTS.length;i++) {
            for(int col=0;col<2;col++) {
                int x=left+10+col*w/2,y=top+24+i*13;
                String key=SHORTCUTS[i][2*col];
                if(key.equals("1–9")) key="1–"+Math.min(9,d.chapters.length);
                g.text(font,key,x,y,MINT);
                g.text(font,SHORTCUTS[i][2*col+1],x+39,y,TEXT);
            }
        }
    }
    @Override public void extractRenderState(GuiGraphicsExtractor g,int mx,int my,float delta) {
        String update=d.live.status();
        if(compact) {
            if(!update.isEmpty()) {
                g.fill(5,height-30,15+font.width(update),height-14,0xe8091321);
                g.text(font,update,10,height-26,MINT);
            }
            timeline(g,mx,my);
            return;
        }
        int y=height-56;
        var c=d.clock;
        double t=d.now.seconds(),a=c.in(),b=c.out();
        int chapter=0;
        while(chapter+1<d.chapters.length && d.chapters[chapter+1]<=t) chapter++;
        String state=d.waiting?"加载中":c.playing()?"播放中":"已暂停";
        String track=d.trackName();
        String info=String.format(Locale.ROOT,"%.2f×   %s   %s",c.speed(),track,d.free?"自由机位":"导演机位");
        String title=state+"  "+time(t)+"   "+(chapter+1)+" "+d.show.chapterName(chapter);
        g.fill(4,y,width-4,height-4,0xe8091321);
        g.text(font,font.plainSubstrByWidth(title,width-font.width(info)-28),10,y+6,MINT);
        g.text(font,info,width-10-font.width(info),y+6,TEXT);
        timeline(g,mx,my);
        String hint="空格 播放/暂停    M 音轨    C 机位    I 收起";
        if(!d.effects) hint="粒子已关闭    P 开启粒子";
        if(c.looping()) hint="循环  "+time(a)+" — "+time(b)+"    L 关闭";
        if(!d.warning.isEmpty()) hint=d.warning;
        if(!update.isEmpty()) hint=update;
        if(font.width(hint)>width-84) hint="空格 播放/暂停   I 收起";
        g.text(font,hint,10,y+38,TEXT);
        g.fill(width-68,y+34,width-6,y+50,overHelp(mx,my)?0xff326b69:0xff1c4047);
        g.text(font,help?"H  收起":"H  快捷键",width-61,y+38,MINT);
        String total=d.stats.label();
        int left=width-10-font.width(total);
        g.fill(left-5,y-18,width-4,y-2,0xe8091321);
        g.text(font,total,left,y-14,MINT);
        if(help) shortcuts(g,y-20);
    }
    private void timeline(GuiGraphicsExtractor g,int mx,int my) {
        var c=d.clock;
        int y=barY(),pos=x(d.now.seconds());
        boolean hot=overBar(mx,my)||isDragging();
        int h=compact&&!hot?1:2;
        if(compact) g.fill(0,height-8,width,height,hot?0xbd091321:0x65091321);
        g.fill(10,y-h,width-10,y+h+1,hot?0xff6883aa:0xff435475);
        if(c.looping()) g.fill(x(c.in()),y-h-2,x(c.out()),y+h+3,0x7046a898);
        g.fill(10,y-h,pos,y+h+1,MINT);
        for(double mark:d.chapters) g.fill(x(mark),y-h-2,x(mark)+1,y+h+3,TEXT);
        int handle=compact?4:6;
        g.fill(pos-2,y-handle,pos+3,Math.min(height,y+handle+1),0xffffb269);
        if(hot) {
            int tx=Math.clamp(mx-30,6,width-66);
            g.fill(tx,y-24,tx+60,y-9,0xff253a52);
            g.text(font,time(position(mx)),tx+3,y-21,0xffffcf91);
        }
    }
    private double position(double mx) {
        return Math.clamp((mx-10)/(width-20),0,1)*d.show.duration();
    }
    private void scrub(double mx) { d.seek(position(mx)); }
    public boolean mouseClicked(MouseButtonEvent e,boolean twice) {
        if(e.button()!=MOUSE_BUTTON_LEFT) return false;
        if(!compact && overHelp(e.x(),e.y())) { help=!help; return true; }
        if(!overBar(e.x(),e.y())) return false;
        restart=d.clock.playing() || d.waiting && d.resume;
        d.clock.pause();
        d.resume=false;
        setDragging(true);
        scrub(e.x());
        return true;
    }
    public boolean mouseDragged(MouseButtonEvent e,double dx,double dy) {
        if(isDragging()) scrub(e.x());
        return isDragging();
    }
    public boolean mouseReleased(MouseButtonEvent e) {
        if(!isDragging() || e.button()!=MOUSE_BUTTON_LEFT) return false;
        setDragging(false);
        scrub(e.x());
        if(restart) d.toggle();
        return true;
    }
    public boolean keyPressed(KeyEvent event) {
        int k=event.key();
        if(k==KEY_H) {
            compact=false;
            help=!help;
        } else if(k==KEY_ESCAPE && compact) {
            d.mc.gui.setScreen(new net.minecraft.client.gui.screens.PauseScreen(true));
        } else if(k==KEY_ESCAPE || (k==KEY_I && (event.modifiers()&15)==0)) {
            if(d.free) onClose();
            else {
                compact=!compact;
                help=false;
            }
        } else if(compact && d.mc.options.keyCommand.matches(event)) d.mc.gui.openChatScreen(ChatMethod.COMMAND);
        else if(compact && d.mc.options.keyChat.matches(event)) d.mc.gui.openChatScreen(ChatMethod.MESSAGE);
        else return d.shortcut(k,false) || super.keyPressed(event);
        return true;
    }
}
