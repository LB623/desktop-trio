// Native 17-column visitors. Frame numbers match the 60 Hz desktop rigs.
// All mirroring is around the seat, including a loose clasp and a flying star.
struct FriendBeat {
    int air, nod, gaze, leftEar, rightEar, tail, wave, clap, nose, cup, breath;
    bool shut, grin, gasp;
};

FriendBeat friendBeat(Move move, int f, bool bunny) {
    FriendBeat p{};
    switch (move) {
    case Move::Rest:
        p.breath=pulse(f,bunny ? 42 : 90,bunny ? 40 : 88,1);
        p.shut=distance(f-(bunny ? 92 : 48))<=3;
        p.gaze=bunny ? pulse(f,44,23,1)-pulse(f,162,14,1) : -pulse(f,87,17,1);
        p.leftEar=pulse(f,40,9,2);
        p.rightEar=pulse(f,145,10,1);
        p.tail=pulse(f,110,11,2);
        break;
    case Move::Watch:
        p.gaze=int(f>=4 && f<50);
        p.nod=mix(0,2,f-46,14)-mix(0,2,f-7,12);
        p.leftEar=pulse(f,26,10,2);
        p.rightEar=pulse(f,15,9,2);
        p.shut=distance(f-(bunny ? 49 : 55))<=2;
        p.tail=pulse(f,25,13,2);
        break;
    case Move::Pat:
        p.nod=pulse(f,7,7,2)-pulse(f,14,6,1)-pulse(f,34,11,1);
        p.shut=(f>=4 && f<=(bunny ? 10 : 26)) || (bunny && distance(f-28)<=6);
        p.grin=f>3 && f<41;
        p.gasp=distance(f-18)<=6;
        p.leftEar=pulse(f,21,6,3)+pulse(f,34,6,2);
        p.rightEar=pulse(f,24,7,2);
        p.wave=mix(0,6,f-7,12)-mix(0,6,f-34,13);
        p.tail=pulse(f,26,11,2);
        break;
    case Move::Cheer:
        if (bunny) {
            p.nod=pulse(f,32,9,2)-pulse(f,42,8,1)+pulse(f,73,7,1)+
                  pulse(f,123,7,1)+pulse(f,150,6,2)+pulse(f,172,7,1);
            p.air=arc(f-124,24,3);
            p.leftEar=pulse(f,39,7,3)+pulse(f,141,12,3)+pulse(f,172,9,2);
            p.rightEar=pulse(f,73,8,2)+pulse(f,145,11,3);
            p.gaze=f>=6 && f<42 ? -1 : f>=56 && f<=91 ? 1 : f>=158 && f<179 ? -1 : 0;
            p.shut=distance(f-33)<5 || distance(f-73)<4 || distance(f-132)<7 ||
                   distance(f-150)<4 || distance(f-178)<10;
            p.grin=p.shut;
            p.gasp=distance(f-47)<8 || distance(f-132)<8;
            p.cup=mix(0,4,f-78,19)-mix(0,4,f-129,13);
            p.wave=pulse(f,182,15,6);
        } else {
            p.nod=pulse(f,13,9,1)+pulse(f,58,10,2)-pulse(f,70,10,2)-
                  pulse(f,101,7,1)+pulse(f,110,7,2)-pulse(f,120,9,2)+pulse(f,162,6,2);
            p.nose=mix(0,4,f-14,22)-mix(0,4,f-187,20);
            p.shut=distance(f-13)<4 || distance(f-64)<4 || distance(f-111)<4 ||
                   distance(f-163)<4 || distance(f-200)<5;
            p.grin=f>=125;
            p.gaze=-pulse(f,84,17,1)-pulse(f,171,15,1);
            p.gasp=distance(f-135)<18;
            p.tail=pulse(f,58,11,2)+pulse(f,109,11,2)+pulse(f,162,12,1);
            p.clap=mix(0,4,f-126,8)-mix(0,4,f-143,8);
        }
        break;
    case Move::Lift:
        p.air=mix(0,3,f-2,9);
        p.nod=-pulse(f,4,5,1);
        p.gasp=bunny && f>=6;
        break;
    case Move::Grab:
        p.air=3+pulse(f,10,11,1)-pulse(f,27,10,1);
        p.tail=pulse(f,53,15,1);
        p.gaze=pulse(f,18,15,1)-pulse(f,54,15,1);
        p.shut=distance(f-44)<4;
        p.gasp=bunny;
        break;
    case Move::Drop:
        p.air=mix(3,0,clamp(f,0,9)*clamp(f,0,9),81);
        p.gasp=bunny && f<6;
        p.nod=pulse(f,12,6,2)-pulse(f,20,7,1);
        p.shut=p.grin=distance(f-12)<4;
        p.tail=pulse(f,9,5,2);
        p.leftEar=p.rightEar=pulse(f,10,6,2);
        break;
    case Move::Yawn:
        p.nod=mix(0,5,f-17,21)-pulse(f,18,7,1);
        p.shut=distance(f-17)<=6 || f>=31;
        p.gasp=distance(f-20)<9;
        break;
    case Move::Nap:
        p.nod=5;
        p.breath=pulse(f,90,76,1);
        p.shut=true;
        p.tail=pulse(f,107,9,1);
        break;
    case Move::Wake:
        p.nod=mix(5,0,f-5,19)-pulse(f,23,8,1);
        p.shut=f<7 || distance(f-19)<6;
        p.gasp=!bunny && distance(f-21)<7;
        p.leftEar=pulse(f,32,7,2); p.rightEar=pulse(f,35,7,2);
        break;
    default: break;
    }
    return p;
}

void clasp(Ink b, int x, int y) {
    b.rect(x-2,y-3,5,6,false);
    b.pixel(x-1,y-3); b.pixel(x+1,y-3);
    b.rect(x-1,y-2,3,1); b.rect(x-2,y-1,5,2);
    b.pixel(x-1,y,false); b.pixel(x+1,y,false);
    b.rect(x-1,y+1,3,1); b.pixel(x,y+2);
}

void bunnyClasp(Ink b, int x, int eye, int y, int d, int f) {
    // Flick off the near ear, bounce on the far ear, then catch in both paws.
    int u=-4,v=eye-6;
    if (f>39 && f<69) {
        u=mix(-4,4,f-39,30); v=y-19-arc(f-39,30,6);
    } else if (f>=69 && f<=77) {
        u=4;
    } else if (f>77 && f<101) {
        u=mix(4,0,f-77,24)+arc(f-77,24,3);
        v=mix(y-19,y-5,f-77,24);
    } else if (f>=101 && f<=128) {
        u=0; v=y-5-pulse(f,113,10,1)-mix(0,2,f-122,6);
    } else if (f>128 && f<167) {
        u=f<136 ? mix(0,6,f-128,8) : mix(6,-4,f-136,31);
        v=mix(y-7,y-19,f-128,39)-arc(f-128,39,9);
    }
    if (f>130 && f<157) {
        b.star(x-7*d,y-18-arc(f-130,27,6),1);
        b.star(x+7*d,y-17-arc(f-132,23,4),1);
    }
    clasp(b,x+u*d,v);
    if (f<=39 || (f>=69 && f<=77) || f>=167) {
        int ear=u>0 ? d : -d;
        b.line(x+4*ear,v+2,x+7*ear,v+3);
    }
}

void sealStar(Ink b, int x, int y, int tip, int d, int f) {
    if (f<=16 || f>=208) return;
    int u=x,v=tip-3;
    if (f>68 && f<105) {
        u=x-d*pulse(f,87,19,2);
        v=mix(y-20,y-18,f-68,37)-arc(f-68,37,6);
    } else if (f>119 && f<159) {
        u=x+d*(pulse(f,137,18,1)-mix(0,1,f-139,20));
        v=mix(y-20,y-18,f-119,40)-arc(f-119,40,6);
    } else if (f>=159 && f<=187) {
        u=x-d;
    } else if (f>187) {
        u=x+d*mix(-1,4,f-187,20);
        v=y-18-mix(0,8,f-187,17);
    }
    if (f<=131) {
        int r=clamp(mix(0,3,f-16,20),1,3);
        if (r<3) b.bubble(u,tip-r,r);
        else {
            b.rect(u-3,v-3,7,7,false);
            for (int k=-1;k<=1;k+=2) {
                b.rect(u-1,v+3*k,3,1);
                b.rect(u+3*k,v-1,1,3);
                b.pixel(u+2*k,v-2); b.pixel(u+2*k,v+2);
            }
            if (f>38) b.star(u,v,1);
            else b.pixel(u-d,v-1);
        }
    } else if (f<198) {
        // Leave the shared contact row so the nose stays visible under one foot.
        b.rect(u-3,v-3,7,f>=159 && f<=187 ? 6 : 7,false);
        b.rect(u,v-3,1,3); b.rect(u-3,v-1,7,1);
        b.rect(u-2,v,5,1); b.rect(u-1,v+1,3,1);
        for (int k=-1;k<=1;k+=2) {
            b.pixel(u+k,v+2);
            b.rect(u+2*k,v+2,1,2);
        }
    }
    if (distance(f-137)<9 || distance(f-198)<10) {
        b.star(x-7*d,v+1,1);
        b.star(x+7*d,v-1,1);
    }
}

void paddle(Ink b, int x, int y, int u, int v) {
    // A three-pixel-wide stroke with a white centre stays visible over the belly.
    for (int k=-1;k<=1;k+=2) {
        b.line(x+k,y,u+k,v);
        b.line(x,y+k,u,v+k);
    }
    b.line(x,y,u,v,false);
}

// Two more 17-column silhouettes. Keep the original motion vocabulary and
// wire roles so older panels still play a full visitor performance.
FriendBeat postBeat(Move move, int f, bool sheep) {
    FriendBeat p=friendBeat(move,f,sheep);
    switch (move) {
    case Move::Rest:
        p.shut=distance(f-(sheep ? 53 : 82))<=3;
        p.gaze=-pulse(f,sheep ? 86 : 49,23,1);
        p.gasp=!sheep && (distance(f-57)<4 || distance(f-72)<3);
        p.tail=pulse(f,sheep ? 32 : 36,11,2);
        break;
    case Move::Watch:
        p.shut=distance(f-(sheep ? 58 : 53))<=3;
        p.gasp=!sheep && distance(f-31)<4;
        break;
    case Move::Pat:
        p.shut=distance(f-7)<=5 || distance(f-29)<=7;
        p.wave=pulse(f,20,11,4)+pulse(f,34,11,5);
        p.gasp=distance(f-17)<=6 || (!sheep && distance(f-34)<5);
        break;
    case Move::Cheer:
        p={};
        if (sheep) {
            p.nod=-pulse(f,19,12,1)-pulse(f,64,8,1)+pulse(f,76,8,2)+pulse(f,103,7,2)+
                   pulse(f,134,8,1)+pulse(f,162,9,2)-pulse(f,175,7,1);
            p.air=arc(f-79,20,3);
            p.shut=distance(f-54)<4 || distance(f-81)<12 || distance(f-135)<4 || distance(f-189)<6;
            p.gaze=int((f>17 && f<65) || (f>94 && f<182));
            p.gasp=distance(f-64)<6 || distance(f-86)<7 || distance(f-134)<5;
            p.wave=pulse(f,77,42,5)+pulse(f,135,18,2)+pulse(f,173,26,4);
            p.tail=pulse(f,85,19,2);
        } else {
            p.nod=pulse(f,26,13,2)-pulse(f,57,18,1)+pulse(f,96,7,1)+pulse(f,118,9,2)+
                   pulse(f,155,7,2)+pulse(f,176,7,1)-pulse(f,187,8,1);
            p.air=arc(f-96,20,2);
            p.shut=distance(f-26)<4 || distance(f-74)<3 || distance(f-99)<5 ||
                   distance(f-155)<4 || distance(f-194)<5;
            p.gaze=int(f>78 && f<133)-pulse(f,145,9,1);
            p.gasp=distance(f-43)<4 || distance(f-111)<10 || distance(f-159)<5 || distance(f-184)<7;
            p.cup=mix(0,3,f-13,15)-mix(0,3,f-101,9);
            p.wave=pulse(f,108,9,7)+pulse(f,122,10,5);
            p.tail=pulse(f,36,12,1)+pulse(f,99,7,2)+pulse(f,123,12,2);
        }
        break;
    case Move::Grab:
        p.shut=distance(f-(sheep ? 47 : 29))<4;
        p.wave=sheep ? 1 : 3+pulse(f%24,12,12,3);
        p.gasp=true;
        break;
    case Move::Lift:
    case Move::Drop: {
        int rise=move==Move::Lift ? f : 11-f;
        p.wave=mix(0,sheep ? 1 : 3,rise-1,9);
        p.gasp=rise>=6;
        break;
    }
    case Move::Wake:
        p.wave=sheep ? 0 : pulse(f,24,14,5);
        break;
    default: break;
    }
    return p;
}

void envelope(Ink b, int x, int y, int w) {
    b.box(x-w,y-2,w*2+1,5);
    b.line(x-w,y-2,x,y);
    b.line(x+w,y-2,x,y);
    b.pixel(x,y+1);
}

void glider(Ink b, int x, int y, int d) {
    b.rect(x-3,y-2,7,4,false);
    b.line(x-3*d,y,x+3*d,y-2);
    b.line(x-3*d,y,x+2*d,y);
    b.line(x+d,y-1,x+3*d,y-2);
    b.line(x+2*d,y-1,x+2*d,y);
    b.line(x-d,y+1,x+d,y+1);
    b.pixel(x-d,y+2);
}

void postTrick(Ink b, bool sheep, int x, int y, int base, int eye, int d, int f) {
    if (sheep) {
        // A tuft brushes the cheek, becomes a letter and lands on the curl.
        if (f<12 || f>=191) return;
        int u=5, v=eye-9;
        if (f<87) {
            u=mix(3,6,f-12,11)-mix(0,2,f-42,33)+mix(0,2,f-77,9);
            v=mix(y-24,y-10,f-19,34)-mix(0,8,f-77,10);
            b.bubble(x+u*d,v,1+int(f>=17 && f<84));
            if (f>=23 && f<81) b.pixel(x+(u-2)*d,v-1);
            return;
        }
        if (f<131) v=mix(y-18,y-22,f-87,44)-arc(f-87,44,6);
        if (f>=168) v=eye-9-mix(0,4,f-168,18);
        if (f<182) envelope(b,x+u*d,v,f<94 || f>174 ? 2:3);
        if (distance(f-94)<6 || distance(f-182)<9) b.star(x+d,v,1);
    } else {
        // Both wings press the envelope flat before the front crease opens.
        if (f<25 || f>=199) return;
        int u=0, v=base-4-mix(0,1,f-26,16);
        if (f<77) {
            envelope(b,x,v,f<35 || f>=62 ? 2:3);
            return;
        }
        if (f<153) {
            u=mix(0,5,f-84,24)-mix(0,5,f-117,34);
            v=mix(base-5,y-26,f-99,34)+mix(0,2,f-135,18);
        } else {
            u=mix(0,4,f-175,19);
            v=eye-11-mix(0,3,f-175,17);
        }
        if (f<190) glider(b,x+u*d,v,d);
        if (distance(f-90)<4 || distance(f-190)<9) b.star(x-5*d,v,1);
    }
}

void postPose(Ink b, const Actor &a, bool sheep) {
    const int x=a.x, y=a.y, f=a.frame, d=(a.look & Left) ? -1 : 1;
    const FriendBeat p=postBeat(a.move,f,sheep);
    const int base=y-p.air, e=base-13+p.nod-p.breath;
    for (int k=-1;k<=1;k+=2) {
        const int ankle=x+k*(3-int(p.air>0));
        b.rect(ankle-1,base-1,3,2);
        if (!sheep) b.pixel(ankle+2*d,base);
        b.line(x+3*k,base-2,x+5*k,base-4);
        b.line(x+5*k,base-4,x+4*k,e+4);
    }
    b.rect(x-3,base-2,7,1);
    if (sheep) {
        b.line(x-4*d,e+5,x+2*d,base-3);
        b.box(x+2*d-2,base-5,5,4);
        b.pixel(x+2*d,base-4);
        b.bubble(x-6*d,base-4-p.tail,2);
    } else {
        b.line(x-3*d,base-2,x-8*d,base-5-p.tail);
        b.line(x-8*d,base-5-p.tail,x-4*d,base-4-p.tail);
        b.line(x-4*d,base-4,x-8*d,base-8-p.tail);
        b.rect(x-4,base-6,9,1);
        b.box(x-1,base-7,3,3);
    }
    for (int k=-1;k<=1;k+=2) {
        int u=x+(sheep ? 5 : 6-p.cup+int(p.wave>2))*k;
        int v=base-4-p.wave+(k==d && p.wave ? 1 : 0);
        if (sheep) {
            b.line(x+3*k,base-6,u,v);
            b.box(u-1,v-1,3,3);
        } else {
            paddle(b,x+4*k,base-7,u,v);
            b.pixel(u,v+1);
        }
    }
    // The head settles over the satchel in sleep. Keep the feet anchored.
    for (int j=-4;j<=4;++j) {
        int w=distance(j)==4 ? 4 : distance(j)==3 ? 5 : 6;
        b.rect(x-w,e+j,2*w+1,1);
        if (j<4) b.rect(x-w+1,e+j,2*w-1,1,false);
    }
    if (sheep) {
        for (int k=-1;k<=1;k+=2) {
            int u=x+k*6;
            b.bubble(u,e-4,2);
            b.bubble(x+3*k,e-5,2);
            b.rect(u-1,e-4,3,1,false);
            b.pixel(u,e-4);
            b.pixel(u+k,e-3);
            b.pixel(x+5*k,e+1);
        }
        b.bubble(x,e-6,2);
        b.rect(x-3,e-6,7,2,false);
        b.pixel(x-1,e-4); b.pixel(x,e-4);
    } else {
        // Winged badge, tilted visor and a long split tail.
        b.rect(x-5,e-8,11,5);
        b.rect(x-3,e-9,7,1);
        b.rect(x-6,e-7,13,3);
        b.line(x-6*d,e-4,x+8*d,e-5);
        b.line(x-5*d,e-4,x+7*d,e-4);
        b.line(x-4*d,e-7,x-d,e-6,false);
        b.line(x-d,e-6,x+2*d,e-8,false);
        b.rect(x+3*d-1,e-6,3,1,false);
    }
    for (int k=-1;k<=1;k+=2) {
        int u=x+3*k;
        if (p.shut) {
            b.rect(u-1,e-1,3,1);
            b.pixel(u+k,e-2);
        } else {
            u+=int(p.gaze*d==k)*k;
            b.rect(u-(k<0),e-2,2,3);
            b.pixel(u-(k<0)+int(d<0),e-2,false);
        }
    }
    if (sheep) {
        b.pixel(x,e+1);
        b.pixel(x-1,e+2); b.pixel(x+1,e+2);
        if (p.gasp || (p.grin && p.shut)) b.pixel(x,e+3);
    } else {
        b.rect(x-1,e+1,3,1);
        b.rect(x-1,e,3,1);
        b.pixel(x,e+2);
        if (p.gasp) b.pixel(x,e+1,false);
    }
    if (a.move==Move::Cheer) postTrick(b,sheep,x,y,base,e,d,f);
    if (a.move==Move::Nap || (a.move==Move::Yawn && f>=42) ||
        (a.move==Move::Wake && f<5)) {
        sleeping(b,x+d*5,y-24,a.move==Move::Nap ? f : 0);
    }
}

// The custom portrait fits inside the same 17-column reservation. Keep the
// feet planted during a nod, raise the whole silhouette only for a jump or
// a pickup, and leave facial features entirely to the artist.
void portraitPose(Ink b, const Actor &a, const Portrait &picture) {
    int duration=180;
    switch (a.move) {
    case Move::Pat: duration=60; break;
    case Move::Cheer: duration=216; break;
    case Move::Lift: duration=12; break;
    case Move::Grab: case Move::Watch: duration=72; break;
    case Move::Drop: duration=36; break;
    case Move::Yawn: case Move::Wake: duration=48; break;
    default: break;
    }
    const int d=(a.look & Left) ? -1:1;
    const int x=a.x, f=a.duration>1 ? int(a.frame)*(duration-1)/(a.duration-1) : 0;
    const FriendBeat p=friendBeat(a.move,f,true);
    const int base=a.y-p.air;
    const int top=base-19+clamp(p.nod,-1,4)-p.breath;
    for (int r=0; r<20; ++r) {
        // Coalesce nearby rows on compression, duplicate on extension,
        // so that even a one-pixel contour stays connected.
        int y=mix(top,base,r,19);
        int next=mix(top,base,r+1,19);
        for (int c=0; c<16; ++c) {
            if (!(picture.rows[2*r+c/8] & (128u>>(c%8)))) continue;
            int column=x-8+(d>0 ? c:15-c);
            b.pixel(column,y);
            if (next>y+1) b.pixel(column,y+1);
        }
    }
    if (a.move==Move::Pat && f>=6 && f<38) {
        b.star(x+4*d,top-3-arc(f-6,32,2),1);
    } else if (a.move==Move::Cheer) {
        // A pair of sparks lifts off before the bounce and rejoins on landing.
        for (int k=-1; k<=1; k+=2) {
            const int age=f-(k<0 ? 33:47);
            if (age>=0 && age<121)
                b.star(x+d*k*(3+arc(age,120,3)),clamp(top-3-arc(age,120,2),2,27),1);
        }
    } else if (a.move==Move::Grab || a.move==Move::Lift) {
        const int grip=top-2;
        b.line(x-2,grip,x,grip-2);
        b.line(x,grip-2,x+2,grip);
    } else if (a.move==Move::Nap || (a.move==Move::Yawn && f>=42) ||
               (a.move==Move::Wake && f<5)) {
        sleeping(b,x+4*d,top-6,a.move==Move::Nap ? f:0);
    }
}

void friendPose(Ink b, const Actor &a) {
    const bool bunny=a.role==Role::Bunny;
    if ((bunny && a.id==252) || (a.role==Role::Seal && a.id==253)) {
        postPose(b,a,bunny);
        return;
    }
    const int x=a.x, y=a.y, f=a.frame, d=(a.look & Left) ? -1 : 1;
    const FriendBeat p=friendBeat(a.move,f,bunny);
    const int base=y-p.air, e=base-(bunny ? 13 : 12)+p.nod;
    const int nose=e+1-p.nose;
    const int trick=a.move==Move::Cheer ? f : 0;
    const int crown=e-6-p.breath;
    // The belly stays planted while the head turns and the paws swing.
    b.rect(x-3,base,7,1);
    for (int k=-1;k<=1;k+=2) {
        int side=x+(bunny ? 6 : 5)*k;
        b.line(x+4*k,e+5,side,base-3);
        b.line(side,base-3,x+3*k,base);
    }
    if (!bunny) {
        // Split the tail behind the near flipper. The upper lobe trails a beat.
        b.line(x-4*d,base-2,x-8*d,base-3-int(p.tail>0));
        b.pixel(x-8*d,base-4-int(p.tail>0));
        b.pixel(x-7*d,base-4-int(p.tail>0));
        b.line(x-5*d,base-3,x-6*d,base-6-p.tail/2);
        b.pixel(x-7*d,base-6-p.tail/2);
        for (int k=-1;k<=1;k+=2) {
            int u=x+(p.air ? 2 : 4-mix(0,3,p.clap,4))*k;
            int v=base-2-p.clap/2-(k==d?p.wave:0)+int(p.air>1);
            paddle(b,x+(2+p.clap/2)*k,e+5,u,v);
        }
    }
    // A long hanging ear and a short wet forelock have different silhouettes.
    const int w=bunny ? 5 : 7;
    b.rect(x-3,crown,7,1);
    b.rect(x-3,e+5,7,1);
    for (int k=-1;k<=1;k+=2) {
        b.line(x+3*k,crown,x+w*k,e-3);
        b.rect(x+w*k,e-3,1,6);
        b.line(x+w*k,e+2,x+3*k,e+5);
        if (bunny) {
            int tip=clamp(e+(k==d ? 6-p.rightEar : 8-p.leftEar),e+3,base-2);
            b.line(x+4*k,crown+1,x+7*k,e-3);
            b.rect(x+7*k,e-3,1,2);
            b.rect(x+8*k,e-1,1,tip-e+1);
            b.line(x+5*k,e+2,x+6*k,tip-1);
            b.rect(x+6*k-(k<0),tip,2,1);
        } else {
            b.line(x+4*k,e+2,x+8*k,e+1);
            b.line(x+4*k,e+3,x+8*k,e+4);
        }
        int u=x+(bunny ? 2 : 3)*k+(p.gaze*d==-k ? -k : 0);
        if (p.shut || (!bunny && k==d && a.move==Move::Pat && f>=24 && f<39)) {
            b.rect(u-1,e-1,3,1);
            b.pixel(u+k,e+(p.grin ? 0 : -2));
        } else {
            b.rect(u-(k<0),e-2,2,3);
            b.pixel(u-int(k<0)+int(d<0),e-2,false);
        }
    }
    if (!bunny) {
        b.line(x-3*d,crown,x-4*d,crown-2);
        b.line(x-4*d,crown-2,x-2*d,crown-1);
        b.line(x-2*d,crown-1,x,crown-3);
        b.line(x,crown-3,x+2*d,crown-3);
        b.pixel(x+d,crown-2);
        b.rect(x-1,nose,3,1);
    }
    b.pixel(x,nose);
    if (p.gasp) {
        b.pixel(x,nose+1);
        b.rect(x-1,nose+2,3,1);
        if (p.nose>=3) b.box(x-1,nose+2,3,3);
    } else if (bunny) {
        b.pixel(x-1,nose+1); b.pixel(x+1,nose+1);
    } else {
        b.pixel(x,nose+1);
        b.pixel(x-1,nose+2); b.pixel(x+1,nose+2);
    }
    if (bunny) {
        for (int k=-1;k<=1;k+=2) {
            int rub=k==-d ? p.wave : 0;
            int hand=x+(2+(p.cup>1 || rub>2))*k;
            int h=base-2-rub-p.cup/2;
            b.line(x+3*k,base-5,hand,h);
            b.box(hand-1,h-1,3,3);
        }
        bunnyClasp(b,x,e-p.breath,y,d,trick);
    } else {
        sealStar(b,x,y,nose,d,trick);
        if (a.move==Move::Pat && f>=14 && f<=43) {
            int u=x+5*d,v=y-17-mix(0,9,f-14,29);
            b.rect(u-2,v-1,5,2); b.pixel(u,v-1,false);
            b.rect(u-1,v+1,3,1); b.pixel(u,v+2);
        }
    }
    if (a.move==Move::Nap || (a.move==Move::Yawn && f>=42) ||
        (a.move==Move::Wake && f<5)) {
        sleeping(b,x+d*5,y-22,a.move==Move::Nap ? f : 0);
    }
}
