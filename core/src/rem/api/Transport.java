package rem.api;

import java.util.function.LongSupplier;

/** 有声时以音频输出帧为基准，静音时切换到单调时钟。 */
public final class Transport implements AutoCloseable {
    public interface Output extends AutoCloseable {
        void start(double seconds, double rate);
        double elapsed();
        void stop();
        void close();
    }
    private final LongSupplier nanos;
    private double duration;
    private Output output;
    private double anchor, speed = 1, in, out;
    private long started;
    private boolean playing, loop;

    public Transport(double duration, LongSupplier nanos) {
        if (!Double.isFinite(duration) || duration <= 0) throw new IllegalArgumentException("duration");
        this.duration = this.out = duration;
        this.nanos = nanos;
    }
    /** 更新演出长度，保留播放位置和仍有效的循环范围。调用前暂停。 */
    public void duration(double next) {
        if(!Double.isFinite(next) || next<=0) throw new IllegalArgumentException("无效演出时长");
        boolean full=in==0 && out==duration && !loop;
        duration=next;
        anchor=Math.min(anchor,next);
        out=full?next:Math.min(out,next);
        if(out-in<.05) {
            in=0;
            out=duration;
            loop=false;
        }
    }
    public boolean playing() { return playing; }
    public double speed() { return speed; }
    public boolean looping() { return loop; }
    public double in() { return in; }
    public double out() { return out; }
    public void region(double a, double b, boolean enabled) {
        if (!(a >= 0 && b <= duration && b-a >= .05)) throw new IllegalArgumentException("loop");
        in = a;
        out = b;
        loop = enabled;
        if (enabled && (anchor < a || anchor >= b)) seek(a);
    }
    public Frame sample() {
        if (!playing) return new Frame(anchor);
        double elapsed = output == null ? (nanos.getAsLong()-started)*1e-9 : output.elapsed();
        double time = anchor + speed * elapsed;
        if (loop && time >= out) {
            seek(in + (time-out) % (out-in));
            return new Frame(anchor);
        }
        if (time >= duration) {
            halt();
            anchor = duration;
            return new Frame(duration);
        }
        return new Frame(time);
    }
    private void halt() {
        if (playing && output != null) output.stop();
        playing = false;
    }
    public void pause() {
        anchor = sample().seconds();
        halt();
    }
    public void play() {
        if (playing) return;
        if (loop && (anchor < in || anchor >= out)) anchor = in;
        if (anchor >= duration) anchor = 0;
        if (output != null) output.start(anchor, speed);
        started = nanos.getAsLong();
        playing = true;
    }
    public void seek(double time) {
        if (!Double.isFinite(time)) throw new IllegalArgumentException("time");
        boolean resume = playing;
        halt();
        anchor = Math.clamp(time, 0, duration);
        if (resume && anchor < duration) play();
    }
    public void speed(double rate) {
        if (!(rate >= .25 && rate <= 2)) throw new IllegalArgumentException("rate");
        boolean resume = playing;
        pause();
        speed = rate;
        if (resume) play();
    }
    public void output(Output next) {
        boolean resume = playing;
        pause();
        if (output != null) output.close();
        output = next;
        if (resume) play();
    }
    public void close() {
        halt();
        if (output != null) output.close();
        output = null;
    }
}
