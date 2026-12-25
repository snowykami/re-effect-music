package rem.client;

import java.io.*;
import java.util.concurrent.*;

/** FFmpeg 管道只由写线程持有。池满时等待，绝不跳帧。 */
final class Encoder {
    private final Process process;
    private final BlockingQueue<byte[]> free, pending;
    private final CompletableFuture<Void> finished=new CompletableFuture<>();
    private static final byte[] END=new byte[0];

    Encoder(int width,int height,int fps,String codec) throws IOException {
        boolean hdr=Boolean.getBoolean("rem.hdr");
        int pixelBytes=hdr?8:4;
        int bytes=Math.multiplyExact(width*height,pixelBytes);
        int count=Math.clamp(Runtime.getRuntime().maxMemory()/8/bytes,3,12);
        free=new ArrayBlockingQueue<>(count);
        pending=new ArrayBlockingQueue<>(count+1);
        for(int i=0;i<count;i++) free.add(new byte[bytes]);
        System.out.println("REM encoder "+codec+" buffers="+count+" hdr="+hdr);
        var args=new java.util.ArrayList<>(java.util.List.of(System.getProperty("rem.ffmpeg"),"-n","-f","rawvideo",
            "-pix_fmt",hdr?"rgba64le":"rgba","-s",width+"x"+height,"-r",""+fps,"-i","-","-an",
            "-c:v"));
        args.addAll(java.util.List.of(codec.split(" ")));
        args.add(Export.stills==null?"picture.mp4":"shot-%03d.png");
        process=new ProcessBuilder(args)
            .redirectErrorStream(true).redirectOutput(new File("export.log")).start();
        Thread.ofPlatform().daemon().name("REM FFmpeg").start(this::write);
    }

    private void write() {
        try {
            try(var stream=process.getOutputStream()) {
                while(true) {
                    byte[] pixels=pending.take();
                    if(pixels==END) break;
                    stream.write(pixels);
                    free.add(pixels);
                }
            }
            if(process.waitFor()!=0) throw new IOException("编码失败，请检查 export.log");
            finished.complete(null);
        } catch(Throwable error) {
            process.destroyForcibly();
            finished.completeExceptionally(error);
        }
    }

    byte[] acquire() throws InterruptedException {
        while(true) {
            if(finished.isCompletedExceptionally()) finished.join();
            byte[] frame=free.poll(200,TimeUnit.MILLISECONDS);
            if(frame!=null) return frame;
        }
    }

    void submit(byte[] frame) { pending.add(frame); }
    void finish() {
        pending.add(END);
        finished.orTimeout(120,TimeUnit.SECONDS).join();
    }
    void abort() { process.destroyForcibly(); }
}
