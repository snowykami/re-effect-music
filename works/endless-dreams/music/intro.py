"""对照导演音轨，生成前奏试谱与试听。保留项目使用的 MIDI 和 PCM。"""
from pathlib import Path
import subprocess
import tempfile
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"engine"))
from workspace import music_file, resource
import numpy as np
from scipy.signal import resample_poly
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

here = Path(__file__).resolve().parent
out = here.parents[2]/'engine/out'
audio = out/'rem/endless-dreams'
dest = out/'intro'
dest.mkdir(exist_ok=True)
from alignment import align
align(here/'local/midnight-rough.mid',dest/'intro-draft.mid')
def pcm(name):
    return np.fromfile(audio/(name+'.pcm'),'<i2',count=48000*2*20).reshape(-1,2)/32768
original, piano = pcm('original'), pcm('piano')
with tempfile.TemporaryDirectory() as tmp:
    wav = Path(tmp)/'draft.wav'
    subprocess.run(['fluidsynth','-ni','-F',wav,music_file('REM_SOUNDFONT'),dest/'intro-draft.mid'],check=True)
    data = subprocess.check_output(['ffmpeg','-v','error','-i',wav,'-t','20','-af',
        'volume=25dB,alimiter=limit=0.88:level=false:latency=true','-ar','48000','-ac','2','-f','s16le','-'])
draft = np.frombuffer(data,'<i2').reshape(-1,2)/32768
for title,x in [('before',piano),('after',draft),('draft',draft)]:
    mix = .85*x if title=='draft' else .5*original+.48*x
    subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar','48000','-ac','2','-i','-',
        '-af','afade=t=out:st=19.7:d=0.3','-b:a','256k',dest/(title+'.mp3')],input=mix.astype('<f4').tobytes(),check=True)

font = FontProperties(fname=resource('REM_FONT_ZH',[Path('/System/Library/Fonts/Hiragino Sans GB.ttc'),Path('C:/Windows/Fonts/msyh.ttc'),Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')]))
plt.rcParams.update({'text.color':'#e6f2ff','xtick.color':'#bcd0e0','ytick.color':'#bcd0e0','axes.edgecolor':'#40546f','font.size':11})
fig,axs = plt.subplots(3,1,figsize=(14,8),facecolor='#0c1626')
fig.subplots_adjust(left=.065,right=.965,top=.81,bottom=.12,hspace=.52)
fig.text(.064,.94,'Endless Dreams    /    前奏频谱与和弦落点',fontproperties=font,fontsize=22)
fig.text(.065,.895,'同一时间轴 · 纵轴为频率 Hz · 亮色代表更强的频率分量 · 虚线标出四组参考落点',fontproperties=font,color='#adc6dd')
for ax,x,label,times in zip(axs,[original,piano,draft],['原唱混音   /   频谱估计','当前钢琴   /   MIDI 起音','试听稿   /   调整后的 MIDI 起音'],[[9.79,12.26,14.71,17.12],[6.34,10.26,13.2,17.12],[9.79,12.26,14.71,17.12]]):
    # 200 ms Hann 窗，10 ms 步长。频率截到 1200 Hz，保留低频背景。
    y = np.pad(resample_poly(x.mean(1),1,8),600)
    win = np.hanning(1200)
    frames = np.lib.stride_tricks.sliding_window_view(y,1200)[::60]
    db = 20*np.log10(np.abs(np.fft.rfft(frames*win))[:,:241]*2/win.sum()+1e-8)
    im=ax.imshow(db.T,extent=(-.005,20.005,-2.5,1202.5),origin='lower',aspect='auto',cmap='magma',vmin=-70,vmax=-20)
    ax.set(xticks=range(21),yticks=[0,233,554,831,1109],ylim=(0,1200),xlim=(0,20))
    ax.set_title(label,loc='left',fontproperties=font,fontsize=14,color='#e6f2ff',pad=9)
    for t in times:
        ax.axvline(t,ls='--',lw=1,color='#6bffeb')
        ax.text(t+.07,1.055,f'{t:.2f} s',transform=ax.get_xaxis_transform(),color='#6bffeb')
bar=fig.colorbar(im,cax=fig.add_axes([.69,.04,.27,.013]),orientation='horizontal')
fig.text(.633,.04,'dBFS')
fig.text(.065,.035,'时间（秒）    |    200 ms Hann 窗，10 ms 步长。原唱含环境声与泛音，标注为近似值。',fontproperties=font,fontsize=10)
fig.savefig(dest/'spectrum.png',dpi=150)
