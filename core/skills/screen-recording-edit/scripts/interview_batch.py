"""Render approved keep ranges with external audio and short equal-power crossfades."""
import argparse,json,math,re,subprocess as sp
from fractions import Fraction
from pathlib import Path

def duration(path):
    return float(sp.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(path)]))

def render(row,root,out):
    name=row['id']
    if not re.fullmatch('[a-zA-Z0-9_-]+',name): raise ValueError('Invalid take ID')
    video=(root/row['camera']).resolve()
    audio=(root/row['mic']).resolve()
    fps=Fraction(str(row['fps']))
    offset=float(row['mic_trim_s'])
    if not 0<fps<=240 or not math.isfinite(offset):raise ValueError('Check fps and offset')
    ranges=row['keep']
    if not ranges:raise ValueError('No keep ranges')
    vdur=duration(video);adur=duration(audio)
    n=len(ranges);g=[];frames=0;last=0;timeline=[]
    for j,(a,b) in enumerate(ranges):
        if type(a)!=int or type(b)!=int or not last<=a<b or (b-a)/fps<.04 or b/fps>vdur+.001:raise ValueError('Check source frame ranges')
        last=b
        start=float(a/fps)+offset-(.005 if j else 0)
        end=float(b/fps)+offset+(.005 if j<n-1 else 0)
        if start<0 or end>adur+.0001:raise ValueError('Mic coverage or fade handles missing')
        g.append(f'[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v{j}]')
        g.append(f'[1:a]aresample=48000,atrim=start_sample={round(start*48000)}:end_sample={round(end*48000)},asetpts=PTS-STARTPTS[a{j}]')
        timeline.append(dict(at=frames,f=b-a,k=f'take{j+1}',file=f'{name} frames {a}..{b-1}'))
        frames+=b-a
    g.append(''.join(f'[v{j}]' for j in range(n))+f'concat=n={n}:v=1:a=0,fps={fps},format=yuv420p[out]')
    track='a0'
    for j in range(1,n):
        g.append(f'[{track}][a{j}]acrossfade=ns=480:c1=qsin:c2=qsin[m{j}]')
        track=f'm{j}'
    target=out/name
    target.mkdir()
    file=target/'video.mp4'
    sp.run(['ffmpeg','-nostdin','-n','-v','error','-threads','2','-i',str(video),'-i',str(audio),'-filter_complex_threads','2','-filter_complex',';'.join(g),'-map','[out]','-map',f'[{track}]','-c:v','libx264','-threads','3','-crf','16','-c:a','aac','-b:a','192k','-movflags','+faststart',str(file)],check=True)
    streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(file)]))['streams']
    if int(streams[0]['nb_frames'])!=frames or abs(float(streams[1]['duration'])-float(frames/fps))>.03:raise ValueError('Verify source frame rate and output duration')
    (target/'timeline.json').write_text(json.dumps(timeline,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('plan',type=Path);p.add_argument('destination',type=Path)
    args=p.parse_args()
    plan=json.loads(args.plan.read_text('utf-8-sig'))
    args.destination.mkdir()
    failed=False
    for row in plan:
        try:render(row,args.plan.parent,args.destination)
        except Exception as exc:
            failed=True;print('Inspect',row.get('id'),exc)
    raise SystemExit(int(failed))
