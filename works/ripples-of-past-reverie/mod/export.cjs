const path = require("node:path");
const score = require(path.join(__dirname, "../../../engine/out/assets", path.basename(path.dirname(__dirname)), "score.json"));
// 谱面坐标与贴图由同一次排版生成，改谱后拒绝沿用过期的游标。
score.notation=require("./notation.json");
const played=score.notes.filter(n=>n[0]<31.111 || n[0]>=172);
if(played.length!==score.notation.length || score.notation.some((m,i)=>{
  const n=played[i];
  return n!==score.notes[m.index] || m.time!==n[0] || m.pitch!==n[1] || m.hand!==n[3];
})) throw Error("请运行作品 scene/score.py 更新琴谱与游标");
// 同一时刻的两个端点分别属于出镜和入镜，保持两侧机位独立。
const keys = [];
function shot(start,end,wipe,from,to) {
  keys.push({t:start,p:from,wipe},{t:end,p:to});
}
// 先锁定落水点，再将视线移至琴键。落点尚在画框内时保持低机位。
const pool=[110.5,2.35,-159,110.5,.06,-154,42];
const surface=[110.5,2.6,-158.2,110.5,.35,-153.5,44];
const approach=[112.36,3.38,-153.95,110.5,1.83,-149.6,48];
const book=[113.52,3.30,-149.34,110.5,2.44,-149,46];
const gate=[115.5,9.4,77,115.5,9.1,103,57];
const rail=[115.5,4.6,85,115.5,4.1,105,62];
const seed=[115.9,3.7,88,116.4,4.45,101,60];
const blossom=[116.4,5,90,116.8,7.35,101,60];
const swing=[111.3,5.35,261.8,111.36,4.39,267,53];
shot(0,2.4,null,pool,surface);
shot(2.4,4.444,null,surface,approach);
shot(4.444,7.111,null,approach,book);
// 第二次翻页跟进谱面，第三次翻页时切到琴键侧面。
const stand=[111.66,4.42,-149.74,110.5,2.53,-147.92,42];
const ink=[110.42,4.02,-149.23,110.5,2.55,-147.86,37];
const insert=[110.25,4.11,-149.14,110.22,2.99,-147.92,41];
// 从琴侧看到眼睛和花饰，再绕至肩上；拉高后才越过发顶。
const profile=[112.55,2.98,-147.44,110.5,2.60,-149.25,38];
shot(7.111,10.667,null,book,profile);
shot(10.667,14.222,null,[112.82,4.01,-150.33,110.5,2.44,-148.75,47],stand);
// 谱页上的光点移向右手，在乐句间短暂切回演奏者。
shot(14.222,18.667,null,stand,ink);
shot(18.667,21.333,null,[112.32,2.94,-147.84,110.5,2.62,-149.34,37],
    [112.56,2.85,-148.55,110.5,2.56,-149.24,39]);
shot(21.333,27.111,null,[112.23,3.65,-149.57,110.36,2.18,-148.23,44],
    [111.91,3.56,-149.46,110.30,2.18,-148.32,42]);
shot(27.111,28.444,null,[110.30,4.18,-149.11,110.39,2.58,-147.99,40],insert);
shot(28.444,31.111,null,insert,[110.5,3.93,-149.01,110.5,3.21,-148.49,37]);
// 从照片退到整圈椅子。奖杯四次旋律起音、日记连续翻页前分别切入。
const albumWide=[-109.7,20.4,-11.5,-110,10.66,-.58,43];
const albumRight=[-113.35,19.7,-10.4,-111.08,10.62,-.76,42];
shot(31.111,35.111,"PAGE",[-109.45,12.52,-1.14,-109.54,11.18,-.23,38],albumWide);
shot(35.111,36.889,null,albumWide,albumRight);
// 从奖杯向望远镜跟摇，经过相册上方的音符弧线，不再切回全景。
const trophy=[-112.12,13.32,.29,-113.39,11.89,3.27,41];
const arc=[-112.28,13.92,-.94,-111.44,11.72,2.48,48];
shot(36.889,38.667,null,[-111.46,13.36,.76,-113.36,11.89,3.31,38],trophy);
shot(38.667,40,null,trophy,arc);
shot(40,41.333,null,arc,[-110.96,13.58,-.12,-110.02,11.77,3.69,41]);
shot(41.333,42.667,null,[-105.79,13.65,-.65,-104.21,11.67,.09,38],
    [-105.52,13.42,-.12,-104.18,11.64,.1,38]);
shot(42.667,43.472,null,[-112.87,19.92,-10.68,-110.85,10.62,-.76,42],albumRight);
// 掠过麦尖，跟第一颗星压低视线，再拉起看麦浪。合蝶时锁定机位。
const skim=[-110,11.85,133,-110,17,165,59];
const approachStar=[-107.45,11.68,141,-110.7,15.4,166,62];
const touch=[-108.35,11.39,146,-111.6,11.5,164,61];
const wave=[-113.65,15.85,149,-110,15.8,172,59];
const lift=[-111.3,16.1,151,-108.5,17.6,177,58];
const flockRise=[-109.2,15.3,156,-110,19,184,58];
const wingsHeld=[-109,15.3,159,-110.5,24.6,188.5,50];
const thread=[-109,15.2,160,-117,17.7,194,55];
const tail=[-109,15.6,161,-107,39,202,56];
// 从书脊抬头，绕过老树西侧，穿过林窗后沿灌渠俯冲，接回原来的低空机位。
const crossing=[
    [43.472,albumRight],
    [44.889,[-114.6,15.8,-6.7,-115.8,13.9,3,56]],
    [45.778,[-117,15.6,7,-117,16.9,17,63]],
    [46.667,[-115,19,25,-112,22.5,36,66]],
    [47.333,[-111.2,24.6,42,-110,25.1,54,68]],
    [48.222,[-108.5,24,71,-108,20.8,84,67]],
    [49.222,[-108.9,17.7,107,-109.7,15.7,121,64]],
    [50.000,[-109.85,13.6,126,-110,13.5,142,61]],
    [50.667,[-110,12.14,132,-110,13.9,152,59]],
    [51.222,skim]
];
for(let i=1;i<crossing.length;i++)
    shot(crossing[i-1][0],crossing[i][0],null,crossing[i-1][1],crossing[i][1]);
shot(51.222,53.778,null,skim,approachStar);
shot(53.778,55.111,null,approachStar,touch);
shot(55.111,58.889,null,touch,wave);
shot(58.889,62.222,null,wave,lift);
shot(62.222,65.778,null,lift,flockRise);
shot(65.778,67.111,null,flockRise,wingsHeld);
shot(67.111,71.111,null,wingsHeld,wingsHeld);
shot(71.111,72.889,null,wingsHeld,thread);
shot(72.889,75.556,null,thread,tail);
shot(75.556,76,null,tail,[-109,15.7,161.1,-106,41,203,56]);
shot(76,80,"STAFF",[115.5,9,52,115.5,10,80,60],[115.5,9.4,64,115.5,11,90,59]);
const quartet=[43.1,10.6,-55.31,44.25,10.69,-62,42];
const rhythm=[45.52,10.89,-55.47,44.53,10.64,-62,42];
shot(80,83.556,"FIREFLIES",[42.4,10.2,-51.9,44.5,11.4,-62,44],quartet);
shot(83.556,86.444,null,quartet,rhythm);
// 最后一小节：穿过观察窗，切到推亮晨曦的手。
const desk=[43.94,11.91,-48.85,44.18,11.10,-52.4,67];
// 路过窗台时先抬高机位，视线仍落在乐手身上，退到 Luna 身后才俯视推杆。
const windowSeat=[44.56,11.54,-52.03,44.39,10.92,-60.5,49];
shot(86.444,86.98,null,rhythm,windowSeat);
shot(86.98,88.03,null,windowSeat,desk);
shot(88.03,89.111,null,desk,[43.61,11.84,-48.71,44.04,11.06,-52.4,65]);
shot(89.111,90.667,null,[42.94,11.2,-51.78,45,10.42,-50.78,46],
    [43.24,11.14,-51.81,45.1,10.38,-50.81,47]);
shot(90.667,95.333,"DAWN",gate,rail);
shot(95.333,98.889,null,rail,seed);
shot(98.889,102.667,null,seed,blossom);
shot(102.667,111.111,null,blossom,[115.5,5.9,94.5,115.5,7.1,104,56]);
// 秋千右后方的竖琴沿弦钉亮起。沿弦架缓移，随散页起风退回书前。
const harpLeft=[114.68,5.37,264.68,115.26,4.68,269.2,49];
const harpRight=[115.68,5.14,264.85,115.27,4.68,269.2,49];
shot(111.111,115.111,"PETALS",[112,6.4,257.5,112.6,5.42,268,52],harpLeft);
shot(115.111,117.65,null,harpLeft,harpRight);
// 接回原镜头的垂直速度，保持 125.333 秒之后的插值。
const pages=[111.3,5.35+.65*1.777/14.222,261.8,111.36,4.54,267.12,54];
shot(117.65,123.556,null,harpRight,pages);
shot(123.556,125.333,null,pages,swing);
shot(125.333,130.667,null,swing,[110.5,4.6,261,111.15,5.18,267,65]);
// 星河到星图在同一条轨迹上。为琴键及星图之间的竖向留白，提前向后让出景深。
const skyline=[118,102,237,110,98,255,61];
const flight=[108.5,108,243,110,104,264,65];
const reveal=[110,112,245,110,109,272,62];
const finale=[110,113,244,110,109.3,272,59];
const front=[110,104.5,239.2,110,101,259,63];
shot(130.667,138,"PAGE",skyline,front);
shot(138,142.222,null,front,flight);
shot(142.222,153.778,null,flight,reveal);
// 七枚徽记收束后缓推，化蝶前松开构图，留出金蝶回旋的空间。
const portraitView=[111.35,112.6,247.1,110,109.6,272,58];
shot(153.778,163.111,null,reveal,portraitView);
shot(163.111,172,null,portraitView,finale);
// 收窄琴台取景，花沿留在下框外。随最后一只蝶退回开场的水面。
const garden=[112.35,4.36,-154.35,110.5,2.02,-150.1,44];
shot(172,176,"RIPPLE",[112.96,3.27,-147.74,110.5,2.54,-149.21,45],garden);
shot(176,179.556,null,garden,surface);
// 提前压低视线，让最后一圈水纹独占画面。
const water=[110.5,2.6,-158.7,110.5,-.48,-154,42];
shot(179.556,181.6,null,surface,water);
shot(181.6,score.duration,null,water,water);
score.keys=keys;
const art=require("./stars.json");
const portrait=require("../assets/cyrene-portrait/points/morph.json").frames[0].points;
if(art.symbols?.length!==7*210 || art.strokes?.length!==portrait.length || art.flock?.length!==portrait.length)
  throw Error("请运行 scene/star_art.py 更新属性图案和画像笔画");
score.strokes=art.strokes;
score.stars=[
  {time:155.11113,points:art.symbols},
  {time:161.777798,points:portrait.map(([x,y])=>[.5+(x-.5)*.435,.5+(y-.5)*.435])}
];
// 保持原始画像编号，化蝶时各组直接使用同一帧的终点。
const flock=Array.from({length:32},()=>[]);
art.flock.forEach((group,i)=>flock[group].push(i));
score.flock=flock.map((members,i)=>{
  const center=axis=>members.reduce((sum,id)=>sum+score.stars[1].points[id][axis],0)/members.length;
  return {members,x:center(0),y:center(1)};
});
// 开场的空拍只放署名，在第一句歌词淡入前退场。
score.titleCards = {
  piano: ["昔涟", "作曲 / 编曲", "崔瀚普 TSAR", "版本", "钢琴版", "原曲出品", "HOYO-MiX", "视觉制作", "Snowykami"],
  zh_piano: ["昔涟", "作曲 / 编曲", "崔瀚普 TSAR", "演唱", "张韶涵", "原曲出品", "HOYO-MiX", "视觉制作", "Snowykami"],
  ja_piano: ["昔漣", "作曲・編曲", "TSAR", "歌唱", "Cassie Wei (Mili)", "音楽制作", "HOYO-MiX", "映像制作", "Snowykami"],
  en_piano: ["Ripples of Past Reverie", "Music & arrangement", "TSAR", "Vocals", "Cassie Wei (Mili)", "Original release by", "HOYO-MiX", "Visuals by", "Snowykami"]
};
// 按原唱的首字毫秒绑定分镜。位置以 1920×1080 画幅为准，字号独立于粒子运动。
const lyric=(style,layout)=>({track:"zh_piano",style,layout});
function page(count,split,x=302) {
  return lyric("INK",Array.from({length:count},(_,i)=>i<split
    ? [x,180+82*i,i===split-1?84:66]
    : [x-111,333+79*(i-split),i===count-1?82:64]));
}
function verse(count,step=68,y=866) {
  return lyric("VERSE",Array.from({length:count},(_,i)=>
    [960+(i-(count-1)/2)*step,y,(i===count-1?1:.82)*step]));
}
// 世界字格依次为 X、Y、Z 和字高，摄像机朝向 +Z，画面向右为 -X。
function field(count,x,y,z,size,rise) {
  return lyric("WORLD",Array.from({length:count},(_,i)=>{
    const u=i-(count-1)/2;
    return [x-u*size*1.27,y+rise*u,z+.035*u*u,size];
  }));
}
score.lyricArt = {
  7149:page(11,5),14111:page(11,5),21307:page(11,5),
  28329:verse(13,65),37326:verse(11,70),
  50589:field(9,-122,22.35,174,1.99,.24),
  55985:field(6,-107,12.6,163,.94,.05),
  58415:field(5,-116,12.85,165,1.05,.08),
  64789:field(9,-102,18,181,1.28,.12),
  70115:verse(7,79,824),75910:verse(5),77714:verse(7),
  111031:lyric("WIND",[[1020,216,55],[1090,212,55],[1160,206,59],
    [1140,331,84],[1230,320,84],[1338,302,68],[1420,288,68],[1522,275,88],[1618,269,88]]),
  116353:page(6,3,1630),118789:page(5,2,1630),125331:page(9,3),
  // 起唱早于翻页切景 100 ms，跨景保持同一条弧线，给琴键浇筑留出下半幅。
  130567:lyric("VERSE",Array.from({length:7},(_,i)=>
    [960+(i-3)*94,230+4*(i-3)**2,i===3?82:68])),
  139603:verse(9,58,877),144799:verse(5,58,877),147022:verse(6,58,877),
  153707:verse(9,58,877),159050:page(7,5),164846:page(10,5,1630),
  171884:lyric("WATER",Array.from({length:12},(_,i)=>
    [451+86*i+(i>=5?42:0),864+12*Math.cos(i*.56),i>=10?84:66]))
};
score.sections = require("./project.json").sections;
process.stdout.write(JSON.stringify(score));
