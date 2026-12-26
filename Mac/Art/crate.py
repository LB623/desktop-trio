"""Shared two-ended bar. Origin in the show is 94.5pt left of R3's rig origin."""
import actions, character
import ink as p
from archive import res

def draw():
    p.crate(False)
    p.move(495,0,0,-1,1)
    p.box('45303a',201,74,7,14,1.57,1.36)
    p.box('796670',202.12,75,4,.97)
    p.box('46394b',180.45,80.36,24.49,7.1,2.36,1.74)
    p.box('9c8990',181,81.3,21,2.4,1)
    p.box('fff5c9',181,81.6,19.4,.92)
    p.box('6f6169',179.1,79.4,4.91,10.4,1.4,1.25)
    p.box('ffdd95',180.26,80.8,2.45,1.66)
    p.box('d7ae80',180.26,86.8,2.45,1.65)
    p.end()

(res/'Props').mkdir(parents=True,exist_ok=True)
p.render(144,175.5,draw).save(res/'Props'/'teamCrate.png')

actions.props(res/'Props')
p.render(12,0,lambda:character.snore(p)).crop((0,0,24,24)).save(res/'Props'/'sleep.png')
