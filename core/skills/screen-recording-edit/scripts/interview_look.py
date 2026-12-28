"""Apply a local .cube grade and/or a person-protected background blur to a CFR take."""
from pathlib import Path
import json,subprocess as sp,argparse,shutil,tempfile
import numpy as np
from PIL import Image,ImageFilter

def render(src,out,model,cube,radius):
    info=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',str(src)]))['streams'][0]
    w,h=info['width'],info['height']
    if info['r_frame_rate']!=info['avg_frame_rate']:raise ValueError('Normalize variable frame rate first')
    if model:
        import onnxruntime as ort
        opt=ort.SessionOptions();opt.intra_op_num_threads=2
        net=ort.InferenceSession(str(model),opt,providers=['CPUExecutionProvider'])
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        filters=[]
        if cube:
            shutil.copyfile(cube,Path(tmp)/'grade.cube')
            filters=['-vf','lut3d=grade.cube']
        read=['ffmpeg','-v','error','-threads','2','-i',str(src),'-an',*filters,'-pix_fmt','rgb24','-threads','1','-f','rawvideo','-']
        write=['ffmpeg','-n','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',info['r_frame_rate'],'-i','-','-i',str(src),'-map','0:v','-map','1:a?','-c:v','libx264','-threads','3','-pix_fmt','yuv420p','-crf','16','-c:a','copy','-movflags','+faststart',str(out)]
        prev=None
        with sp.Popen(read,cwd=tmp,stdout=sp.PIPE) as decoder,sp.Popen(write,stdin=sp.PIPE) as encoder:
            while raw:=decoder.stdout.read(w*h*3):
                if model:
                    im=Image.frombytes('RGB',(w,h),raw)
                    x=np.array(im.resize((256,144)),dtype='f').transpose(2,0,1)[None]/255
                    m=net.run(None,{'pixel_values':x})[0][0,0]
                    if m.shape!=(144,256) or not np.isfinite(m).all():raise ValueError('Expected a 144x256 mask')
                    m=np.clip(m,0,1)
                    prev=m if prev is None else .75*m+.25*prev
                    mask=Image.fromarray((prev*255).astype('uint8')).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1)).resize((w,h))
                    raw=Image.composite(im,im.filter(ImageFilter.GaussianBlur(radius)),mask).tobytes()
                encoder.stdin.write(raw)
            encoder.stdin.close()
            if decoder.wait() or encoder.wait():raise RuntimeError('Inspect incomplete output')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('src',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--people',type=Path);p.add_argument('--cube',type=Path);p.add_argument('--radius',type=float,default=12)
    a=p.parse_args()
    if a.out.exists() or not (a.people or a.cube) or not 0<=a.radius<=80:p.error('Specify a new target and an effect')
    render(a.src.resolve(),a.out.resolve(),a.people,a.cube,a.radius)
