const path = require("node:path");
const score = require(path.join(__dirname, "../../../engine/out/assets", path.basename(path.dirname(__dirname)), "score.json"));
// 谱面坐标与贴图由同一次排版生成，改谱后拒绝沿用过期的游标。
score.harpPins=require("./harp-pins.json");
if(score.harpPins.length!==15 || score.harpPins.some(([x,base,top],i,p)=>top-base<.20 || (i && x-p[i-1][0]<.075)))
  throw Error("竖琴弦长或间距不足，请检查 scene/ensemble.py");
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
const ink=[111.28,4.18,-149.13,110.39,2.52,-147.94,38];
const insert=[110.25,4.11,-149.14,110.22,2.99,-147.92,41];
// 从琴侧看到眼睛和花饰，再绕至肩上；拉高后才越过发顶。
const profile=[112.97,3.13,-148.15,110.5,2.55,-149.01,41];
shot(7.111,10.667,null,book,profile);
shot(10.667,14.222,null,[113.33,3.89,-149.67,110.5,2.45,-148.61,45],stand);
// 谱页上的光点移向右手，在乐句间短暂切回演奏者。
shot(14.222,18.667,null,stand,ink);
shot(18.667,21.333,null,[112.95,3.18,-148.36,110.5,2.56,-149.18,40],
    [112.95,3.24,-148.87,110.5,2.54,-149.18,41]);
shot(21.333,27.111,null,[112.66,3.94,-149.35,110.36,2.29,-148.40,44],
    [111.74,4.19,-149.64,110.30,2.34,-148.22,42]);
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
// 从日记沿椅圈内缘起升，下一段直接接蝶群，不回切重复的全景。
const diary=[-106.04,14.04,-.92,-104.29,11.66,.08,41];
const departure=[-111.46,17.62,-7.62,-110.46,10.94,-.31,47];
shot(41.333,42.05,null,[-105.71,13.60,-.36,-104.16,11.65,.09,40],diary);
shot(42.05,43.472,null,diary,departure);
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
    [43.472,departure],
    [44.889,[-114.6,15.8,-4.1,-115.8,13.9,5.6,56]],
    [45.778,[-117,15.6,10,-116.6,17.1,20,63]],
    [46.667,[-113.75,20.45,30,-110.95,23.5,41,66]],
    [47.333,[-111.2,23.6,49,-110,24.1,61,68]],
    [48.222,[-108.5,22.8,77,-108,19.6,90,67]],
    [49.222,[-108.9,17.7,105,-109.7,15.7,121,64]],
    [50.000,[-109.85,13.6,124,-110,13.5,142,61]],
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
// 最后一小节：穿过观察窗，切到拨动时盘的手。
const desk=[43.94,11.91,-48.85,44.18,11.10,-52.4,62];
// 路过窗台时先抬高机位，视线仍落在乐手身上，退到 Luna 身后才俯视时盘。
const windowSeat=[44.56,11.54,-52.03,44.39,10.92,-60.5,49];
shot(86.444,87.25,null,rhythm,windowSeat);
shot(87.25,88.38,null,windowSeat,desk);
shot(88.38,89.111,null,desk,[43.61,11.84,-48.71,44.04,11.06,-52.4,59]);
shot(89.111,90.667,null,[42.76,11.66,-50.94,44.91,10.46,-51.08,50],
    [43.64,11.57,-51.55,44.63,10.21,-51.45,39]);
shot(90.667,95.333,"DAWN",gate,rail);
shot(95.333,98.889,null,rail,seed);
shot(98.889,102.667,null,seed,blossom);
shot(102.667,111.111,null,blossom,[115.5,5.9,94.5,115.5,7.1,104,56]);
// 秋千右后方的竖琴沿弦钉亮起。沿弦架缓移，随散页起风退回书前。
const harpLeft=[114.53,5.56,264.16,115.46,5.26,269.2,49];
const harpRight=[115.55,5.43,264.19,115.47,5.29,269.2,49];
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
shot(172,176.55,"RIPPLE",[113.88,3.43,-148.46,110.5,2.42,-149.12,46],garden);
shot(176.55,179.556,null,garden,surface);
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
// 分镜只决定形式和锚点。英日版共用英文演唱轴，字宽交给字体排版计算。
delete score.translations;
function direction(ms, chinese) {
  if(ms<28000 && chinese) return {style:"INK",layout:Array.from({length:11},(_,i)=>
    i<5?[223,180+82*i,66]:[127,333+79*(i-5),64])};
  if(ms>=50000 && ms<70000) {
    // 固定在麦浪上方，连唱时保持同一片天空。
    const plane=ms<55700 ? [-111,22,174,17] :
      ms<64000 ? [-110,18.65,171,chinese?14:21] : [-110,32.2,187,17];
    return {style:"WORLD",plane};
  }
  if(ms>=171000) return {style:"WATER",y:880};
  const top=ms>=110000 && ms<139000;
  return {style:"VERSE",y:top?176:ms>=139000?901:852};
}
function directions(lines,chinese) {
  return Object.fromEntries(lines.map(([{start}])=>[start,direction(start,chinese)]));
}
score.lyricArt=directions(score.lyrics,true);
score.secondaryArt=directions(score.secondaryLyrics,false);
score.sections = require("./project.json").sections;
process.stdout.write(JSON.stringify(score));
