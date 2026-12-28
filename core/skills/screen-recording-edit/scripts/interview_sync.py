"""Read-only batch pairing and speech delay estimates. Positive delay trims the mic."""
import argparse,json,subprocess
from pathlib import Path
import numpy as np

def envelope(path):
    pcm=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path.resolve()),
        '-map','0:a:0','-ac','1','-ar','16000','-af','highpass=f=500,lowpass=f=6500','-f','f32le','-'])
    x=np.frombuffer(pcm,'<f4')
    y=np.log(1e-5+x[:len(x)//80*80].reshape(-1,80).std(1))
    if len(y)<2000:
        raise ValueError('need at least ten seconds')
    return y-np.convolve(y,np.ones(70)/70,'same')

def estimate(camera,mic,limit):
    # 5 ms bins. Find the matching mic window independently at several positions.
    n=min(len(camera),len(mic))
    pad=round(limit*200)
    if n<2*pad+1200:
        raise ValueError('too short for this search range')
    span=min(2400,(n-2*pad)//2)
    rows=[]
    for pos in np.linspace(pad,n-pad-span,5,dtype=int):
        a=camera[pos:pos+span]; b=mic[pos-pad:pos+span+pad]
        a=a-a.mean()
        energy=np.maximum(0,np.convolve(b*b,np.ones(span),'valid')-np.convolve(b,np.ones(span),'valid')**2/span)
        corr=np.correlate(b,a,'valid')/np.sqrt(np.maximum(1e-12,energy*(a@a)))
        best=int(np.argmax(corr))
        rows.append([float(pos/200),(best-pad)/200,round(float(corr[best]),3)])
    lags=[lag for _,lag,score in rows if score>=.35 and abs(lag)<limit]
    ok=len(lags)>=4 and max(lags)-min(lags)<=.04
    return dict(status='candidate' if ok else 'inspect',mic_trim_s=float(np.median(lags)) if ok else None,windows=rows)

def scan(root,limit):
    for folder in sorted(root.iterdir()):
        if not folder.is_dir() or folder.is_symlink():continue
        def files(exts):
            return [p for p in folder.iterdir() if p.is_file() and not p.is_symlink() and p.suffix.lower() in exts]
        v=files({'.mov','.mp4','.mkv'});m=files({'.wav','.m4a','.flac'})
        if len(v)!=1 or len(m)!=1:
            yield dict(folder=folder.name,status='inspect',videos=len(v),microphones=len(m));continue
        try:
            yield dict(folder=folder.name,**estimate(envelope(v[0]),envelope(m[0]),limit))
        except (ValueError,subprocess.CalledProcessError) as exc:
            yield dict(folder=folder.name,status='inspect',error=type(exc).__name__)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--limit',type=float,default=4)
    args=p.parse_args()
    if not 0<args.limit<=60:p.error('limit must be in (0,60]')
    print(json.dumps(list(scan(args.root,args.limit)),indent=2))
