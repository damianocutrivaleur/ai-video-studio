"""Offline 48 kHz mono speech enhancement for a matching 180-feature MossFormer2 ONNX export."""
import argparse, subprocess
from pathlib import Path
import numpy as np
from scipy import signal as sig, ndimage as nd
from scipy.io import wavfile
import onnxruntime as ort
sr=48000
def N(t):return round(t*sr)
def smooth(t):return .5-.5*np.cos(np.pi*t)
def model(path):
 opt=ort.SessionOptions()
 opt.intra_op_num_threads=2
 opt.inter_op_num_threads=1
 return ort.InferenceSession(str(path),opt,providers=['CPUExecutionProvider'])
window=np.hamming(1920).astype('f')
hz=np.arange(1025)*sr/2048
mel=lambda f:1127*np.log(1+f/700)
pts=np.linspace(mel(20),mel(24000),62)
bank=np.clip(1-np.abs(mel(hz[:,None])-pts[None,1:-1])/(pts[1]-pts[0]),0,1).astype('f')
def delta(x):return nd.correlate1d(x,[-.2,-.1,0,.1,.2],axis=0,mode='nearest')
def block(x):
 win=np.lib.stride_tricks.sliding_window_view(x.astype('f'),1920)[::384]
 w=(win-win.mean(axis=1,keepdims=True))*32768
 q=(w-.97*np.pad(w,((0,0),(1,0)),mode='edge')[:,:-1])*window
 from scipy import fft
 p=np.abs(fft.rfft(q,n=2048,axis=-1))**2
 f=np.log(np.maximum(p@bank,np.finfo('f').eps))
 d=delta(f);features=np.concatenate([f,d,delta(d)],axis=1)
 mask=sess.run(None,{'features':features[None]})[0][0]
 X=fft.rfft(win*window,axis=-1)
 out=sig.istft((X*mask).T/window.sum(),sr,window=window,nperseg=1920,noverlap=1536,boundary=False)[1]
 return out
def enhance(x):
 x0=x.copy()
 x=np.pad(x,(N(1.5),N(16)),mode='reflect')
 y=np.zeros_like(x)
 w=smooth(np.arange(N(1))/N(1))
 for a in range(0,len(x0),N(11)):
  z=block(x[a:a+N(15)])
  z[:N(1)]=0;z[N(1):N(2)]*=w;z[N(12):N(13)]*=1-w;z[N(13):]=0
  y[a:a+len(z)]+=z
 return y[N(1.5):N(1.5)+len(x0)]

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('input',type=Path);p.add_argument('weights',type=Path);p.add_argument('output',type=Path)
 p.add_argument('--wet',type=float,default=.65)
 args=p.parse_args()
 if not 0<=args.wet<=1 or args.output.suffix.lower()!='.wav' or args.output.exists():p.error('use a new WAV and wet mix from zero to one')
 sess=model(args.weights)
 x=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(args.input.resolve()),'-vn','-ac','1','-ar','48000','-f','f32le','-']),'<f4')
 y=enhance(x)*args.wet+x*(1-args.wet)
 if not np.isfinite(y).all() or y.shape!=x.shape:raise ValueError('Invalid model result')
 with args.output.open('xb') as f:wavfile.write(f,sr,(y/max(1,abs(y).max()/.93)).astype('f'))
