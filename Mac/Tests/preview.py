"""Extract lossless, transparent key poses and a real-time cut of the new scenes."""
import sys,subprocess as sp
from pathlib import Path
from alpha import premultiplied
work=Path(sys.argv[1])
base=Path(__file__).resolve().parents[1]
out=base/'Review/过程/桌面联动'
still=out/'透明帧'
still.mkdir(exist_ok=True)
def render(*args):
    sp.run(['ffmpeg','-y','-v','error','-nostdin',*map(str,args)],check=True)
keys=dict(hammer=[43,55,94,137,143,162,181,191],fan=[39,73,98,123,155,197,212],
          parcel=[35,70,105],delivery=[140,200,347],evict=[85,108,132,169,247,265,298],
          cart=[70,77,92,112,162,203,245,295,315,328,348,401],haul=[76,84,158,220,315,345],
          stow=[148,149,162,190,246,263,264,345])
for name,frames in keys.items():
    select='+'.join(f'eq(n,{i+80})' for i in frames)
    render('-i',work/f'{name}.mkv','-vf',f"select='{select}'",'-fps_mode','vfr','-pix_fmt','rgba',
           '-threads','2',still/f'{name}-%02d.png')
    for j,i in enumerate(frames,1):
        (still/f'{name}-{j:02d}.png').replace(still/f'{name}_i{i:03d}.png')
# No time remapping. Cut only at neutral body poses on the shared stage.
clips=[('hammer',0,314),('fan',80,368),('parcel',80,260),('evict',80,434),('cart',80,482),('stow',80,547)]
inputs=[]
filters=[]
for j,(name,start,end) in enumerate(clips):
    inputs+=['-threads','2','-i',work/(name+'.mkv')]
    color=['252e47','faefd9','252e47','faefd9','252e47','faefd9'][j]
    filters.append(f'[{j}:v]trim=start_frame={start}:end_frame={end},settb=1/60,setpts=N,{premultiplied}format=bgra[fg{j}]')
    filters.append(f'color=c=0x{color}:s=960x456:r=60[bg{j}]')
    filters.append(f'[bg{j}][fg{j}]overlay=x=2:y=18:shortest=1:alpha=premultiplied:format=rgb[o{j}]')
filters.append(''.join(f'[o{j}]' for j in range(len(clips)))+f'concat=n={len(clips)}:v=1:a=0,format=yuv420p[v]')
render(*inputs,'-filter_complex_threads','3','-filter_complex',';'.join(filters),'-map','[v]',
       '-c:v','libx264','-crf','13','-preset','fast','-threads','3','-movflags','+faststart',out/'联动预览.mp4')
