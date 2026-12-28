"""Build a portable local review page. Each child directory needs video.mp4."""
import argparse,hashlib,json,os,subprocess as sp
from fractions import Fraction
from pathlib import Path
from urllib.parse import quote

def probe(path):
    stream=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',str(path)]))['streams'][0]
    return float(Fraction(stream['avg_frame_rate'])),int(stream['nb_frames'])

def build(root,out,version):
    takes=[]
    for video in sorted(root.glob('*/video.mp4')):
        folder=video.parent
        fps,frames=probe(video)
        def optional(name,default):
            f=folder/name
            return json.loads(f.read_text('utf-8-sig')) if f.exists() else default
        files={}
        for v in [video,*sorted(folder.glob('alt-*.mp4'))]:
            if probe(v)!=(fps,frames):raise ValueError('Variant timing mismatch')
            files[v.stem]=quote(Path(os.path.relpath(v,out.parent)).as_posix())
        cues=optional('karaoke.json',{})
        for track in cues.values():
            for c in track:
                if not 0<=c['a']<c['b'] or len(c['text'].split())!=len(c['starts']):raise ValueError('Check cue times and words')
        cuts=optional('timeline.json',[])
        takes.append(dict(name=folder.name,files=files,fps=fps,frames=frames,cues=cues,cuts=cuts))
    if not takes:raise ValueError('Expected a video.mp4 per subfolder')
    data=json.dumps(dict(version=version,takes=takes),ensure_ascii=True).replace('<',r'\u003c')
    template=Path(__file__).with_name('collection.html').read_text('utf-8-sig')
    with out.open('x',encoding='utf8') as f:f.write(template.replace('/*DATA*/',data))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path);p.add_argument('output',type=Path);p.add_argument('--version',required=True)
    a=p.parse_args();build(a.folder.resolve(),a.output.resolve(),a.version)
