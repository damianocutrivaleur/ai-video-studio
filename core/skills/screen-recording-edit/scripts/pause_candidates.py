"""Suggest long pauses and optionally exact filler tokens from a local word transcript. Never cuts media."""
import argparse,subprocess as sp,json,re
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('mic',type=Path)
p.add_argument('--words',type=Path,help='JSON list of word, start and end in microphone seconds')
p.add_argument('--noise',type=float,default=-40)
p.add_argument('--seconds',type=float,default=.6)
args=p.parse_args()
if not -100<=args.noise<=-5 or not .1<=args.seconds<=30:p.error('Check silence settings')
raw=sp.run(['ffmpeg','-nostdin','-hide_banner','-i',str(args.mic.resolve()),'-vn','-af',f'silencedetect=noise={args.noise}dB:d={args.seconds}','-f','null','-'],check=True,stderr=sp.PIPE).stderr.decode(errors='replace')
rows=[]
for lo,hi in re.findall(r'silence_start: ([\d.e+-]+).*?silence_end: ([\d.e+-]+)',raw,flags=re.S):
    if float(hi)-float(lo)>.25:rows.append(dict(start=float(lo)+.12,end=float(hi)-.12,reason='pause'))
if args.words:
    for w in json.loads(args.words.read_text('utf-8-sig')):
        if w['word'].strip(' .,!?').lower() in {'um','umm','uh','erm','ehm','hmm'} and 0<=w['start']<w['end']:
            rows.append(dict(start=w['start'],end=w['end'],reason='possible filler'))
print(json.dumps(sorted(rows,key=lambda w:w['start']),indent=2))
