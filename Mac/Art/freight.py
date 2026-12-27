"""Delivery actions at 60 Hz. Coordinates in desktop points, Y positive down.
Actors are baked separately. All grips sample the same continuous tracks as
the object they hold, including the strap, seat, trolley handle and lid.
"""
from functools import lru_cache
from math import floor, radians, degrees, sin, cos, pi
from PIL import Image
import identities
import cards
import carry
import ink as p
import actions
from archive import res
import tap
import turn
from performance import mix, curve, ease

lengths = dict(parcel=180, evict=354, cart=402, haul=402, stow=402, park=1)
HOME = carry.HOME
arc = cards._arc


def _add(out, key, x, z, draw, y=0, side=1, top=0, width=128, visible=1):
    if visible <= 0:
        return
    left = floor(x)-width//2
    def render():
        p.move(x-left,y-top,0,side,1)
        if visible < 1:
            p.ctx.saveLayerAlpha(None,round(255*visible))
        draw()
        if visible < 1:
            p.ctx.restore()
        p.end()
    image = p.render(width,0,render,max_height=396)
    bounds = image.getbbox()
    if not bounds:
        return
    # Keep the same ink grid for poses taller than one R3 cell.
    if bounds[3] == 204:
        top += 96
        base = p.render(width,0,render)
        top -= 96
        joined = Image.new('RGBA',(image.width,396))
        joined.paste(image)
        joined.paste(base.crop((0,6,image.width,204)),(0,198))
        p.extend_picture(image,joined)
        image = joined
        bounds = image.getbbox()
    l,t,r,b = bounds
    assert l>0 and r<image.width and t>0 and b<image.height,(key,bounds,top)
    out[key] = image.crop(bounds),left+l/2,top+t/2,z


def _person(out, who, x, s, b, z=9, side=1, y=0, tea=False, palm=None):
    def body():
        if tea:
            p.move(-40,0)
            carry._body(s,b)
            p.end()
        else:
            cards._body(who,s,b)
    def shade():
        p.move(-40,0)
        carry._shadow(s,b)
        p.end()
    _add(out,'prop_'+who+'Shadow',x,1,shade,side=side)
    top=min(0,floor(min(b['head'][0][1]+y-36,b['farHand'][0][1]+y-16)))
    _add(out,who,x,z,body,y,side,top,width=150)
    if palm and palm['active'] > .01:
        def hands():
            if who=='laojiao':
                cards._hands(who,palm,b)
            else:
                for k in ('near','far'):
                    u,v=b[k+'Hand'][0]
                    cards._hand(who,k,u-40,v,0)
        _add(out,who+'_palms',x,z+2,hands,y,side,width=150,
             visible=1 if who=='laojiao' else ease(palm['active']*2))
    if tea and s['showCup']>0:
        def cup():
            p.move(-40,0)
            carry._tea(s,b)
            p.end()
        _add(out,'prop_tea',x,z+1,cup,y,side,floor(b['farHand'][0][1]+y-40))


def _pose(who, weight=1, **values):
    rest = cards._pose(who,'open',0)
    return cards._mix(rest,{**rest,**values},weight)


def _walk(i,a,b,start,finish,steps):
    # The two boots travel in separate arcs. Each one stays planted at the
    # endpoint of its own previous swing for the whole contralateral step.
    x = lambda t: mix(start,finish,ease((t-a)/(b-a)))
    beat = (i-a)*steps/(b-a)
    scale = ease(beat*1.8)*ease((steps-beat)*1.8)
    return x(i), beat, scale, lambda k:start if k<=.5 else finish if k>=steps-.5 else x(a+k*(b-a)/steps)


def _feet(s,b,walk,side=1):
    x,beat,scale,place = walk
    if not scale:
        return
    for j,k in enumerate(('far','near')):
        odd = (j if side*(place(1)-place(0))>0 else 1-j)
        off = 2*floor((beat-odd)/2)+odd
        t = max(0,min(1,beat-off))
        flight = sin(pi*t)
        dx = side*(mix(place(off-.5),place(off+1.5),ease(t))-x)
        roll = (9-20*t)*flight
        v = radians(roll)
        dy = -6.6*flight
        u,w = b[k+'Boot'][0]
        tip = u+dx,w+dy
        b[k+'Boot'] = [tip,(tip[0]+12*cos(v),tip[1]+12*sin(v))]
        b[k+'Calf'][1] = tip
        cx,cy = b[k+'Calf'][0]
        b[k+'Calf'][0] = b[k+'Thigh'][1] = (cx+dx*.59+flight*4.1,cy+dy*.68)
        s[k+'Lift'],s[k+'Roll'] = -dy,roll


def _guide(out,i,end):
    # Eyes move before the finger. A second, shorter jab follows the parcel.
    c=lambda *k:curve(i,*k)
    aim = c(8,0,23,1,38,.77,56,.98,89,.92,111,.51,120,.88,142,0)
    breath = sin(i*.10)*ease(i/12)*ease((end-i)/14)
    r = _pose('laojiao',nx=-25.4+2.4*aim,ny=75.66-2.66*aim,fx=27.4+14*aim,fy=76.16-18*aim+2.6*breath,
              lean=7.5*aim,dip=aim+breath,pitch=-3+5*aim+breath,
              look=c(0,0,9,.89,78,.76,112,1,140,0),gaze=-1.3*aim,brow=aim,
              blink=arc(i,13)+arc(i,93),mouth=aim*.73,point=aim,active=aim)
    _person(out,'laojiao',245,*cards._joint('laojiao',r),side=-1,palm=r)


def _smallbox():
    p.path('935438',[-11,-14,(-7,-17),(11,-17),(11,-3),(7,0),(-11,0)],1.8)
    p.poly('ffd980',-10,-14,(-6.5,-16.3),(10,-16.3),(7,-14))
    p.box('db8b41',-10,-13,17,12,.9)
    p.box('f0af56',-10,-13,17,3)
    p.poly('ffe7ac',-4,-16,(.5,-16),(-1.2,-13),(-1.2,-8),(-5.6,-8),(-5.6,-13))
    p.box('ffedbc',.5,-6,5,3,.65)
    p.line('733745',.86,-8.1,-4,(-5.2,-4))


def _parcel(out,who,i):
    c=lambda *k:curve(i,*k)
    if who=='laojiao':
        return _guide(out,i,179)
    if who=='aliu':
        s,b = carry._passenger('tea',min(i,44,179-i))
        peer = c(28,0,49,.25,69,1,93,.88,117,.96,141,0)
        for j in (0,1):
            x,y=b['head'][j]
            b['head'][j]=(x-7*peer,y+3.2*peer)
        s.update(look=s['look']+.35*peer,alert=-10.5*peer,brow=s['brow']+.47*peer,
                 pitch=s['pitch']-4.8*peer,steam=i/60,blink=s['blink']+arc(i,89))
        return _person(out,who,153,s,b,z=4,tea=True)

    walk = _walk(i,48,92,61,84,3) if i<125 else _walk(i,125,170,84,61,3)
    x,beat,scale,_ = walk
    bob = (1.66*cos(2*pi*beat)-.31)*scale
    weight = c(7,0,25,.55,35,1,107,1,126,0)
    bend = c(5,0,35,1,50,.13,72,0,92,.28,105,1,111,.87,132,0)
    grip = c(6,0,35,1,107,1,123,0)
    height = c(0,76.16,20,72,35,91,52,69,81,67,91,69,105,91,112,83,130,76.16)
    rise = bob*weight
    arm = c(0,27.4,14,30,35,36,48,28,73,25,93,34,105,40,112,37,127,27.4)
    if who=='props':
        if i<=35: bx,by = 97,98
        elif i<105: bx,by = x+arm, height+rise+c(35,7,45,-3,94,-3,105,7)
        else: bx,by = 124,98
        show = c(0,0,13,1,133,1,149,0)
        _add(out,'prop_parcelShadow',bx,2,lambda:p.oval('62201831',0,98,12,2),visible=show)
        _add(out,'prop_parcel',bx,12,_smallbox,by,visible=show)
        return
    swing = 4*sin(pi*beat)*scale
    r=_pose(who,nx=mix(-25.4+swing,arm-12,grip),ny=mix(75.66,height+rise,grip),
            fx=arm+7*grip+swing*(grip-1),fy=height+rise,lean=14*bend+5*grip,dip=8*bend+bob,
            pitch=-3+8*bend+1.5*grip,look=c(0,0,7,1,39,.91,67,.37,89,.92,121,.6,145,0),
            blink=arc(i,38)+arc(i,116)+arc(i,162),brow=-.7*grip,mouth=.48*bend,
            active=grip,rim=c(0,0,35,.3,43,1.1,51,0,105,1,114,0))
    s,b=cards._joint(who,r)
    _feet(s,b,walk)
    _person(out,who,x,s,b,z=9,palm=r)


@lru_cache(None)
def _crate():
    return Image.open(res/'Props'/'teamCrate.png').convert('RGBA')


def _box(out,x,up,show):
    if show<=0:
        return
    # A single immutable crate raster for loading, transport and unloading.
    img = _crate()
    if show<1:
        img=img.copy()
        img.putalpha(img.getchannel('A').point(lambda a:round(a*show)))
    bounds=img.getbbox()
    out['prop_freight']=img.crop(bounds),x-72+bounds[0]/2,bounds[1]/2-up,8
    _add(out,'prop_freightShadow',x,2,lambda:p.oval('5a201831',0,98,47,2.5),
         visible=show*(1-up/34))


def _evicted(i):
    # The original seated gait takes a different path here. This lid stays
    # down and the second upward impulse comes from the shoulder strap.
    c=lambda *k:curve(i,*k)
    if i<45 or i>=181:
        if 181<=i<=308:
            s,b=carry._passenger('wait',(i-181)%72)
        else:
            s,b=carry._passenger('tea',min(i,353-i,44))
        offset=0
    else:
        t=i-45
        if i>117:
            t=c(117,72,136,101,151,124,163,140,171,149,180,168)
        s,b=carry._passenger('ride',t)
        # Remove the old 14pt moving seat and replace it with the new path.
        height=c(83,57.7,85,56.62,88,57.42,97,56.62,115,56.62,119,57.31,
                 130,38,136,35,144,37.21,151,42,159,53,171,71.89)
        if i<83:
            offset=15.9*ease((i-62)/21)
        elif i<=171:
            offset=height-carry._seat(t)-c(165,0,169,1.66,170,1.65,171,0)
        else:
            offset=0
        startled=c(111,0,125,1,152,.68,167,0)
        s.update(blink=s['blink']*(1-startled),surprise=startled,mouth=startled,
                 smile=s['smile']*(1-startled),alert=s['alert']-6*startled)
        # Fold the loose arm towards the bib to leave room for the lifting hand.
        f=c(83,0,106,1,146,1,169,0)
        wx,wy=b['nearHand'][0]
        tap._arm(s,b,'near',f*4.42,2*f,f*(35-wx),f*(b['spine'][0][1]-11-wy),-17*f)
    s['steam']=i/60
    x=c(0,153,73,153,108,164,119,163,134,168,143,166,161,154,171,153)
    # The heel of the strap is stitched into the jacket at the sleeve root.
    a,bh=b['nearSleeve'][0]
    socket=(x-40+a-15,offset+bh+2-c(109,0,125,6,151,5,167,0))
    return s,b,x,offset,socket


def _spill(out,s,b,x,y,i):
    def splash():
        for j in range(4):
            t=(i-120-j*2)/22
            if not 0<t<1: continue
            r=sin(pi*t)**.5
            u,v=16*t+2*j,-(75+11*j)*t*(1-t)+11*t
            p.move(u,v,34*t,r,r)
            p.oval('ef9f24',0,0,1.98,3-.22*j,1.03)
            p.oval('fff498',-.51,-.57,.79)
            p.end()
    if 120<=i<149:
        hx,hy=b['farHand'][0]
        _add(out,'prop_spill',x+hx-48,18,splash,y+hy-7,top=-61)


@lru_cache(None)
def _poses():
    return actions.actions()


def _lift(out,who,i,up):
    # Re-use the exact rigged grasp at both ends of the bar. R3's ankle
    # marks are 5.5pt farther right than home, so step onto those marks.
    right=who=='laojiao'
    t=i-187
    old=_poses()
    if t<54:
        clip=old['approach'][171+t]
    elif t<111:
        clip=actions.supported(carry.BRACED,px=2*up,
            breath=sin((t-54)*.11+(1.4 if right else 0)))
    else:
        clip=old['release'][min(48,t-111)]
    s=clip[0].copy()
    bones=clip[1]
    b={k:[(v[0]-115.5,v[1]) for v in pair] for k,pair in bones.items()}
    # Blend through the original hold key before the weight is applied.
    if 48<=t<=54:
        f=ease((t-48)/6)
        for k,v in carry.BRACED[1].items():
            b[k]=[(mix(x,a-115.5,f),mix(y,h,f)) for (x,y),(a,h,_) in zip(b[k],v)]
        s={k:mix(v,carry.BRACED[0][k],f) for k,v in s.items()}
    if t>=137:
        f=ease((t-137)/29)
        rest,restbones=cards._joint(who,_pose(who))
        for k in b:
            b[k]=[(mix(x,a,f),mix(y,h,f)) for (x,y),(a,h) in zip(b[k],restbones[k])]
        s={k:mix(v,rest[k],f) for k,v in s.items()}
    s["point"]=0
    s['blink']=max(s['blink'],arc(i,264 if right else 301))
    _person(out,who,cards.centres[who],s,b,z=10,side=-1 if right else 1)


def _evict(out,who,i):
    c=lambda *k:curve(i,*k)
    up=c(243,0,263,14.25,270,13.5,280,13.75,298,0)
    if who=='props':
        return _box(out,153,up,c(0,0,18,1,324,1,348,0))
    if i>=187 and who!='aliu':
        return _lift(out,who,i,up)
    if who=='laojiao':
        laugh = c(5,0,48,.15,69,.3,95,.48,120,.89,132,1,152,.85,174,0)
        chuckle=sin((i-116)*.54)*laugh**2
        watch=c(0,0,23,.87,58,.5,81,-.3,107,.12,136,-.49,166,.29,182,.4)
        r=_pose(who,nx=-25.4+7* laugh,ny=75.66-11*laugh,fx=27.4+3.7*laugh,
                fy=76.16-15*laugh+3*chuckle,dip=2*laugh+1.7*chuckle,
                lean=-6.3*laugh,pitch=-3-9*laugh+4*chuckle,look=watch,
                blink=max(arc(i,37),arc(i,91),arc(i,129),arc(i,148)),
                mouth=.87*laugh+.12*chuckle,smile=laugh,brow=.5*laugh)
        x=245
    else:
        s,b,x,y,(hx,hy)=_evicted(i)
        if who=='aliu':
            seated=73<=i<144
            _person(out,who,x,s,b,z=12 if seated else 4,y=y,tea=True)
            _spill(out,s,b,x,y,i)
            if 82<=i<=121:
                _add(out,'prop_seatShadow',x,10,lambda:p.oval('73201831',0,62,28,3),
                     visible=c(82,0,85,1,117,1,121,0))
            if 97<=i<172:
                def strap():
                    ax,ay=b['nearSleeve'][0]
                    dx,dy=ax-40+x-hx,ay+y-hy
                    p.path('3e568c',[0,0,(dx+5,dy-5),(dx+8,dy+16),(0,4)],1.61)
                    p.line('8eb5e5',1.4,1,2,(dx+1,dy+8))
                _add(out,'aliu_strap',hx,11,strap,hy,top=-22,
                     visible=c(97,0,106,1,162,1,172,0))
            return
        walk=_walk(i,62,97,61,79,2) if i<152 else _walk(i,152,186,79,61,2)
        x,beat,scale,_=walk
        grip=c(79,0,108,1,163,1,178,0)
        effort=c(103,0,115,.43,127,1,145,.86,157,.55,172,0)
        lean=c(0,0,28,4,58,-3,79,3,112,12,118,13,131,5,151,11,165,15,185,0)
        r=_pose(who,nx=-25.4-5*grip,ny=75.66-2.9*grip,
                fx=mix(27.4,hx-x,grip),fy=mix(76.16,hy,grip),
                lean=lean,dip=c(0,0,45,1,75,0,118,5,132,-1,163,5,185,0)
                +scale*cos(2*pi*beat),pitch=-3+.6*lean-7*effort,
                look=c(0,0,18,.68,66,-.2,112,.24,130,-.36,169,.71,186,0),
                blink=arc(i,23)+arc(i,59)+arc(i,119)+arc(i,168),
                mouth=.77*effort,brow=-grip,rim=c(0,0,119,.8,129,-.6,139,.3,160,0))
    s,b=cards._joint(who,r)
    if who=='dali':
        _feet(s,b,walk)
        ex,ey=b['farArm'][0]
        dx=(b['farHand'][0][0]-ex-9)*.66*grip
        tap._arm(s,b,'far',dx,-8*grip,0,0,-45*grip)
    if i>=164:
        f=ease((i-164)/23)
        rest,bones=_poses()['approach'][171]
        for k in b:
            b[k]=[(mix(a,u-115.5,f),mix(h,v,f)) for (a,h),(u,v,_) in zip(b[k],bones[k])]
        s.update({k:mix(s[k],v,f) for k,v in rest.items()})
    _person(out,who,x,s,b,z=9,side=-1 if who=='laojiao' else 1)
    if who=='dali' and grip>0:
        def fist():
            u,v=b['farHand'][0]
            cards._hand(who,'far',u-40,v,0)
        _add(out,'dali_grip',x,16,fist,visible=grip,width=156,top=-30)


def _turn(out,who,x,i,side,z):
    # The original turn has three built-in ground ovals. Keep them out of the
    # actor's hit mask and ink the corresponding foot contacts on the floor.
    class Actor:
        def __getattr__(self,name):
            return getattr(p,name)
        def oval(self,colour,*args):
            if colour not in ('36201831','58201831'):
                p.oval(colour,*args)
    points=[HOME[1][k][0][:2] for k in ('nearBoot','farBoot','nearHand','farHand')]
    state=turn._stance(points,i)
    def draw():
        p.move(-40,0)
        turn._draw(Actor(),HOME,i,state)
        p.end()
    def floor():
        p.oval('36201831',state[2]+state[5],97,30,3.6)
        for j,((u,v),_,_,lift) in enumerate(state[3]):
            p.oval('58201831',u-40+state[2],98-j,13-.58*lift,1.57)
    _add(out,who,x,z,draw,side=side,top=-8)
    _add(out,'prop_'+who+'Shadow',x,1,floor,side=side)


def _marshal(out,i):
    # Cross in the back lane, pivot and call the driver over. The return
    # walk clears the left-hand landing mark before the rider dismounts.
    c=lambda *k:curve(i,*k)
    if 131<=i<=159:
        return _turn(out,'laojiao',-52,(i-131)*34/28,-1,3)
    if 364<=i<=398:
        return _turn(out,'laojiao',245,i-364,1,3)
    if i>=399:
        return _person(out,'laojiao',245,*cards._joint('laojiao',_pose('laojiao')),3,-1)
    outbound=i<131
    walk=_walk(i,4,129,245,-52,13) if outbound else _walk(i,211,362,-52,245,14)
    x,beat,scale,_=walk
    side=-1 if outbound else 1
    swing=sin(pi*beat)*scale
    aim=c(161,0,178,1,189,.69,201,1,220,0)
    bob=scale*(1.77*cos(2*pi*beat)-.32)
    r=_pose('laojiao',nx=-25.4+8*swing-6*aim,ny=75.66-7*abs(swing),
            fx=27.4-9*swing+12*aim,fy=76.16-6*abs(swing)-35*aim,
            lean=8*scale-6*aim,dip=bob+aim,pitch=-3+2.6*scale-9*aim,
            brow=-.24*scale+aim,mouth=.27*scale+.72*aim,
            active=aim,point=aim,look=.36*scale-.12*aim,
            blink=sum(arc(i,t) for t in (23,88,187,252,313)))
    s,b=cards._joint('laojiao',r)
    _feet(s,b,walk,side)
    _person(out,'laojiao',x,s,b,3,side,palm=r)


def _wagon(out,axle,raise_bar,visibility,drive=0):
    # Cast-iron hubs rotate by travelled distance, not by elapsed time.
    def motor():
        # The motor sits between the casters, behind even the rear actor.
        # Its cooling fins fill towards the running light before departure.
        p.box('28243d',-22,85.5,44,10.4,2.9,1.76)
        p.box('49516b',-18.6,87,37.2,7.3,1.92)
        p.box('706779',-16.7,89,33.4,1.17,.5)
        p.box('31263a',-5,87.4,10,8.44,1.43,1.31)
        p.poly('ffc044',-1.5,88.2,(2.86,88.2),(.22,91.1),(3.34,91.1),
               (-2.38,95.5),(-.77,92.45),(-3.31,92.45))
        for side in (-1,1):
            p.move(0,0,0,side,1)
            level=max(0,drive*side)
            amber=drive>0
            for j in range(3):
                x=6.62+3.32*j
                p.box('292338',x,89.4,2.33,4.21,.43)
                f=ease(abs(drive)*6-(3+j if level else 2-j))
                if f:
                    p.box(('%02x'%round(255*f))+('ffce3a' if amber else 'ff6541'),x,89.4,2.33,4.21,.43)
            p.box('784435',16.2,88.7,6.24,5.82,1.56,1.43)
            p.box('9f7154',16.86,89.44,4.67,1.73,.69)
            if level>0:
                p.ctx.saveLayerAlpha(None,round(255*level))
                p.box('ffb719' if amber else 'fe4131',16.2,88.7,6.24,5.82,1.56)
                p.box('fffce7' if amber else 'ffc99b',17.65,89.45,4.76,3.74,.97)
                p.line('ffad12' if amber else 'ff4631',2.6,25,89.15,(28.42,91.3),(25,93.67))
                p.line('fff0b3',1.1,25,89.15,(28.42,91.3))
                p.ctx.restore()
            p.end()
    def wheels():
        for x in (-44,44):
            p.move(x,91,degrees((axle+30)/7.5))
            p.oval('362c44',0,0,7.5,7.5,1.8)
            p.oval('574b61',0,0,5.5)
            for j in range(3):
                p.move(0,0,j*120)
                p.line('968797',1.65,.3,0,(.3,5))
                p.end()
            p.oval('c7b5ab',0,0,3.4,3.4,1.17)
            p.box('443649',-1.47,-1.48,2.94,2.96,.76)
            p.end()
            p.line('c0a2a2',.93,x-5.5,88,(x-4,85.4,x-1,85.4))
    def deck():
        p.box('ce662a',-59,80,118,7.7,2.77,2.03)
        p.box('ffb116',-57.7,81,115.4,4,1.62)
        p.box('ffe889',-56,81.25,110,1.24,.54)
        for x in (-48,48):
            p.box('aa5733',x-3,82.5,6,2.42,1.11)
            p.box('ffe0a5',x-2.6,82.4,3,1.7,.66)
        p.move(57,83,-90*(1-raise_bar))
        p.line(p.INK,6.5,0,0,(0,-29),(0,-35,5,-36,10,-36))
        p.line('e78b1f',3.43,0,0,(0,-29),(0,-35,5,-36,10,-36))
        p.line('fff0a5',1.02,.23,-4,(.23,-28),(.23,-34,4,-35,8,-35))
        p.box('4b3a50',5,-39.2,11,6.4,2.14,1.64)
        p.box('a38787',6,-38,8,1.3,.66)
        p.end()
        p.oval('ffa91b',57,83,4.86,4.86,1.82)
        p.oval('754554',57,83,1.87)
    def shade():
        p.oval('33201831',0,98,55,2.67)
        for x in (-44,44):
            p.oval('80201831',x,98,9.33,1.8)
    _add(out,'prop_cartShadow',axle,2,shade,visible=visibility)
    _add(out,'prop_motor',axle,2,motor,width=64,visible=visibility)
    _add(out,'prop_wheels',axle,6,wheels,visible=visibility)
    _add(out,'prop_trolley',axle,7,deck,width=158,visible=visibility)


def _rider(out,i,cx,rise,who="dali"):
    # Dali leaves the left handle, pushes off from the floor and sits. Unfold
    # one elbow behind the helmet and lengthen both legs along the top plane.
    # The seat itself is tied to the top of the loaded crate until toe-off.
    c=lambda *k:curve(i,*k)
    t=(i-120)*40/42 if i<162 else 40+(i-162)*76/90 if i<252 else 116+(i-252)*52/43
    s,b=carry._passenger('ride',t)
    launch=c(120,1,132,0,282,0,295,1)
    if launch:
        rest,bones=cards._joint('dali',_pose('dali'))
        for k in b:
            b[k]=[(mix(a,u,launch),mix(h,v,launch)) for (a,h),(u,v) in zip(b[k],bones[k])]
        for k in rest:
            if k in s: s[k]=mix(s[k],rest[k],launch)
    seat=c(145,0,160,1,252,1,266,0)
    lie=c(161,0,185,.96,197,1,219,.89,236,.78,250,0)
    x=cx+c(130,-92,162,-4,170,-3,247,-3,252,-5,283,-92)
    if who=='aliu':
        # The central passenger jumps straight up out of the rear lane.
        x=cx+c(130,0,162,-2,186,1,219,1.65,252,-2,282,0)+9*lie
    offset=(carry.rise(t)/2-rise)*c(136,0,161,1,252,1,270,0)
    # Upper-body rotation is around the pelvis, never the image centre.
    # The boots articulate separately. Two independent ankle rolls prevent
    # the trailing sole from following the same arc as the leading one.
    hip=b['spine'][0]
    recline=32 if who=='aliu' else 39
    theta=radians(-recline*lie)
    for key in b:
        if key.endswith(('Thigh','Calf','Boot')): continue
        b[key]=[(hip[0]+(u-hip[0])*cos(theta)-(v-hip[1])*sin(theta),
                 hip[1]+(v-hip[1])*cos(theta)+(u-hip[0])*sin(theta)) for u,v in b[key]]
    s['lean']-=recline*lie
    s['pitch']-=28*lie
    s.update(blink=max(s['blink'],lie),smile=lie,mouth=0,
             showCup=0,look=s['look']*(1-lie),alert=s['alert']*(1-lie))
    for j,k in enumerate(('near','far')):
        vx,vy=b[k+'Boot'][0]
        flutter=sin(i*.19+j*1.47)
        tip=(mix(vx,hip[0]+27+j*8,lie),mix(vy,hip[1]-1.6-3*j+flutter*1.52,lie))
        if who=='aliu':
            # Keep the boots clear of the driver, folding both knees to
            # make room rather than shrinking the rider.
            tip=tip[0]-14*lie,tip[1]-(2+3*j)*lie
        b[k+'Boot'][0]=b[k+'Calf'][1]=tip
        s[k+'Roll']=mix(s[k+'Roll'],-61+6.41*flutter,lie)
        kx,ky=b[k+'Calf'][0]
        b[k+'Calf'][0]=b[k+'Thigh'][1]=(mix(kx,hip[0]+11+7*j,lie),
            mix(ky,hip[1]-6.1-2*j+.72*flutter,lie))
        if who=='aliu':
            ux,uy=b[k+'Calf'][0]
            b[k+'Calf'][0]=b[k+'Thigh'][1]=(ux-3*lie,uy-7*lie)
        hx,hy=b['head'][0]
        wx,wy=b[k+'Hand'][0]
        ex,ey=b[k+'Arm'][0]
        tap._arm(s,b,k,(hx-25+49*j-ex)*lie,(hy+17-ey)*lie,
                 (hx-22+44*j-wx)*lie,(hy+2-wy)*lie,-92*lie)
    if seat:
        _add(out,'prop_cushionShadow',cx,10,lambda:p.oval('65201831',0,62-rise,32,3),
             visible=seat)
    # Switch depth only while the lower of the two soles has cleared
    # the highest pixel on the lid, both on the way up and on the way back.
    behind=who=='aliu' and not 149<=i<264
    _person(out,who,x,s,b,z=4 if behind else 13,y=offset,tea=True)


def _cart(out,who,i):
    c=lambda *k:curve(i,*k)
    # Both workers lift the bar high enough for the low deck to roll under.
    # The handle folds down before the empty trolley moves out from the load.
    push=_walk(i,170,245,125,45,6)
    cx=push[0]
    rise=c(66,0,84,22,100,21,112,19,118,19.5,128,19,
           161,19,165,18,172,19,244,19,249,18.6,256,19,
           304,19,317,22,332,21,348,0)
    if who=='props':
        axle=c(0,-30,76,-30,112,125) if i<112 else cx if i<318 else c(318,45,337,-25,346,-31,355,-30)
        bar=c(0,0,114,0,141,1,278,1,305,0)
        drive=c(66,0,76,1,109,1,119,0,308,0,318,-1,337,-1,346,0)
        _wagon(out,axle,bar,c(0,0,18,1),drive)
        return _box(out,cx,rise,c(0,0,18,1,367,1,391,0))
    if who=='laojiao':
        return _marshal(out,i)
    driver=who=='aliu'
    if driver and (i<28 or i>=367):
        return _turn(out,who,153,i*34/28 if i<28 else 401-i,1,9)
    if not driver and 120<=i<=295:
        return _rider(out,i,cx,rise)
    side=-1 if driver else 1
    if i<170:
        walk=_walk(i,28,62,153,217,4) if driver else _walk(i,8,48,61,33,3)
    elif i<=245:
        walk=(cx+92,push[1],push[2],lambda k:push[3](k)+92)
    else:
        walk=_walk(i,350,367,137,153,2) if driver else _walk(i,350,401,-47,61,6)
    x,beat,scale,_=walk
    swing=sin(pi*beat)*scale
    brace=c(35 if not driver else 47,0,66,1,112,1,119,0,295,0,304,1,348,1,361,0)
    grasp=c(121,0,148,1,274,1,301,0) if driver else 0
    press=c(150,0,171,1,203,.87,230,.84,245,-.2,258,0) if driver else 0
    heave=c(62,0,73,.81,96,.58,114,0,304,0,316,.88,339,.78,352,0)
    weight=brace+grasp
    bob=(1.77*cos(2*pi*beat)-.58)*scale
    nx=mix(-25.4+7*swing,36.5,brace)
    ny=mix(75.66-6*abs(swing),82.6-rise,brace)
    fx=mix(27.4-5*swing,43.55,brace)
    fy=mix(76.16-5*abs(swing),80.75-rise,brace)
    r=_pose(who,nx=mix(nx,24,grasp),ny=mix(ny,49,grasp),fx=mix(fx,32,grasp),
            fy=mix(fy,48,grasp),lean=15*brace+9*grasp+7*press+4*scale,
            dip=bob+brace*(7-.26*rise)+grasp*1.8,pitch=-3+7*brace+1.8*grasp-.73*press,
            look=.82*brace+.1*grasp+scale*.22,brow=-heave+.45*grasp,
            mouth=.62*heave+.33*grasp,active=weight,
            blink=sum(arc(i,t) for t in (65,110,154,208,243,300,347) if driver or t<117 or t>299))
    s,b=cards._joint(who,r)
    # Fold the nearer elbow below the wrist rather than extending the
    # generic card-playing sleeve across the whole front of the shirt.
    ex,ey=b['nearArm'][0]
    tap._arm(s,b,'near',(55-ex)*brace+(46-ex)*grasp,(64-ey)*brace+(62-ey)*grasp,0,0,0)
    _feet(s,b,walk,side)
    _person(out,who,x,s,b,9,side,palm=r)


def layers(who,clip,i):
    assert 0<=i<lengths[clip]
    out={}
    if clip=='park':
        if who=='props': _wagon(out,-30,0,1)
    elif i in (0,lengths[clip]-1) and who!='props':
        _person(out,who,cards.centres[who],*cards._joint(who,_pose(who)),side=-1 if who=='laojiao' else 1)
    else:
        {'parcel':_parcel,'evict':_evict,'cart':_cart,'haul':_haul,'stow':_stow}[clip](out,who,i)
    return out


def _signal(out,i):
    # Make space for the driver first. As the trolley clears his boot,
    # Lao Jiao checks the route and calls a halt just before the brake.
    c=lambda *k:curve(i,*k)
    walk=_walk(i,1,34,245,263,2) if i<151 else _walk(i,151,264,263,245,3)
    x,beat,scale,_=walk
    call=c(6,0,18,.53,44,0,90,.66,124,.11,153,.65,184,.23,231,1,256,.85,285,0,
           322,.48,353,0,372,.31,397,0)
    aim=c(158,0,186,.75,204,.52,222,1,266,.93,289,0)
    flap=sin(i*.19)*call
    bob=scale*cos(2*pi*beat)*1.4
    r=_pose('laojiao',nx=-25.4+6*call,ny=75.66-8*call+3*flap,
            fx=27.4+15*aim-6*call,fy=76.16-16*call-17*aim+4*flap,
            lean=4.5*aim-3.1*call,dip=1.25*call+bob+flap,
            pitch=-3+.89*bob-7*call+4*flap,look=.52*call+.4*aim,
            gaze=-.81*aim,brow=call,mouth=.93*call,active=aim,point=aim,
            blink=sum(arc(i,t) for t in (55,123,213,281,347)))
    s,b=cards._joint('laojiao',r)
    _feet(s,b,walk,-1)
    _person(out,'laojiao',x,s,b,z=4,side=-1,palm=r)


def _haul(out,who,i,passenger=False):
    # Dali guides the left end by the carrying bar for the whole journey.
    # The right worker changes from the crate to the trolley and back only
    # with the deck motionless. Neither worker has an independent X tween
    # while pushing. Their planted boots share the trolley's displacement.
    c=lambda *k:curve(i,*k)
    push=_walk(i,166,246,92,39,6) if passenger else _walk(i,157,257,92,39,6)
    cx=push[0]
    up=c(66,0,85,22,101,21,112,19,117,19.6,125,19,
         259,19,265,18.57,271,19,299,19,315,22,331,21,345,0)
    if who=='props':
        axle=c(78,-30,112,92) if i<=112 else cx if i<=316 else c(316,39,338,-32,349,-30)
        drive=c(68,0,78,1,109,1,119,0,306,0,316,-1,332,-1,341,0)
        _wagon(out,axle,c(114,0,144,1,269,1,292,0),1,drive)
        return _box(out,cx,up,c(17,0,39,1,355,1,379,0))
    if passenger and who=='aliu':
        return _middle(out,i,cx,up)
    if not passenger and who=='laojiao':
        return _signal(out,i)
    driver=who!='dali'
    if who=='aliu' and (i<28 or i>=369):
        return _turn(out,who,153,i*34/28 if i<28 else (401-i)*34/32,1,9)
    side=-1 if driver else 1
    if passenger and driver:
        if i<157:
            walk=_walk(i,4,54,245,184,4)
        elif i<=257:
            walk=(cx+92,push[1],push[2],lambda k:push[3](k)+92)
        else:
            walk=_walk(i,351,401,131,245,7)
    elif i<157:
        walk=_walk(i,28,57,153,184,3) if driver else _walk(i,4,54,61,0,4)
    elif i<=257:
        walk=(cx-92*side,push[1],push[2],lambda k:push[3](k)-92*side)
    else:
        walk=_walk(i,351,369,131,153,2) if driver else _walk(i,351,401,-53,61,7)
    x,beat,scale,_=walk
    swing=sin(pi*beat)*scale
    hold=c(40,0,66,1,345,1,355,0)
    handle=c(114,0,146,1,266,1,293,0) if driver else 0
    push_off=c(146,0,168,.83,204,1,233,.7,252,.11,259,-.32,277,0)
    effort=c(50,0,72,1,96,.68,127,.1,196,.7,256,.46,278,.12,316,.69,331,.6,348,.88,364,0)
    bob=scale*(1.56*cos(2*pi*beat)-.63)
    tension=sin(i*.124+side)*hold
    # The hand finds the grip along an arc, not through the hinge.
    change=4*handle*(1-handle)
    nx=mix(-25.4+6*swing,36.5,hold)
    ny=mix(75.66-6*abs(swing),82.6-up,hold)
    fx=mix(27.4-5*swing,43.55,hold)
    fy=mix(76.16-5*abs(swing),80.75-up,hold)
    r=_pose(who,nx=mix(nx,24,handle)-3.5*change,ny=mix(ny,49,handle)-6*change,
            fx=mix(fx,32,handle)-1.5*change,fy=mix(fy,48,handle)-9*change,
            lean=hold*(15-.28*up)-side*5*push_off+1.33*tension,
            dip=hold*(7-.26*up)+bob+.44*tension,
            pitch=-3+hold*(7-.25*up)+1.82*tension,
            look=hold*.82-.74*push_off,gaze=-.5*effort,
            brow=-.73*effort,mouth=.76*effort,active=hold,
            blink=sum(arc(i,t) for t in ((65,118,182,237,302,346) if driver else (46,95,154,218,274,330,384))))
    s,b=cards._joint(who,r)
    if passenger:
        recoil=c(148,0,172,.35,184,1,220,.92,231,1,249,.2,266,0)
        if who=='dali':
            b['head']=[(u-9.2*recoil,v+.46*recoil) for u,v in b['head']]
            s['lean']-=5.7*recoil
        s['pitch']-=5.6*recoil
        s['look']-=.55*recoil
        s['brow']-=.41*recoil
    ex,ey=b['nearArm'][0]
    tap._arm(s,b,'near',(mix(55,45,handle)-ex)*hold,
             (69-.21*up-2*handle-ey)*hold,0,0,0)
    _feet(s,b,walk,side)
    _person(out,who,x,s,b,9,side,palm=r)


def _middle(out,i,cx,up):
    if 120<=i<=295:
        return _rider(out,i,cx,up,'aliu')
    c=lambda *k:curve(i,*k)
    walk=_walk(i,4,54,153,92,4) if i<120 else _walk(i,351,401,39,153,7)
    x,beat,scale,_=walk
    # A quick glance in either direction before committing to the jump.
    peek=c(41,0,67,1,79,.82,98,.93,119,0,296,0,315,.63,338,.42,348,0)
    glance=c(43,0,60,-8.9,74,-8.7,87,-.3,114,0,296,0,319,-8.6,330,-7.9,345,0)
    swing=sin(pi*beat)*scale
    r=_pose('aliu',nx=-25.4+6*swing,ny=75.66-5*abs(swing)-7*peek,
            fx=27.4-6*swing,fy=76.16-5*abs(swing)-6*peek,
            lean=4*peek+.83*swing,dip=scale*(1.43*cos(2*pi*beat)-.69)+.91*peek,
            pitch=-3+4*peek,look=.47*peek,gaze=glance,brow=peek,smile=.78*peek,
            blink=sum(arc(i,t) for t in (24,77,102,320,375)))
    s,b=cards._joint('aliu',r)
    _feet(s,b,walk)
    _person(out,'aliu',x,s,b,z=4)


def _stow(out,who,i):
    _haul(out,who,i,passenger=True)
