"""Rebuild all runtime artwork. Colour palettes stay local to each subprocess."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

art = Path(__file__).resolve().parent
destination = art/'Generated'


def draw(*args):
    subprocess.run([sys.executable, str(art/(args[0]+'.py')), *args[1:]], check=True)


def render():
    shutil.copytree(art/'Cast', destination, dirs_exist_ok=True)
    draw('crate')
    # Each tuple is an ordered chain. Throws match their solo warm-up,
    # and the reply must start on the exact catch pose.
    jobs = [[('dreams',)], [('flight',)]]
    for skin in ('dali','night','aliu','laojiao','props'):
        jobs.extend([[('events',skin)], [('archive',skin)], [('hatch',skin)]])
        if skin == 'props':
            continue
        reply = 'retort' if skin in ('dali','night') else 'ambush'
        jobs.extend([[('workers',skin)], [('toys',skin),('send',skin)],
                     [('handoff',skin)], [('receive',skin),(reply,skin)]])
        jobs.extend([('moments',key,skin)] for key in ('type','cinema','heat','cell','coffee'))

    def run(chain):
        for task in chain:
            draw(*task)
            print('OK',*task,flush=True)

    with ThreadPoolExecutor(max_workers=min(6,os.cpu_count() or 2)) as pool:
        list(pool.map(run,jobs))
    print('Runtime resources:',destination)


if __name__ == '__main__':
    render()
