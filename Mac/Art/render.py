"""Rebuild all runtime artwork. Colour palettes stay local to each subprocess."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from friends import friends

art = Path(__file__).resolve().parent
destination = art/'Generated'


def draw(*args):
    subprocess.run([sys.executable, str(art/(args[0]+'.py')), *args[1:]], check=True)


def render(from_113=False):
    shutil.copytree(art/'Cast', destination, dirs_exist_ok=True)
    if not from_113:
        draw('crate')
    # Each tuple is an ordered chain. Throws match their solo warm-up,
    # and the reply must start on the exact catch pose.
    draw('friends')
    jobs = [[('dreams',)]] + [[('friends', key)] for key in friends]
    if not from_113:
        jobs.append([('flight',)])
    legacy = ('dali','night','aliu','laojiao')
    ensemble = (*legacy,'indigo','ember')
    solo = ('xiaoman','star')
    jobs.extend([('lantern',key)] for key in ('dali','night',*solo,'air'))
    for skin in (*ensemble,'props'):
        jobs.append([('hatch',skin)])
        if from_113 and skin in (*legacy,'props'):
            continue
        jobs.extend([[('events',skin)], [('archive',skin)]])
        if skin == 'props':
            continue
        reply = 'retort' if skin in ('dali','night') else 'ambush'
        jobs.extend([[('toys',skin),('send',skin)], [('receive',skin),(reply,skin)]])
    for skin in solo:
        jobs.append([('toys',skin)])
    for skin in (*ensemble,*solo):
        if from_113 and skin in legacy:
            continue
        jobs.extend([[('workers',skin)], [('handoff',skin)]])
        jobs.extend([('moments',key,skin)] for key in ('type','cinema','heat','cell','coffee'))

    def run(chain):
        for task in chain:
            draw(*task)
            print('OK',*task,flush=True)

    with ThreadPoolExecutor(max_workers=min(6,os.cpu_count() or 2)) as pool:
        list(pool.map(run,jobs))
    print('Runtime resources:',destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--from-1.13',dest='legacy',action='store_true',
                        help='Draw only the additions to an imported 1.13 resource tree')
    render(parser.parse_args().legacy)
