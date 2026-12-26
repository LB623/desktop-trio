"""Compare hashes and state before reporting load and frame time statistics."""
import base64
import csv
from pathlib import Path
from statistics import median, quantiles
import sys
import subprocess

root=Path(sys.argv[1])
reference=None
for version in ("earlier","current"):
    profile=[]
    frames=[]
    for path in sorted(root.glob("*-"+version+".csv")):
        with path.open() as stream:
            rows=list(csv.reader(stream))
        phases={r[1]:list(map(float,r[2:])) for r in rows if r[0]=="phase"}
        clip=[r for r in rows if r[0]=="frame"]
        assert [int(r[1]) for r in clip]==list(range(1801)),path
        assert sum(r[2]=="press" for r in clip)==6 and sum(r[2]=="wear" for r in clip)==36
        states=[r[6:] for r in clip]
        if reference is None: reference=states
        for i,(before,after) in enumerate(zip(reference,states)):
            assert before==after,(path,i,before,after)
        profile.append(phases)
        frames.extend(clip)
        print(path.name,"over budget",[(int(r[1]),r[2],round(float(r[5]),2)) for r in clip if float(r[5])>1000/60])
    if not profile: continue
    def measure(phase,index,scale=1):
        return round(median(p[phase][index]/scale for p in profile),3)
    print(version,len(profile),"processes. Medians in ms",
          "Cast",measure("Cast",0),"Visits",measure("Visits",0),"Theatre",measure("Theatre",0),
          "through first composite",measure("composite",1))
    print("RSS MiB at first",measure("composite",2,2**20),"at 30s",measure("30s",2,2**20),
          "peak",measure("30s",4,2**20))
    for label in ("all","perform","wear","press","pickup","drag"):
        sample=[float(r[5]) for r in frames if label=="all" or r[2]==label]
        print(label,len(sample),"p95",round(quantiles(sample,n=100,method="inclusive")[94],3),
              "max",round(max(sample),3))
    print("PASS",len(frames),"frame hashes, touch tests and states,",
          sum(int(row[0]) for row in reference),"repeated pairs per pass")
if (root/"open.mkv").is_file():
    cmd=["ffmpeg","-nostdin","-v","error","-xerror","-i",root/"open.mkv",
         "-pix_fmt","bgra","-f","framehash","-hash","sha256","-"]
    lines=subprocess.check_output(cmd,text=True).splitlines()
    hashes=[bytes.fromhex(r.split(",")[-1]) for r in lines if not r.startswith("#")]
    assert hashes==[base64.b64decode(r[1]) for r in reference]
    print("PASS",len(hashes),"decoded BGRA frames")
