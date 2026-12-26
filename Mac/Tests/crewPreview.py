"""Check the two-speed review films and cut the roster demonstration."""
import csv
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys

from PIL import Image,ImageDraw,ImageFont,ImageEnhance
from alpha import premultiplied
from deskpreview import rooftop

mac=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1])
app=mac/'底下那仨.app/Contents'
assert hashlib.sha256((app/'MacOS/VisitLive').read_bytes()).hexdigest()==(out/'inputs.sha256').read_text().split()[0]
with (out/'crew.csv').open() as f: rows=list(csv.DictReader(f))
for name,count in [('normal',1),('slow',2)]:
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_entries',
        'stream=width,height,nb_frames,r_frame_rate',out/(name+'.mp4')]))['streams'][0]
    assert (info['width'],info['height'],int(info['nb_frames']),info['r_frame_rate'])==(1280,1104,count*len(rows),'60/1')

starts={}
for i,row in enumerate(rows):
    starts.setdefault(row['take'],i)
    assert i==starts[row['take']]+int(row['n'])==int(row['frame'])
    if float(row['alpha'])>0:
        assert row['target']!='-' and 24<float(row['x'])<1256 and 24<float(row['y'])<528
for take in starts:
    clip=[row for row in rows if row['take']==take]
    ms=[float(r['elapsedMS'])+float(r['wearMS'])+float(r['blendMS']) for r in clip]
    print(take,len(ms),'markers',sum(float(r['alpha'])>0 for r in clip),
          'p95',round(statistics.quantiles(ms,n=100)[94],3),'max',round(max(ms),3),
          'over',[(i,round(t,2)) for i,t in enumerate(ms) if t>1000/60])

roster=json.loads((app/'Resources/roster.json').read_text())['actors']
faces={}
for actor in roster:
    role=actor['characterID']
    profile=json.loads((app/'Resources/Characters'/role/'character.json').read_text())
    actor['profile']=profile
    for skin in profile['skins']:
        portrait=Image.open(out/(actor['actorID']+'-'+skin['skinID']+'.png')).convert('RGBA')
        face=portrait.resize((104,88),Image.Resampling.LANCZOS)
        faces[role,skin['skinID'],True]=face
        faces[role,skin['skinID'],False]=ImageEnhance.Brightness(ImageEnhance.Color(face).enhance(.2)).enhance(.58)

scenes=[
    ('table',0,342,'谁在当班？找一下就知道','菜单栏「那仨」 → 工友名单 → 找一下'),
    ('solo',0,209,'今天只想和小满一起工作','选「只看小满」，下次开工她还在'),
    ('everyone',0,341,'全员上场，各自忙各自的','戴上哪顶帽子，名单上的头像就跟着换'),
    ('pause',0,176,'暂停了，也能找到她','标记消失后，小满还停在原来的那一帧'),
    ('drag',17,171,'往哪儿走，标记就跟到哪儿','其他人继续做自己的事'),
    ('errand',146,370,'大力去拿工具了','他出门时，照样能叫阿溜打哈欠、叫老焦望风'),
    ('nap',143,230,'嘘，别把他们吵醒','找人不会打断午睡，也不会换掉梦泡'),
]
outfits='tailor' in starts
if outfits:
    expected=[(43,'0100'),(113,'0110'),(183,'1110'),(253,'1111')]
    for n,looks in expected:
        assert rows[starts['tailor']+n]['night']==looks
    assert rows[starts['team']+104]['night']=='1111'
    assert rows[starts['team']+287]['night']=='0000'
    scenes=[
        ('tailor',0,306,'阿溜戴月牙，老焦戴火苗','桌边三人在「小剧场设置」里换。小满在「工友名单」里换。'),
        ('team',0,350,'四个人，一起换班','工友名单 → 当班工友换上夜班装。手上的活接着做。'),
        ('drag',12,182,'换上星灯，别松手','拖起和落地时，鞋底和手掌的位置都不变。'),
        ('hatch',54,408,'这只鸟记住了哪顶帽子？','蛋在帽子间弹跳时，点一下你想选的人。'),
        ('errand',153,396,'大力出门了，另外两人各忙各的','阿溜打个哈欠，老焦望望风。'),
        ('doze',117,347,'梦还没做完，就要换班了','午睡时也能换装。下次打开，每个人都记得自己的选择。'),
    ]
tracks=[(i,starts[key]+a,frames) for i,(key,a,frames,*_) in enumerate(scenes)]
count=sum(t[-1] for t in tracks)
for i,first,frames in tracks:
    assert rows[first]['take']==rows[first+frames-1]['take']==scenes[i][0]
    if i>0: assert sum(tracks[i-1][1:])<=first,"cuts must follow the source film"
font='/System/Library/Fonts/STHeiti Medium.ttc'
title,small,body,label=[ImageFont.truetype(font,n) for n in [38,24,30,22]]

def background(i,index,t):
    row=rows[index]
    night=(i>=1 and i<=4) if outfits else i>=3
    canvas=Image.new('RGB',(1280,720),'#171d32')
    canvas.paste(rooftop(3 if night else 0,t))
    d=ImageDraw.Draw(canvas)
    ink='#fff6d1' if night else '#13274b'
    d.text((52,56),scenes[i][3],font=title,fill=ink,stroke_width=1,anchor='lm')
    d.text((52,110),scenes[i][4],font=small,fill=ink,anchor='lm')
    d.text((1226,57),('换班时间' if outfits else '工友名单')+'  /  '+str(i+1).zfill(2),font=label,fill=ink,anchor='rm')
    d.rectangle((0,552,1279,555),fill='#394363')
    d.rectangle((0,552,round(1279*t/(count-1)),555),fill='#ffca54')
    for n,actor in enumerate(roster):
        role=actor['characterID']
        nightLook=row['night'][n]=='1'
        duty=row['active'][n]=='1'
        found=role==row['target'] and float(row['alpha'])>.06
        skin='night' if nightLook else 'classic'
        face=faces[role,skin,duty]
        x=round(29+n*1222/len(roster))
        if n>0: d.rectangle((x-2,603,x,675),fill='#3c4667')
        canvas.paste(face,(x+20,594),face)
        d.text((x+139,613),actor['profile']['name'],font=body,anchor='lm',
               fill='#ffcc55' if found else '#fff3d7' if duty else '#8a94ac',stroke_width=1)
        title2=next(s['title'] for s in actor['profile']['skins'] if s['skinID']==skin)
        if not duty: title2='休息中'
        elif row['take']=='nap' or row['pose']=='nap' and role!='xiaoman': title2='午睡中'
        elif row['take']=='errand' and role=='dali' and row['away']=='true': title2='出门拿工具'
        elif row['take']=='pause' and role=='xiaoman' and 22<=int(row['n'])<159: title2='已暂停'
        d.text((x+139,658),title2,font=label,anchor='lm',fill='#becbe1' if duty else '#8a94ac')
        if found: d.rectangle((x+222,605,x+232,615),fill='#ffca54')
    return canvas.tobytes()

cmd=['ffmpeg','-nostdin','-n','-v','error','-f','rawvideo','-pix_fmt','rgb24',
     '-video_size','1280x720','-framerate','60','-i','-','-threads','2','-i',str(out/'crew.mkv')]
selection='+'.join(f'between(n,{start},{start+frames-1})' for _,start,frames in tracks)
graph=f"[1:v]{premultiplied}select='{selection}',settb=1/60,setpts=N[fg];[0:v][fg]overlay=shortest=1:alpha=premultiplied:format=rgb,format=yuv420p"
target=out/('换班时间.mp4' if outfits else '工友名单.mp4')
cmd+=['-filter_complex_threads','2','-filter_complex',graph,'-an','-c:v','libx264',
      '-threads','3','-preset','fast','-crf','14','-movflags','+faststart',str(target)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
    frame=0
    for i,first,frames in tracks:
        print('cut',frame,scenes[i][0],flush=True)
        for n in range(frames):
            p.stdin.write(background(i,first+n,frame))
            frame+=1
    p.stdin.close()
    assert p.wait()==0
actual=subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0',
    '-show_entries','stream=nb_read_frames','-of','csv=p=0',target])
assert int(actual)==count
print('PASS',count,'frames',target)
