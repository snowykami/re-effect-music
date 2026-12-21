import {useLayoutEffect, useRef, useState} from 'react'
import {AbsoluteFill, Audio, Composition, OffthreadVideo, Sequence, Series, Still, Img, getStaticFiles, registerRoot, staticFile, useCurrentFrame, useVideoConfig} from 'remotion'
import * as THREE from 'three'
import createWorld from '../../world'
import createStage from '../../stage'
import createMotion from '../../motion'
import bridgeCamera from '../../bridge-camera'
import flightKeys from '../../score'
import {frame, sampleCamera} from '../../camera-track'
import data from './scene.json'
import {createLyrics} from './lyrics'

const fps = 60
const duration = 242.798
const total = Math.ceil(duration * fps)
const keys = flightKeys(frame)
const slowKeys = bridgeCamera(keys, frame)
const plates = ['midnight-bsl.mp4','returning-bsl.mp4']
const lockedShots = [[15,35],[209.17,227.44]].map(([start,end],i)=>({
  file:plates[i],
  from:Math.round(start*fps), until:Math.round(end*fps),
}))

function plateMix(frame:number) {
  const shot = lockedShots.find(({from,until})=>frame>=from && frame<until)
  if (!shot || !getStaticFiles().some(f=>f.name===shot.file)) return 0
  const x = Math.min(1,(frame-shot.from)/45,(shot.until-frame)/45)
  return x*x*(3-2*x)
}
const sections = data.sections as [number,string][]

type Settings = {
  slowBridge?: boolean
  bridgePulse?: boolean
  bsl: boolean
  piano: boolean
  followVocals: boolean
  lead: boolean
  backing: boolean
  lyrics: boolean
  chinese: boolean
  subtitles: boolean
  volume: number
  cameraHeight: number
  fovOffset: number
  showShotName: boolean
}

type Stage = ReturnType<typeof createStage> & {lyrics:ReturnType<typeof createLyrics>}

// Series 内的帧号从零开始，曲线和音符都需要采样原曲绝对时间。
function Shot({stage, start, name, settings}: {
  stage: Stage | null
  start: number
  name: string
  settings: Settings
}) {
  const current = start + useCurrentFrame()
  const time = current / fps
  const plate = settings.bsl ? plateMix(current) : 0
  const {cameraHeight, fovOffset, showShotName, lyrics, subtitles, chinese} = settings
  const lead = !settings.piano || settings.lead
  const backing = !settings.piano || settings.backing
  useLayoutEffect(() => {
    const pose = sampleCamera(settings.slowBridge ? slowKeys : keys, time)
    pose[1] += cameraHeight
    pose[6] = Math.max(18, Math.min(105, pose[6] + fovOffset))
    stage?.lyrics.draw(time, lyrics, subtitles, pose[6], chinese)
    stage?.render(time, pose, lead, backing, plate)
  }, [stage, time, cameraHeight, fovOffset, lyrics, subtitles, chinese, lead, backing, plate, settings.slowBridge])
  return showShotName ? (
    <div style={{position:'absolute', bottom:48, left:64, font:'500 32px system-ui',color:'white',textShadow:'0 2px 6px #101524'}}>
      {name}
    </div>
  ) : null
}

// 全曲只挂载一次画布，避免在切换章节时重新初始化 WebGL。
function Midnight(props: Settings) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [stage, setStage] = useState<Stage | null>(null)
  const {width, height} = useVideoConfig()
  const notes = props.followVocals ? data.vocalNotes : data.notes
  const bsl = props.bsl && !props.cameraHeight && !props.fovOffset
  useLayoutEffect(() => {
    const renderer = new THREE.WebGLRenderer({canvas: canvas.current!, alpha:true, antialias: true, preserveDrawingBuffer: true})
    renderer.setSize(width, height, false)
    const instance = createStage(THREE, renderer, {...data, notes, bridgePulse:props.bridgePulse}, createMotion, createWorld)
    const lyrics = createLyrics(instance.scene, instance.camera, data.lyrics, notes, data.translations)
    setStage({...instance, lyrics})
    return () => {lyrics.dispose(); instance.dispose()}
  }, [width, height, notes, props.bridgePulse])

  const audio = !props.piano ? 'original' : props.lead && props.backing ? 'piano'
    : props.lead ? 'lead' : props.backing ? 'backing' : null
  const names = {original:'原唱', piano:'MIDI 钢琴', lead:'主旋律候选', backing:'伴奏'}
  const prefix = props.piano && props.followVocals ? 'vocal-' : ''
  return <AbsoluteFill style={{backgroundColor: '#0b1321'}}>
    {bsl && lockedShots.filter(shot=>getStaticFiles().some(f=>f.name===shot.file)).map(({from,until,file})=>
      <Sequence key={from} from={from} durationInFrames={until-from} name="MC · BSL 实拍" premountFor={fps}>
        <OffthreadVideo src={staticFile(file)} muted style={{width:'100%',height:'100%'}}/>
      </Sequence>)}
    <canvas ref={canvas} style={{position:'absolute', width: '100%', height: '100%'}}/>
    {audio && <Audio key={prefix+audio} src={staticFile(prefix+audio+'.mp3')}
      volume={Math.max(0, Math.min(1, props.volume))} name={names[audio]}/>}
    <Series>
      {sections.map(([seconds, name], i) => {
        const start = Math.round(seconds * fps)
        const end = sections[i+1] ? Math.round(sections[i+1][0] * fps) : total
        return <Series.Sequence key={name} name={name} durationInFrames={end-start}>
          <Shot stage={stage} name={name} start={start} settings={{...props,bsl}}/>
        </Series.Sequence>
      })}
    </Series>
  </AbsoluteFill>
}

function Reference({file}:{file:string}) {
  return <Img style={{width:'100%',height:'100%',objectFit:'contain'}} src={staticFile(file)}/>
}

function BridgeReview(props: {slowBridge:boolean, bridgePulse:boolean, followVocals:boolean}) {
  return <Sequence from={-41*fps}><Midnight {...props} piano lead backing lyrics chinese
    subtitles={false} bsl={false} volume={1} cameraHeight={0} fovOffset={0} showShotName={false}/></Sequence>
}

function PianoPreview(props:Settings) {
  return <Sequence from={-16*fps}><Midnight {...props}/></Sequence>
}

// Studio 需要内联默认值才能保存两个合成各自的试听设置。
function Root() {
  const files = getStaticFiles()
  return <><Composition id="EndlessDreams" component={Midnight}
    width={1920} height={1080} fps={fps} durationInFrames={total} defaultProps={{
      bsl: true,
      piano: true,
      followVocals: true,
      lead: true,
      backing: true,
      lyrics: true,
      chinese: true,
      subtitles: false,
      volume: 1,
      cameraHeight: 0,
      fovOffset: 0,
      showShotName: false,
    }}/>
    <Composition id="Bridge-Review" component={BridgeReview} width={1920} height={1080}
      durationInFrames={21*fps} fps={fps} defaultProps={{slowBridge:true, bridgePulse:true, followVocals:false}}/>
    {files.some(f=>f.name===plates[0]) && <Composition id="MC-BSL-Preview" component={PianoPreview}
      width={1920} height={1080} fps={fps} durationInFrames={18*fps} defaultProps={{
      bsl: true,
      piano: false,
      followVocals: true,
      lead: true,
      backing: true,
      lyrics: true,
      chinese: true,
      subtitles: false,
      volume: 1,
      cameraHeight: 0,
      fovOffset: 0,
      showShotName: false,
    }}/>}
    {['islands','river','piano'].map(view=>{
      const file = 'director-'+view+'.png'
      return files.some(f=>f.name===file) ? <Still key={view} id={'MC-Director-'+view}
        component={Reference} width={1920} height={1080} defaultProps={{file}}/> : null
    })}
    {['front','side','bridge','river','rain','islands','twins','returning'].map(view=>{
      const file = 'midnight-'+view+'.png'
      return files.some(f=>f.name===file) ? <Still key={view} id={'MC-BSL-'+view}
        component={Reference} width={2560} height={1440} defaultProps={{file}}/> : null
    })}
  </>
}
registerRoot(Root)
