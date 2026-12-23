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
shot(14.222,21.333,null,stand,ink);
shot(21.333,27.111,null,[112.04,3.52,-149.03,110.36,2.23,-148.74,40],
    [111.64,3.39,-148.79,110.30,2.24,-148.72,38]);
shot(27.111,28.444,null,[110.30,4.18,-149.11,110.39,2.58,-147.99,40],insert);
shot(28.444,31.111,null,insert,[110.5,3.93,-149.01,110.5,3.21,-148.49,37]);
// 从照片退到整圈椅子。奖杯四次旋律起音、日记连续翻页前分别切入。
const albumWide=[-109.7,20.4,-11.5,-110,10.66,-.58,43];
const albumRight=[-113.35,19.7,-10.4,-111.08,10.62,-.76,42];
shot(31.111,35.111,"PAGE",[-109.45,12.52,-1.14,-109.54,11.18,-.23,38],albumWide);
shot(35.111,36.889,null,albumWide,albumRight);
shot(36.889,39.111,null,[-111.46,13.36,.76,-113.36,11.89,3.31,38],
    [-112.58,13.02,1.03,-113.42,11.86,3.38,39]);
shot(39.111,41.333,null,[-111.7,17,-6.6,-110.6,11.1,1.32,44],
    [-108.8,17.6,-7.4,-109.5,11.1,.86,45]);
shot(41.333,42.667,null,[-105.79,13.65,-.65,-104.21,11.67,.09,38],
    [-105.52,13.42,-.12,-104.18,11.64,.1,38]);
shot(42.667,43.472,null,[-112.87,19.92,-10.68,-110.85,10.62,-.76,42],albumRight);
// 掠过麦尖，跟第一颗星压低视线，再拉起看麦浪。合蝶时锁定机位。
const skim=[-110,11.85,133,-110,17,165,59];
const approachStar=[-110.2,11.94,139,-110.7,16.7,166,58];
const touch=[-110.6,12.25,141,-112,13.2,166,56];
const wave=[-111,16.8,147,-110,15.8,172,59];
const lift=[-110,16.1,151,-108.5,17.6,177,58];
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
const quartet=[114.1,75.6,80.69,115.25,75.69,74,42];
const rhythm=[116.52,75.89,80.53,115.53,75.64,74,42];
shot(80,83.556,"FIREFLIES",[113.4,75.2,84.1,115.5,76.4,74,44],quartet);
shot(83.556,87.111,null,quartet,rhythm);
shot(87.111,90.667,null,rhythm,[117.18,75.08,83.4,115.5,76.25,74,44]);
shot(90.667,95.333,"STAFF",gate,rail);
shot(95.333,98.889,null,rail,seed);
shot(98.889,102.667,null,seed,blossom);
shot(102.667,111.111,null,blossom,[115.5,5.9,94.5,115.5,7.1,104,56]);
// 金粉在秋千右后方聚成竖琴。沿弦架缓移，随散页起风退回书前。
const harpLeft=[114.68,5.46,264.25,115.23,4.78,269.2,50];
const harpRight=[115.68,5.14,264.68,115.24,4.78,269.2,50];
shot(111.111,115.111,"PETALS",[112,6.4,257.5,112.6,5.42,268,52],harpLeft);
shot(115.111,118.222,null,harpLeft,harpRight);
// 接回原镜头的垂直速度，保持 125.333 秒之后的插值。
const pages=[111.3,5.35+.65*1.777/14.222,261.8,111.36,4.54,267.12,54];
shot(118.222,123.556,null,harpRight,pages);
shot(123.556,125.333,null,pages,swing);
shot(125.333,130.667,null,swing,[110.5,4.6,261,111.15,5.18,267,65]);
// 星河到星图在同一条轨迹上。为琴键及星图之间的竖向留白，提前向后让出景深。
const skyline=[118,102,237,110,98,255,61];
const flight=[110,108,243,110,104,264,65];
const reveal=[110,112,246,110,109,272,62];
const finale=[110,113,244,110,109.3,272,59];
const front=[110,104.5,238.6,110,101,259,65];
shot(130.667,138,"PAGE",skyline,front);
shot(138,142.222,null,front,flight);
shot(142.222,153.778,null,flight,reveal);
shot(153.778,172,null,reveal,finale);
// 收窄琴台取景，花沿留在下框外。随最后一只蝶退回开场的水面。
const garden=[112.35,4.36,-154.35,110.5,2.02,-150.1,44];
shot(172,176,"RIPPLE",[112.96,3.27,-147.74,110.5,2.54,-149.21,45],garden);
shot(176,179.556,null,garden,surface);
shot(179.556,182.33,null,surface,pool);
shot(182.33,score.duration,null,pool,pool);
score.keys=keys;
const wings=require("./stars.json");
const portrait=require("../assets/cyrene-portrait/points/morph.json").frames[0].points;
if(wings.parents.length!==portrait.length) throw Error("请重新匹配昔涟星图点集");
// 每个翼点选一个延续到画像的主粒子，其余子粒子错峰淡入。只重排演出副本。
const ids=new Array(wings.points.length);
wings.parents.forEach((parent,id)=>{
  if(ids[parent]===undefined) ids[parent]=id;
  else ids.push(id);
});
if(ids.length!==portrait.length) throw Error("星翼缺少对应的画像粒子");
if(wings.strokes?.length!==portrait.length) throw Error("请重新生成画像笔画顺序");
score.strokes=ids.map(i=>wings.strokes[i]);
score.stars=[
  {time:155.555575,points:wings.points},
  {time:156.222242,points:ids.map(i=>wings.points[wings.parents[i]])},
  {time:161.777798,points:ids.map(i=>[.5+(portrait[i][0]-.5)*.435,.5+(portrait[i][1]-.5)*.435])}
];
// 同一局部的笔画收成一只蝶，保留演出中的粒子编号与闪烁相位。
const flock=Array.from({length:32},()=>[]);
ids.forEach((id,i)=>flock[wings.flock[id]].push(i));
score.flock=flock.map((members,i)=>{
  const center=axis=>members.reduce((sum,id)=>sum+score.stars[2].points[id][axis],0)/members.length;
  return {members,x:center(0),y:center(1)};
});
score.sections = require("./project.json").sections;
process.stdout.write(JSON.stringify(score));
