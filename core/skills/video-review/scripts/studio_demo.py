"""Make local test inputs with no client material."""
from pathlib import Path
import argparse,json,subprocess

def demo(root):
    root.mkdir()
    for i,(size,fps) in enumerate([('640x360',25),('360x640',30)]):
        folder=root/('Portrait' if i else 'Landscape')
        folder.mkdir()
        for side in range(1 if i else 2):
            name='alt-mix.mp4' if side else 'video.mp4'
            subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i',f'testsrc2=size={size}:rate={fps}','-f','lavfi','-i',f'sine=frequency={330+side*220}:sample_rate=48000','-t','4','-threads','2','-c:v','libx264','-c:a','aac',str(folder/name)],check=True)
        if i:continue
        subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','color=black:s=640x360:r=25,drawbox=x=200:y=30:w=240:h=300:color=white:t=fill','-t','4','-threads','2',str(folder/'mask.mp4')],check=True)
        (folder/'timeline.json').write_text(json.dumps([dict(at=0,f=50),dict(at=50,f=50)]))
        (folder/'studio.json').write_text(json.dumps(dict(title='Test mix',pins=[dict(label='First line',frame=12,seconds=1.5)])))
        for lang,words in [('en','Pick a color'),('es','Elige un color')]:
            (folder/(lang+'.srt')).write_text(f'1\n00:00:00,100 --> 00:00:01,800\n{words}\n\n2\n00:00:02,100 --> 00:00:03,900\n{words}!')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);demo(p.parse_args().root)
