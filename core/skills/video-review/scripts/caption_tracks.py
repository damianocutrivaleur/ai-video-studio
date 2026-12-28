"""Build karaoke.json from timed SRT tracks and optional word timings on the final cut."""
from pathlib import Path
import re,json,argparse

def ms(s):
    h,m,s,f=map(int,re.split('[:,.]',s))
    return ((h*60+m)*60+s)*1000+f

def load(f,starts):
    rows=[]
    for block in re.split(r'\n\s*\n',f.read_text('utf-8-sig').strip()):
        num,ts,*lines=block.splitlines()
        a,b=map(ms,ts.split(' --> '))
        words=' '.join(lines).split()
        if not words or b<=a or rows and a<rows[-1]['b']:raise ValueError(f'Check cue {num}')
        timing=starts.get(num)
        if timing is None and starts:raise ValueError('Missing word timings')
        marks=timing if timing is not None else [round(a+(b-a)*i/len(words)) for i in range(len(words))]
        if len(marks)!=len(words) or sorted(marks)!=marks or marks[0]<a or marks[-1]>=b:raise ValueError(f'Check word marks {num}')
        rows.append(dict(a=a,b=b,text=' '.join(words),starts=marks,estimated=timing is None))
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    folder=p.parse_args().folder
    tracks={}
    for f in folder.glob('*.srt'):
        w=f.with_suffix('.words.json')
        tracks[f.stem]=load(f,json.loads(w.read_text('utf-8-sig')) if w.exists() else {})
    if not tracks:raise ValueError('Provide language-named SRT files')
    with (folder/'karaoke.json').open('x',encoding='utf8') as out:json.dump(tracks,out,ensure_ascii=False)
