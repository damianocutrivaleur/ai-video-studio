"""Generate a self-contained review folder from per-take CFR MP4s. All processing is local."""
from pathlib import Path
import argparse,base64,hashlib,io,json,math,re,shutil,subprocess as sp
from fractions import Fraction
from PIL import Image
from caption_tracks import load

HERE=Path(__file__).resolve().parent

def probe(path,mask=False):
    stream=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',str(path)]))['streams'][0]
    rate=Fraction(stream['avg_frame_rate'])
    if not mask and stream['codec_name']!='h264':raise ValueError('Use H.264 MP4 review proxies')
    if rate!=Fraction(stream['r_frame_rate']) or not 0<rate<=240:
        raise ValueError(f'Use constant frame rate: {path.name}')
    if any(x.get('rotation',0) for x in stream.get('side_data_list',[])):
        raise ValueError('Bake rotation into pixels first')
    return int(stream['nb_frames']),float(rate),stream['width'],stream['height']

def read(path,default):
    return json.loads(path.read_text('utf-8-sig')) if path.exists() else default

def jpeg(im):
    buf=io.BytesIO()
    im.save(buf,'JPEG',quality=89)
    return base64.b64encode(buf.getvalue()).decode()

def stamp(ms):
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'

def captions(folder,duration):
    tracks=read(folder/'karaoke.json',{})
    for f in folder.glob('*.srt'):
        if f.stem not in tracks:
            tracks[f.stem]=load(f,read(f.with_suffix('.words.json'),{}))
    for lang,cues in tracks.items():
        if not re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_-]{0,30}',lang) or lang in ('constructor','prototype'):raise ValueError('Check language key')
        last=0
        for i,c in enumerate(cues):
            a,b=c['a'],c['b']
            if not (type(a)==type(b)==int and last<=a<b<=1000*duration+110):raise ValueError(f'Check {folder.name} {lang} cue {i+1}')
            last=b
            words=c['text'].split()
            if not words:raise ValueError('Empty subtitle')
            if not c.get('starts'):
                c.update(estimated=True,starts=[int(a+(b-a)*j/len(words)) for j in range(len(words))])
            marks=c['starts']
            if len(marks)!=len(words) or sorted(marks)!=marks or not a<=marks[0]<=marks[-1]<b:raise ValueError(f'Check word times in {folder.name} {lang} cue {i+1}')
            c.update(n=i+1,t=stamp(a)+' --> '+stamp(b))
    return tracks

def board(path,cuts,fps,dest):
    im=Image.new('RGB',(6*224,126*math.ceil(len(cuts)/6)))
    for j,c in enumerate(cuts):
        raw=sp.check_output(['ffmpeg','-nostdin','-v','error','-threads','2','-ss',str((c['at']+min(c['f']//2,round(fps*.5)))/fps),'-i',str(path),'-frames:v','1','-vf','scale=224:126:force_original_aspect_ratio=decrease,pad=224:126:(ow-iw)/2:(oh-ih)/2','-pix_fmt','rgb24','-f','rawvideo','-'])
        im.paste(Image.frombytes('RGB',(224,126),raw),(j%6*224,j//6*126))
    im.save(dest,quality=92)
    return jpeg(im)

def sheets(video,net,flat=False):
    mask=video.with_name('mask.mp4')
    if (flat or not mask.exists()) and net is None:return []
    infer=flat or not mask.exists()
    if not infer and probe(mask,True)[:2]!=probe(video)[:2]:raise ValueError('Mask duration or frame rate mismatch')
    cmd=['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(video if infer else mask),'-an','-vf',r'select=not(mod(n\,2)),scale=256:144','-fps_mode','passthrough','-pix_fmt','rgb24' if infer else 'gray','-f','rawvideo','-']
    pages=[];count=0;prev=None
    with sp.Popen(cmd,stdout=sp.PIPE) as p:
        while block:=p.stdout.read(256*144*(3 if infer else 1)):
            if infer:
                import numpy as np
                from PIL import ImageFilter
                x=np.frombuffer(block,dtype='uint8').reshape(144,256,3).transpose(2,0,1).astype('f')[None]/255
                m=net.run(None,{'pixel_values':x})[0][0,0]
                if m.shape!=(144,256) or not np.isfinite(m).all():raise ValueError('Invalid foreground model output')
                prev=m if prev is None else .75*m+.25*prev
                tile=Image.fromarray((255*np.clip(prev,0,1)).astype('uint8')).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1))
            else:tile=Image.frombytes('L',(256,144),block)
            if count%30==0:page=Image.new('L',(1280,864))
            page.paste(tile,(count%5*256,count%30//5*144))
            count+=1
            if count%30==0:pages.append(jpeg(page))
        if p.wait() or count!=(probe(video)[0]+1)//2:raise ValueError('Incomplete mask')
    if count%30:pages.append(jpeg(page))
    return pages

def bundle(file,path,asset,pages):
    digest=hashlib.sha256()
    with path.open('x',encoding='ascii') as out,file.open('rb') as src:
        out.write('registerMedia('+json.dumps(asset)+','+json.dumps(pages)+',[')
        while block:=src.read(786432):
            digest.update(block)
            out.write('"'+base64.b64encode(block).decode()+'",')
        out.write(']);')
    return digest.hexdigest()

def audition(f,path):
    flags=['-v','error','-select_streams','a:0','-show_entries','stream=index,codec_name','-of','csv=p=0']
    audio=sp.check_output(['ffprobe',*flags,str(f)]).decode().strip()
    if not audio:return None
    codec=['-c:a','copy'] if audio.endswith(',aac') else ['-c:a','aac','-b:a','192k']
    sp.run(['ffmpeg','-nostdin','-v','error','-i',str(f),'-map','0:a:0',*codec,'-movflags','+faststart',str(path)],check=True)
    bundle_path=path.with_suffix('.audio.js')
    with bundle_path.open('x',encoding='ascii') as out,path.open('rb') as src:
        out.write('registerSound([')
        while block:=src.read(786432):
            out.write('"'+base64.b64encode(block).decode()+'",')
        out.write(']);')
    path.unlink()
    return 'media/'+bundle_path.name

def custom_luts(folder):
    if not folder:return {}
    output={}
    for f in sorted(folder.glob('*.cube')):
        if not re.fullmatch(r'[\w .-]{1,60}',f.stem):raise ValueError('Use a simple LUT name')
        size=None;raw=bytearray()
        for line in f.read_text('utf-8-sig').splitlines():
            z=line.partition('#')[0].strip().split()
            if not z or z[0]=='TITLE':continue
            if z[0]=='LUT_3D_SIZE':size=int(z[1]);continue
            if z[0] in ('DOMAIN_MIN','DOMAIN_MAX'):
                if list(map(float,z[1:]))!=[float(z[0]=='DOMAIN_MAX')]*3:raise ValueError('Only standard LUT domains are supported')
                continue
            if len(z)!=3:raise ValueError('Expected three channels')
            raw.extend(max(0,min(255,round(float(v)*255))) for v in z)
        if size!=33 or len(raw)!=3*33**3:raise ValueError('Provide a 33 x 33 x 33 .cube LUT')
        output['custom-'+f.stem]=base64.b64encode(raw).decode()
    return output

def build(args):
    net=None
    if args.people:
        import onnxruntime as ort
        opt=ort.SessionOptions();opt.intra_op_num_threads=2
        net=ort.InferenceSession(str(args.people),opt,providers=['CPUExecutionProvider'])
    videos=sorted((v for v in args.input.iterdir() if v.is_file() and v.suffix.lower()=='.mp4'),key=lambda f:f.name) if args.flat else sorted(args.input.glob('*/video.mp4'))
    if not videos:raise ValueError('Expected one subfolder per take with video.mp4')
    out=args.output.resolve()
    if HERE.parents[2] in out.parents or (HERE.parents[2].name=='core' and HERE.parents[3] in out.parents):raise ValueError('Keep review outputs outside the reusable kit')
    if out.exists():raise FileExistsError('Use a new version folder')
    assets=out/'media';assets.mkdir(parents=True)
    items=[]
    for i,video in enumerate(videos):
        folder=video.parent
        name=video.stem if args.flat else folder.name
        frames,fps,w,h=probe(video)
        asset=f'take{i+1:03}'
        opts={} if args.flat else read(folder/'studio.json',{})
        cuts=[dict(at=0,f=frames)] if args.flat else read(folder/'timeline.json',[dict(at=0,f=frames)])
        at=0
        for c in cuts:
            if c['at']!=at or type(c['f'])!=int or c['f']<1:raise ValueError('Timeline must contain consecutive positive frame ranges')
            at+=c['f']
        if at!=frames:raise ValueError(f'Timeline mismatch for {folder.name}: {at} vs {frames}')
        pins=opts.get('pins',[])
        for p in pins:
            if type(p['frame'])!=int or not 0<=p['frame']<frames or not .1<=p.get('seconds',2)<=frames/fps+10 or not isinstance(p['label'],str):raise ValueError('Bad replay marker')
        tracks={} if args.flat else captions(folder,frames/fps)
        media=[];pages=sheets(video,net,args.flat)
        for j,f in enumerate([video] if args.flat else [video,*sorted(folder.glob('alt-*.mp4'))]):
            if probe(f)!=(frames,fps,w,h):raise ValueError('Use aligned A/B variants with identical dimensions, fps and duration')
            path=assets/f'{asset}-{j}.js'
            digest=bundle(f,path,asset,pages)
            sound=audition(f,path.with_suffix('.m4a'))
            media.append(dict(sound=sound,path='media/'+path.name,label=f.stem if j else 'Originale',sha256=digest))
        wav=folder/'mic.wav'
        audio=None
        extra=[]
        for j,sound in enumerate([] if args.flat else sorted(folder.glob('mix-*'))):
            if sound.suffix.lower() not in ('.wav','.m4a','.mp3','.flac'):continue
            seconds=float(sp.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(sound)]))
            if abs(seconds-frames/fps)>.10:raise ValueError('Align the additional audio to the final cut')
            extra.append(dict(label=sound.stem,sound=audition(sound,assets/f'{asset}-audio{j}.m4a')))
        if not args.flat and wav.exists():
            audio=f'media/{asset}.wav';shutil.copyfile(wav,out/audio)
        image=board(video,cuts,fps,assets/(asset+'.jpg'))
        x=dict(id=name,title=opts.get('title',''),asset=asset,w=w,h=h,fps=fps,frames=frames,
               tracks=tracks,cuts=[dict(at=c['at'],f=c['f']) for c in cuts],sources=media,video=video.name if args.flat else folder.name+'/video.mp4',
               img=image,board='media/'+asset+'.jpg',version=args.version+' / '+name,pins=pins,audio=audio,extra=extra,
               header=opts.get('protectTop',0),bright=opts.get('brightness',.5),fadeIn=opts.get('fadeIn',0),fadeOut=opts.get('fadeOut',0),look='original')
        if not 0<=x['header']<1 or not 0<=x['bright']<=1 or min(x['fadeIn'],x['fadeOut'])<0:raise ValueError('Invalid grading options')
        items.append(x)
        print(name,frames,'frames',len(tracks),'languages',len(media),'mixes',len(pages),'mask sheets')
    extra_tables=custom_luts(args.luts)
    data=dict(project=args.project,lutHash=hashlib.sha256(json.dumps(extra_tables).encode()).hexdigest(),custom=list(extra_tables),version=args.version,items=items)
    data['signature']=hashlib.sha256(json.dumps(data,sort_keys=True,allow_nan=False).encode()).hexdigest()
    text=(HERE/'studio.html').read_text('utf-8-sig')
    tables=read(HERE/'studio-grades.json',{})|extra_tables
    text=text.replace('/*TABLES*/',json.dumps(tables).replace('<',r'\u003c')).replace('/*PROJECT*/',json.dumps(data).replace('<',r'\u003c'))
    (out/'Editor.html').write_text(text,'utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--project',required=True);p.add_argument('--version',required=True)
    p.add_argument('--luts',type=Path,help='Optional directory of 33-point .cube files')
    p.add_argument('--flat',action='store_true',help='Read standalone MP4s in the input folder without sidecars')
    p.add_argument('--people',type=Path,help='Optional local foreground ONNX model')
    build(p.parse_args())
