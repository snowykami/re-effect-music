package rem.client;

import java.nio.file.*;
import javax.sound.sampled.*;
import java.io.*;
import org.lwjgl.stb.STBVorbis;
import org.lwjgl.stb.STBVorbisInfo;
import org.lwjgl.system.MemoryUtil;
import org.lwjgl.system.MemoryStack;

/** 本地预解码的 48 kHz 双声道 PCM。小块供给声卡，跳转时丢弃旧队列。 */
final class Pcm implements AudioSource {
    static final int HZ = 48000;
    private final SourceDataLine line;
    private byte[] pcm;
    private final byte[] block = new byte[4096];
    private final Thread pump;
    private long base, written;
    private double cursor, rate;
    private boolean active, closed;

    synchronized void replace(byte[] samples) {
        pcm=samples;
    }
    static byte[] decode(Path path) throws Exception {
        String name=path.getFileName().toString();
        if(name.endsWith(".pcm")) return Files.readAllBytes(path);
        try(AudioInputStream input=name.endsWith(".ogg")?vorbis(path):AudioSystem.getAudioInputStream(path.toFile());
            var converted=AudioSystem.getAudioInputStream(new AudioFormat(HZ,16,2,true,false),input)) {
            return converted.readAllBytes();
        }
    }
    private static AudioInputStream vorbis(Path path) throws IOException {
        var data=Files.readAllBytes(path);
        var src=MemoryUtil.memAlloc(data.length);
        try(var stack=MemoryStack.stackPush()) {
            var error=stack.mallocInt(1);
            long decoder=STBVorbis.stb_vorbis_open_memory(src.put(data).flip(),error,null);
            if(decoder==0) throw new IOException("OGG 解码失败 "+error.get(0));
            try {
                var info=STBVorbis.stb_vorbis_get_info(decoder,STBVorbisInfo.malloc(stack));
                int n=info.channels();
                if(n<1 || n>2) throw new IOException("仅支持单声道或双声道");
                // 解码器由 STB 关闭，采样缓冲由调用方持有，避免跨内存分配器释放。
                var block=stack.mallocShort(4096);
                var bytes=new byte[block.capacity()*2];
                var target=java.nio.ByteBuffer.wrap(bytes).order(java.nio.ByteOrder.LITTLE_ENDIAN).asShortBuffer();
                var output=new ByteArrayOutputStream();
                int frames;
                while((frames=STBVorbis.stb_vorbis_get_samples_short_interleaved(decoder,n,block))>0) {
                    target.clear().put(0,block,0,frames*n);
                    output.write(bytes,0,frames*n*2);
                }
                return new AudioInputStream(new ByteArrayInputStream(output.toByteArray()),
                    new AudioFormat(info.sample_rate(),16,n,true,false),output.size()/(2*n));
            } finally { STBVorbis.stb_vorbis_close(decoder); }
        } finally { MemoryUtil.memFree(src); }
    }
    Pcm(Path path) throws Exception {
        this(decode(path));
    }
    Pcm(byte[] samples) throws Exception {
        pcm = samples;
        if(pcm.length==0 || pcm.length%4!=0) throw new IOException("无效音频");
        AudioFormat format = new AudioFormat(HZ,16,2,true,false);
        line = AudioSystem.getSourceDataLine(format);
        line.open(format, 4096*4);
        pump = Thread.ofPlatform().daemon().name("REM PCM").start(this::feed);
    }
    private void feed() {
        try {
            while (true) {
                synchronized (this) {
                    if (closed) return;
                    if (active && line.available() >= block.length) {
                        for (int i=0; i<block.length; i+=4) {
                            int offset = (int)cursor*4;
                            if (offset+4 <= pcm.length) System.arraycopy(pcm,offset,block,i,4);
                            else java.util.Arrays.fill(block,i,i+4,(byte)0);
                            cursor += rate;
                        }
                        written += line.write(block,0,block.length)/4;
                    } else wait(3);
                }
            }
        } catch (InterruptedException done) {
            Thread.currentThread().interrupt();
        }
    }
    public synchronized void start(double seconds,double speed) {
        base = line.getLongFramePosition();
        written = 0;
        cursor = seconds*HZ;
        rate = speed;
        active = true;
        line.start();
        notifyAll();
    }
    public synchronized double elapsed() {
        return Math.clamp(line.getLongFramePosition()-base,0L,written)/(double)HZ;
    }
    public synchronized void stop() {
        active = false;
        line.stop();
        line.flush();
    }
    public synchronized void close() {
        closed = true;
        notifyAll();
        line.close();
    }
}
