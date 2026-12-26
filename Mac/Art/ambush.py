"""Two endings for the returned paper plane. Points at 60 Hz, y down."""
from math import sin, pi, ceil
import sys
from archive import Bank, dump, res
import receive, identities, forge, glider, pickup, cards, tap, ink as p, handoff
from performance import curve, ease, mix

CUE=30
SOCKET={'laojiao':(73,32,158),'aliu':(77,-18,164)}
LENGTH={'laojiao':182,'aliu':227}
PEAK={'laojiao':98,'aliu':148}
pulse=receive._pulse
head=receive._head


def wrists(s,b,near,far):
    for k,(x,y,a),d in [('near',near,-1),('far',far,1)]:
        # The elbow flares out as the paper is brought across the bib.
        ax,ay=b[k+'Sleeve'][0]
        ex,ey=b[k+'Arm'][0]
        u,v=b[k+'Hand'][0]
        flex=s['active']
        reach=max(0,min(1,(ay-y)/27))
        px=mix(ex,mix(ax,x,.5)+d*(8.7-4.8*reach),flex)
        py=mix(ey,mix(ay,y,.52)+5*flex-4*reach,flex)
        tap._arm(s,b,k,px-ex,py-ey,x-u,y-v,a)


def foreman(i):
    # The gaze arrives first. A twitching nose, two false starts, a sneeze
    # and a delayed cap bounce. The boots never slide during the recoil.
    c=lambda *v:curve(i,*v)
    lean=c(0,0,11,5,21,-3,30,1,36,-13,45,4,52,-1,61,2,69,-6,74,3,82,-4,
           91,-11,94,-10,101,13,108,7,117,-3,132,2,139,6,148,-3,160,7,169,-3,181,0)
    dip=c(0,0,12,1,22,.24,30,1.28,36,4.65,44,.16,52,1.68,61,.7,70,1.33,76,.42,
          90,1.78,96,.51,102,6.53,111,2.31,121,.34,131,1.82,140,3.09,154,.52,163,3.08,175,.04,181,0)
    pitch=c(0,-3,12,-9,24,-6,30,0,36,-14,44,4,52,-4,61,.35,68,-7,75,3,83,-11,
            91,-15,95,-14,101,14,105,10,113,0,122,-11,137,1,142,6,152,-3,163,7,174,-6,181,-3)
    s,b=receive._base(lean,dip,pitch,c(0,0,19,.91,37,3.24,54,.32,74,1,93,3.51,101,.38,132,1,172,0))
    s.update(look=c(0,0,9,-.41,24,-.25,30,.25,41,.73,78,.84,98,.04,117,-.62,136,.51,
                    146,.83,163,.72,177,0),
             alert=c(0,0,21,-.68,32,-1,43,-5.31,54,-7.71,82,-5,114,-.42,
                     141,-.38,157,-5.64,163,-7.21,170,-.44,181,0),
             brow=c(0,0,11,-.3,23,1.21,35,-.91,43,.4,56,1.35,67,-.61,75,1.07,86,.24,
                    96,-1.18,105,-.64,120,1.33,138,.48,147,-1,160,-.58,173,-.89,181,0),
             blink=max(c(27,0,33,1,38,1,44,0,78,0,89,.7,95,.29,98,1,107,1,115,0),
                       *(pulse(i,t) for t in (11,61,74,141,166))),
             helmet=c(24,0,33,.14,38,-1.38,44,1.5,51,-.62,58,0,92,.78,99,-2.3,104,2.85,
                      111,-1.24,118,.51,128,0,141,.82,149,0,166,.31,178,0),
             smile=c(0,0,9,.81,19,0),
             gasp=c(19,0,27,.74,34,0,41,.54,62,.21,75,.84,81,.6,93,1.62,104,1.13,121,0),
             mouth=c(127,0,145,.72,154,.2,168,.54,181,0),
             cross=c(32,0,45,.76,53,1,72,.93,87,0),red=c(30,0,36,.77,47,.35,62,.77,
                   69,.92,75,.48,90,1,101,1,129,.53,147,.32,164,0),
             active=c(0,0,20,1,161,1,181,0),palm=c(115,0,128,1,152,1,167,0),
             pinch=c(128,0,141,.92,152,1,161,.77,170,0),lift=0)
    nx=c(0,14.6,20,19,36,6,45,14,66,21,78,16,94,26,103,8,118,16,130,22,145,41,150,39,
         156,48,166,25,181,14.6)
    ny=c(0,75.66,24,67,38,52,49,63,66,57,76,64,94,54,103,68,121,65,132,62,143,48,150,44,
         157,48,168,69,181,75.66)
    fx=c(0,67.4,25,71,38,75,51,67,71,71,92,68,104,78,119,73,133,81,141,79,149,75,162,46,172,65,181,67.4)
    fy=c(0,76.16,26,69,37,55,51,67,74,69,92,57,102,72,115,68,131,57,137,63,142,67,149,64,164,69,181,76.16)
    wrists(s,b,(nx,ny,-54*s['pinch']),(fx,fy,24*s['palm']))
    return s,b


def sneeze(i,s,b):
    c=lambda *v:curve(i,*v)
    if i==CUE:return *SOCKET['laojiao'],1,1
    if i<=98:
        # Pivot around the actual moustache, compressing the folds on hit.
        a=s['pitch']+c(30,158,34,166,39,196,46,169,54,185,61,178,68,184,75,173,
                       81,183,90,175,95,186,98,168)
        k=c(30,1,34,.78,39,1.05,44,.97,49,1)
        x,y=head(s,b,12+1.25*s['turn'],7.89+.52*s['brow'])
        dx,dy=glider._roll(19*k,0,a)
        u=ease((i-30)/2)
        return mix(73,x-dx,u),mix(32,y-dy,u),a,k,1
    a=c(98,sneeze(98,*foreman(98))[2],105,197,126,330,136,365,142,343,151,363,165,336)
    if i<136:
        u=(i-98)/38
        x,y=sneeze(98,*foreman(98))[:2]
        ex,ey=foreman(136)[1]['farHand'][0]
        return mix(x,ex,u)+10*sin(pi*u),mix(y,ey-12,u)-4*63*u*(1-u),a,1,1
    x,y=b['farHand'][0]
    k=c(151,1,158,.64,168,0)
    return x,y-12*k,a,k,k


def jumper(i):
    c=lambda *v:curve(i,*v)
    # Crouch, push, constant-acceleration flight and bent knees on impact.
    t=min(1,max(0,(i-17)/30))
    h=4*35*t*(1-t)
    tuck=sin(pi*t)**2
    lean=c(0,0,7,-4,13,8,23,1,30,-4,36,-6,44,-3,50,5,59,-2,69,3,80,6,89,2,97,8,104,5,
           111,9,116,-6,127,-9,137,-2,144,4,151,-2,162,-7,171,-4,179,-9,186,9,
           192,5,199,-2,208,6,218,-2,226,0)
    dip=c(0,0,6,.43,13,6.26,17,0,29,.53,39,.87,47,0,51,6.66,59,.14,67,1.87,77,.73,
          82,2.28,91,.68,98,2.64,104,.36,111,3.13,117,.08,131,1.12,139,.22,144,3.71,151,.85,
          159,1.34,170,.38,180,2.43,185,.12,192,2.14,201,.27,209,2.24,220,.43,226,0)
    pitch=c(0,-3,8,-7,13,3,24,-13,30,-10,36,-3,45,0,52,11,61,2,70,7,81,10,91,4,98,9,
            105,2,111,6,116,-7,125,-15,139,-6,144,4,151,-6,160,-11,171,-8,180,-13,186,11,
            193,5,199,-3,210,6,219,-5,226,-3)
    s,b=receive._base(lean,dip,pitch,c(0,0,13,1.22,27,3.24,39,2.13,52,.4,74,.98,
                                       106,1,117,2.74,136,1.07,170,1.98,211,.76,226,0))
    s.update(look=c(0,0,7,-.53,16,-.33,29,-.67,38,-.17,49,.66,57,.57,67,.9,113,.79,120,-.52,
                    140,-.57,150,-.24,160,.11,182,-.42,191,.53,205,.89,218,0),
             alert=c(0,0,9,-1.76,28,-.59,54,-.21,72,-6.31,94,-6.84,109,-5.22,121,-2.41,139,-5.06,
                     149,-1.61,159,-.18,184,-.87,199,-.24,207,-5.6,223,0),
             brow=c(0,0,8,1.31,14,-.83,26,1.12,34,.35,43,.76,52,-.47,64,.93,78,-.32,99,-.55,112,0,
                    120,1.2,144,.26,153,1.47,168,1.03,180,.57,191,-.87,199,1,216,.44,226,0),
             smile=c(0,0,11,.54,21,.25,35,.95,59,1,72,.2,99,.34,105,.62,116,.36,131,.67,144,.46,
                     156,1,177,1.03,188,.66,200,.73,215,.95,226,0),
             gasp=c(13,0,22,.57,33,.24,45,0,115,0,125,.57,139,0),
             blink=max(pulse(i,v) for v in (12,34,52,83,99,116,143,184,202,218)),
             helmet=c(9,0,15,1.26,23,.31,32,-.42,45,-1.05,53,2.03,61,-.5,69,0,99,.68,108,0,
                      118,.47,132,0,145,1.21,152,-.83,161,0,184,-1.23,191,1.11,199,-.4,214,0),
             salute=c(147,0,156,1,167,1,176,0),
             palm=c(10,0,22,1,132,1,138,0,143,0,155,1,172,1,181,.83,
                    190,1,205,.84,217,0),
             pinch=c(58,0,72,.89,92,1,114,.97,125,.74,134,0,194,0,205,.8,217,0),
             active=c(0,0,11,1,209,1,226,0),lift=h)
    nx=c(0,14.6,13,8,23,4,32,7,42,13,51,11,60,19,75,34,85,44,90,36,97,42,104,36,
         111,39,117,49,125,18,145,24,159,27,179,24,187,11,201,19,208,32,226,14.6)
    ny=c(0,75.66,13,71,23,63,31,55,44,61,51,71,59,66,72,61,85,56,91,62,99,60,110,65,
         117,44,134,67,145,62,159,68,178,65,189,59,198,63,208,67,226,75.66)
    fx=c(0,67.4,10,71,15,75,23,81,30,77,35,76.5,45,82,53,80,61,75,74,61,83,58,95,62,104,63,
         111,68,116,78,123,71,138,73,148,71,159,71,167,72,179,68,191,77,200,73,210,45,219,64,226,67.4)
    fy=c(0,76.16,9,67,14,62,21,43,28,27.1,30,28,36,36,46,49,52,66,59,58,70,63,84,65,95,60,
         104,64,111,68,117,45,126,57,139,68,148,55,158,25,166,26,180,63,194,54,201,61,210,69,226,76.16)
    wrists(s,b,(nx,ny,-51*s['pinch']),(fx,fy,21*s['palm']))
    if h>0:
        for k in b:
            b[k]=[(x,y-h) for x,y in b[k]]
        for k,dx,dy,r in [('near',-7,-6,21),('far',8,-3,-13)]:
            s[k+'Roll']=r*tuck
            for bone,j in [('Boot',0),('Boot',1),('Calf',1),('Calf',0),('Thigh',1)]:
                x,y=b[k+bone][j]
                ankle=bone=='Boot' or bone=='Calf' and j==1
                b[k+bone][j]=(x+(dx if ankle else 4)*tuck,y+(dy if ankle else dy*.57)*tuck)
    return s,b


def loot(i,s,b):
    if i==CUE:return *SOCKET['aliu'],1,1
    c=lambda *v:curve(i,*v)
    x,y=b['farHand'][0]
    if i<=67:
        k=c(30,1,34,.84,40,1.04,45,1,53,.91,59,1)
        return x,y-c(30,11.62,34,9.6,39,13.3,47,12,52,9.5,62,12),c(
               30,164,34,176,42,151,53,183,60,163,67,178),1,k
    if i<=114:
        return (c(67,67.78,77,49,83,47,94,51,102,49,108,51,111,54,114,63,118,75),
                c(67,50,78,55,84,53,89,56,96,51,101,55,106,53,111,56,114,50,117,32),
                c(67,178,81,187,89,175,98,184,106,177,111,181,114,180),1,1)
    if i<=140:
        t=(i-114)/26
        ex,ey=head(s,b,0,-24+s['helmet'])
        return mix(63,ex,t)+27*sin(pi*t),mix(50,ey,t)-4*41*t*(1-t),180+s['pitch']*ease(t)+19*sin(pi*t),1,1
    if i<=184:
        x,y=head(s,b,0,-24+s['helmet'])
        return x,y-c(140,0,144,-1.12,149,3,154,0),180+s['pitch']+c(140,0,144,9,150,-5,157,0,183,0),1,1
    if i<199:
        t=(i-184)/15
        ox,oy,a,_,_=loot(184,*jumper(184))
        tx,ty=jumper(199)[1]['farHand'][0]
        return mix(ox,tx,t)+22*sin(pi*t),mix(oy,ty-10,t)-4*15*t*(1-t),mix(a,180,t)+17*sin(pi*t),1,1
    k=c(199,1,205,.83,214,0)
    return x,y-10*k,c(199,180,205,166,213,187),k,k


def paperhat(i):
    # Reopen the blue reverse of the plane, then turn both corners down.
    # Its centre crease becomes the ridge of a tiny admiral's hat.
    p.move(0,0,-180)
    unfold=ease((i-71)/13)
    # Each facet opens along a separate crease. In this orientation
    # the nose becomes the left edge and the blue keel becomes the top.
    if unfold<1:
        u=unfold
        nose=(-19,-9*u)
        tail=(mix(17,19,u),mix(12,9,u))
        join=(7*(1-u),mix(-4,9,u))
        wing=(mix(14,19,u),mix(-10,-9,u))
        keel=(mix(8,19,u),mix(-12,-9,u))
        p.poly('a6e6ff',*tail,nose,join,sw=1.72)
        p.poly('fffbe8',14,10-2*u,(-14,.7-7*u),(8,11*u-1))
        p.poly('318ecd',*join,nose,keel,sw=1.55)
        p.poly('86d7f3',*join,nose,wing,sw=1.64)
        p.poly('f9fff4',6,-5+11*u,(-13,-1-5*u),(11,-8.6+3*u))
        p.line('458ac6',1.27,9,7,(5,2.2))
    if unfold>0:
        a=curve(i,83,0,90,1)
        b=curve(i,89,0,97,1)
        brim=curve(i,95,0,102,1)
        p.ctx.saveLayerAlpha(None,round(255*unfold))
        p.move(0,0,0,.87+.13*unfold,.76+.24*unfold)
        left=-19*(1-a)
        right=19*(1-b)
        top=mix(-9.4,-16,.5*a+.5*b)
        p.poly('ace3ff',-19,9,(-19,-6+8*a),(left,top),(right,top),(19,-6+8*b),(19,9),sw=1.61)
        p.poly('3d94d4',-17,7,(-17,-5+7*a),(left*.86,top+1.4),(right*.86,top+1.4),
               (17,-5+7*b),(17,7))
        for d,k in ((-1,a),(1,b)):
            p.move(0,0,0,d,1)
            if k>0:
                p.poly('fff8dc',0,0,(0,top+1),(18*k,2),(1.6,3),sw=1.53)
                p.poly('90cff5',1,top+3,(16*k,1),(1.27,-1))
                p.poly('fbfff7',1.6,top+5,(11*k,-1),(1.87,-3))
            p.end()
        p.line('c1ecf7',1.06,0,top+2,(0,5))
        p.poly('e0f8ff',-20,mix(7,0,brim),(20,mix(7,0,brim)),(17,9),(-17,9),sw=1.61)
        if brim>0:
            p.move(0,8*(1-brim),0,1,brim)
            p.poly('348bcf',-17,5,(17,5),(16,8),(-16,8))
            p.poly('fffbe9',-17,1,(17,1),(16,3),(-16,3))
            p.oval('204981',0,1.51,5.06,5.28,1.1)
            p.poly('ffcb38',0,-2.64,(1.25,.31),(4,.39),(1.96,2.21),(2.61,5),
                   (0,3.38),(-2.65,5),(-2,2.21),(-4,.39),(-1.25,.31))
            p.end()
        p.end()
        p.ctx.restore()
    p.end()


def body(who,s,b):
    if who=='laojiao':
        receive._body('dali',s,b)
        r=s.get('red',0)
        if r:
            p.ctx.saveLayerAlpha(None,round(255*r))
            p.move(*head(s,b,11.25+1.25*s['turn'],6.24),s['pitch'])
            p.oval('e74332',0,0,5.23,3.65,.94,'a13442')
            p.oval('ff8661',0,-.74,4.69,2.21)
            p.oval('fff3d6',-1.44,-1.15,1.51,.91)
            p.end()
            p.ctx.restore()
    else:pickup.draw(p,b,s)


def fingers(s,b):
    if s['palm']>0:
        palm=ease((s['palm']-.21)/.32)
        salute=s.get('salute',0)
        receive._overlay('aliu',dict(s,palm=palm),b)
        if salute>0:
            # Flatten the fingers together and tip the wrist to the rim.
            x,y=b['farHand'][0]
            p.move(x,y,18*salute,salute,salute)
            n=salute*9
            p.path('ffb568',[-8,-4,(-11-n,-5),(-16-n,-9,-12-n,-11,-7-n,-9),
                             (4,-7),(11,-4,10,2,6,3),(0,4),(-3,2,-7,1,-8,-4)],1.46)
            p.line('ffd98d',1.74,-9-n,-8,(-1,-5))
            p.line('c46937',1.21,-9-n,-5,(-1,-3))
            p.end()
    if s['pinch']>0:receive._overlay('laojiao',dict(s,pinch=ease((s['pinch']-.11)/.39)),b)


def effects(who,i,s,b):
    if who=='aliu':
        for x,y,at in [(60,-40,31),(91,-45,34),(99,-18,37),(84,44,100),
                       (14,27,102),(10,3,151),(69,-15,155),(84,15,158),(4,30,166)]:
            forge._glint(x,y-.33*(i-at),1.09*pulse(i,at,4,12))
        if 47<i<62:
            n=(i-47)/15
            for d in (-1,1):
                x=37+d*(26+21*ease(n))
                y=97-10*sin(n*pi)
                p.move(x,y,0,d*(1-n),1-n)
                p.poly('ffe6bd',-10,0,(-9,-5,-5,-4,-3,-6),
                       (2,-12,6,-5,5,-3),(10,-5,13,-1,9,0),sw=.98,edge='955d3c')
                p.end()
    else:
        for at in (35,99):
            r=pulse(i,at,5,11)
            if r<0.05:continue
            for d in (-1,1):
                if at==99 and d==1:continue
                x=-4 if d==-1 else 86
                y=14+(i-at)*.22
                p.move(x,y,7*d,d*r,r)
                p.poly('ffc337',0,-2,(5,-14),(10,-11),(6,-4),(14,-6),(12,1),(4,2),sw=1.59)
                p.line('fff7b7',1.67,5,-6,(6,-10))
                p.end()
        if 98<i<116:
            # A short puff from the nose disperses as the glider comes loose.
            t=(i-98)/18
            for j in (-1,0,1):
                x=73+(24-j*j*3)*ease(t)
                y=43+(7+10*j)*t
                p.move(x,y,12*j)
                r=sin(pi*t)
                p.line('4386aa',4*r,-8*r,0,(5*r,0))
                p.line('edffff',2.2*r,-8*r,0,(5*r,0))
                p.end()


def shade(s,b):
    if not s['lift']:return forge._shadow(b)
    t=s['lift']/35
    p.ctx.saveLayerAlpha(None,round(255*(1-.38*t)))
    p.oval('36201831',b['spine'][0][0]+1,97,30-10*t,3.1-t)
    for k in ('far','near'):
        p.oval('58201831',b[k+'Boot'][0][0]+1,98-(k=='far'),13-6*t,1.57-.81*t)
    p.ctx.restore()


def layers(who,i,s,b,hold=False):
    out={}
    def add(name,z,draw,top=-1):
        def tile():
            p.move(0,-top)
            draw()
            p.end()
        image=p.render(138,-24,tile)
        rect=image.getbbox()
        if rect:
            l,t,r,d=rect
            assert l>0 and r<272 and t>0 and d<204 and t+2*top>-128 and d+2*top<=202,(who,i,name,rect,top)
            out[name]=image.crop(rect),l-48,t+2*top,z
    base=-1-ceil(max(0,s['lift']-.1))
    if not hold:add('prop_'+who+'Shadow',1,lambda:shade(s,b),0)
    add(who,3,lambda:body(who,s,b),base)
    if s['palm'] or s['pinch']:
        add(who+'_hand',6,lambda:fingers(s,b),base)
    if hold:return out
    if i>=CUE:
        x,y,a,sx,sy=(loot if who=='aliu' else sneeze)(i,s,b)
        if sx>0:
            def paper():
                p.move(x,y,a,sx,sy)
                if who=='aliu' and i>71:paperhat(i)
                else:glider._fold(100,(0,0,0))
                p.end()
            add('prop_glider',7,paper,round(y)-31)
    if who=='aliu' and 27<i<178 or who=='laojiao' and (30<i<46 or 94<i<116):
        add('fx_ambush',10,lambda:effects(who,i,s,b),0 if 47<i<62 else -60 if i<47 and who=='aliu' else -30)
    return out


def pack(skin):
    who,_=identities.install_art(skin)
    folder=res/'Visits'/skin/'reply'
    bank=Bank(folder)
    poses=Bank(folder/'Pickup')
    pickup_frames=pickup.clips(cards.home)['pickup']
    frames=[]
    recoveries=[]
    def parts(i,bones,hold=False):
        return [dict(name=name,id=(poses if hold else bank).add(image,True),x=x,y=y,z=z)
                for name,(image,x,y,z) in layers(who,i,*bones,hold).items()]
    for i in range(LENGTH[who]):
        start=(jumper if who=='aliu' else foreman)(i)
        frames.append(parts(i,start))
        steps=[]
        for n in range(1,9):
            s,b=handoff.transition(start,pickup_frames[n],n)
            steps.append(dict(parts=parts(i,(s,b),True),hands=receive._hands(b)))
        recoveries.append(dict(start=receive._hands(start[1]),steps=steps))
    bank.close()
    poses.close()
    assert frames[0]==frames[-1],who
    dump(folder/'tracks.json',dict(ordinary=frames,encore=frames))
    dump(folder/'Pickup'/'tracks.json',dict(ordinary=recoveries,encore=recoveries))
    dump(folder/'timing.json',dict(branch=CUE-1,peak=PEAK[who]))
    x,y,a=SOCKET[who]
    dump(folder/'socket.json',dict(x=x,y=y,angle=a,scale=1,cue=CUE))


if __name__=='__main__':
    for name in sys.argv[1:] or LENGTH:
        pack(name)
