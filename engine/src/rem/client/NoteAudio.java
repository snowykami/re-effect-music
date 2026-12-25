package rem.client;

import java.nio.file.*;
import java.util.*;
import javax.sound.midi.*;
import com.google.gson.Gson;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundEvent;

/** 事件为 [秒, MIDI 键号（-1 为踏板）, 力度或控制值]。所有事件在客户端线程派发。 */
final class NoteAudio implements AudioSource {
    private final double[][] events;
    private final Synthesizer synth;
    private final MidiChannel channel;
    private final Map<Integer,SimpleSoundInstance> voices=new HashMap<>();
    private long started;
    private int cursor;
    private double anchor,rate;
    private boolean running;

    static double[][] read(Path folder) throws Exception {
        var rows=new Gson().fromJson(Files.readString(folder.resolve("performance.json")),double[][].class);
        double last=0;
        for(var row:rows) {
            if(row.length<3 || !Double.isFinite(row[0]+row[1]+row[2]) || row[0]<last ||
                row[1]<-1 || row[1]>127 || row[2]<0 || row[2]>127) throw new java.io.IOException("无效演奏事件");
            last=row[0];
        }
        return rows;
    }
    NoteAudio(Path folder,boolean midi) throws Exception { this(folder,midi,read(folder)); }
    NoteAudio(Path folder,boolean midi,double[][] events) throws Exception {
        this.events=events;
        if(midi) {
            synth=MidiSystem.getSynthesizer();
            synth.open();
            try {
                Path bank=folder.resolve("instrument.sf2");
                if(Files.isRegularFile(bank)) synth.loadAllInstruments(MidiSystem.getSoundbank(bank.toFile()));
                channel=synth.getChannels()[0];
                channel.programChange(0);
            } catch(Exception e) { synth.close(); throw e; }
        } else { synth=null; channel=null; }
    }
    private void sound(int pitch,int velocity) {
        if(channel!=null) {
            if(pitch==-1) channel.controlChange(64,velocity);
            else if(velocity==0) channel.noteOff(pitch);
            else channel.noteOn(pitch,velocity);
            return;
        }
        if(pitch<0) return;
        var manager=Minecraft.getInstance().getSoundManager();
        var old=voices.remove(pitch);
        if(old!=null) manager.stop(old);
        if(velocity==0) return;
        int base=pitch<48?36:pitch<72?60:84;
        float factor=(float)Math.clamp(Math.pow(2,(pitch-base)/12.),.5,2.);
        var event=SoundEvent.createVariableRangeEvent(Identifier.parse("rem_engine:pluck"+base));
        var sound=SimpleSoundInstance.forUI(event,factor,.72f*velocity/100);
        voices.put(pitch,sound);
        manager.play(sound);
    }
    public void start(double time,double speed) {
        int[] held=new int[128];
        int pedal=0;
        cursor=0;
        while(cursor<events.length && events[cursor][0]<time) {
            var e=events[cursor++];
            if(e[1]<0) pedal=(int)e[2];
            else held[(int)e[1]]=(int)e[2];
        }
        sound(-1,pedal);
        for(int i=0;i<held.length;i++) if(held[i]>0) sound(i,held[i]);
        anchor=time;
        rate=speed;
        started=System.nanoTime();
        running=true;
    }
    public double elapsed() {
        double dt=(System.nanoTime()-started)*1e-9;
        while(running && cursor<events.length && events[cursor][0]<=anchor+rate*dt) {
            var e=events[cursor++];
            sound((int)e[1],(int)e[2]);
        }
        return dt;
    }
    public void stop() {
        running=false;
        if(channel!=null) {
            channel.controlChange(64,0);
            channel.allSoundOff();
        }
        for(var sound:voices.values()) Minecraft.getInstance().getSoundManager().stop(sound);
        voices.clear();
    }
    public void close() { stop(); if(synth!=null) synth.close(); }
}
