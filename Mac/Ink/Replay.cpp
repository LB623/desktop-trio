// Replay the editor's baked paths at their original 4x grid, then reproduce
// ink.render's BOX, nearest samples and coverage. Only signed banks contain
// pictures. User .trio files always take the separate PNG path.
#include "include/core/SkCanvas.h"
#include "include/core/SkPicture.h"
#include "include/core/SkSurface.h"
#include <algorithm>
#include <arm_neon.h>
#include <vector>
#include <zlib.h>
#include <cstring>
#include <cstdint>

namespace {
using Byte = uint8_t;
using Color = uint32_t;

// Row then column rounding is significant even when both filters are BOX.
// Keep four 16-bit sums in a word. The largest sum is 4*255+2 per lane.
constexpr uint64_t mask = 0x00ff00ff00ff00ffULL;
inline uint64_t wide(Color v) {
    return (v | (uint64_t(v)<<24)) & mask;
}
inline uint64_t half(uint64_t a,uint64_t b) {
    return ((a+b+0x0001000100010001ULL)>>1)&mask;
}
inline uint64_t quarter(uint64_t s) {
    return ((s+0x0002000200020002ULL)>>2)&mask;
}
inline Color narrow(uint64_t v) {
    return Color((v&0xff00ff)|((v>>24)&0xff00ff00));
}

struct Tables {
    Byte unpremul[256][256],sample[256][256],coverage[256];
    Byte a[256][256],b[256][256];
    Tables(){
        std::vector<Color> src(65536),dst(65536);
        for (int i=0;i<256;++i) {
            int alpha=i;
            if (i>115 && i<255) alpha=std::min(255,int(1.52*i-68));
            if (alpha<112) alpha=int(alpha*0.82);
            coverage[i]=Byte(alpha);
            for (int j=0;j<256;++j) {
                src[256*i+j]=Color(i)<<24 | Color(std::min(i,j));
                unpremul[i][j]=i ? std::min(255,255*j/i):j;
                a[i][j]=Byte(i+0.71f*(j-i));
                b[i][j]=Byte(i+0.42f*(j-i));
            }
        }
        const auto info=SkImageInfo::Make(256,256,kRGBA_8888_SkColorType,kPremul_SkAlphaType);
        SkPixmap pm(info,src.data(),1024);
        if (!pm.readPixels(info.makeAlphaType(kUnpremul_SkAlphaType),dst.data(),1024)) std::abort();
        for (int i=0;i<256;++i)
            for (int j=0;j<256;++j) sample[i][j]=Byte(dst[256*i+j]);
    }
    inline Color blend(Color rough, Color pixel,Color fine,bool guest) const {
        int r=rough>>24,p=pixel>>24,f=fine>>24;
        Color alpha=coverage[b[a[r][p]][f]];
        if ((guest && !alpha) || !(r|p|f)) return 0x00040404;
        Color v=alpha<<24;
        for (int i=0;i<24;i+=8) {
            Byte x=unpremul[r][Byte(rough>>i)], y=sample[p][Byte(pixel>>i)], z=unpremul[f][Byte(fine>>i)];
            v|=Color((b[a[x][y]][z]&248)+4)<<i;
        }
        if (kN32_SkColorType==kBGRA_8888_SkColorType)
            v=(v&0xff00ff00u)|((v&255u)<<16)|((v>>16)&255u);
        return v;
    }
};

void filter(const Color *src,int stride,int x,int y,int w,int h,bool guest,Color *out) {
    static const Tables t;
    for (int j=y&~1;j<y+h;j+=2) {
        const Color *row=src+2*j*stride;
        for (int i=x&~1;i<x+w;i+=2) {
            const Color *s=row+2*i;
            // Interior pixels and clear gutters usually fill the entire
            // 4x4 sample with one colour. BOX and nearest then agree exactly.
            if (j>=y && j+1<y+h && i>=x && i+1<x+w) {
                const uint32x4_t top=vld1q_u32(s);
                const uint32x4_t tail=vld1q_u32(s+stride*3);
                const auto rowDiff=vorrq_u32(veorq_u32(top,vld1q_u32(s+stride)),
                                             veorq_u32(tail,vld1q_u32(s+stride*2)));
                const auto diff=vorrq_u32(rowDiff,veorq_u32(tail,top));
                const auto mixed=vorrq_u32(diff,veorq_u32(top,vdupq_laneq_u32(top,0)));
                if (vmaxvq_u32(mixed)==0) {
                    const Color pixel=t.blend(*s,*s,*s,guest);
                    Color *d=out+(j-y)*w+i-x;
                    d[0]=d[1]=d[w]=d[w+1]=pixel;
                    continue;
                }
            }
            uint64_t pairs[4][2],sum=0;
            for (int k=0;k<4;++k) {
                const Color *p=s+k*stride;
                const auto a=wide(p[0]),b=wide(p[1]),c=wide(p[2]),d=wide(p[3]);
                pairs[k][0]=half(a,b);
                pairs[k][1]=half(c,d);
                sum+=quarter(a+b+c+d);
            }
            Color rough=narrow(quarter(sum)),center=s[2*stride+2];
            for (int dy=0;dy<2;++dy) {
                if (j+dy<y || j+dy>=y+h) continue;
                for (int dx=0;dx<2;++dx) {
                    if (i+dx<x || i+dx>=x+w) continue;
                    Color fine=narrow(half(pairs[dy*2][dx],pairs[dy*2+1][dx]));
                    out[(j+dy-y)*w+i+dx-x]=t.blend(rough,center,fine,guest);
                }
            }
        }
    }
}
}

extern "C" bool TrioRaster(const void *data,size_t length,int width,int height,
                           int x,int y,int w,int h,bool guest,Color *out) {
    if (!data || !out || !length || length>2097152 || width<2 || height<2 ||
        width>1024 || height>512 || (width&1) || (height&1) ||
        x<0 || y<0 || w<1 || h<1 || x>width-w || y>height-h) return false;
    auto picture=SkPicture::MakeFromData(data,length);
    if (!picture) return false;
    auto surface=SkSurfaces::Raster(SkImageInfo::MakeN32Premul(width*2,height*2));
    if (!surface) return false;
    // SkSurfaces::Raster zero-initializes its allocated pixel memory.
    auto canvas=surface->getCanvas();
    picture->playback(canvas);
    SkPixmap buf;
    if (!surface->peekPixels(&buf)) return false;
    filter(buf.addr32(),int(buf.rowBytes()/4),x,y,w,h,guest,out);
    return true;
}

namespace {
uint32_t word(const Byte *src){
    uint32_t v;
    std::memcpy(&v,src,sizeof(v));
    return v;
}
uint16_t small(const Byte *src){
    uint16_t v;
    std::memcpy(&v,src,sizeof(v));
    return v;
}
}

// v7: little-endian total length, record CRC, SKP length + guest bit,
// uncropped grid and crop origin (four u16), picture, sparse pixel repairs.
// A zero SKP length denotes a literal tile, for composited artwork only.
extern "C" bool TrioReplay(const Byte *record,size_t available,uint32_t id,
                           int w,int h,Color *out) {
    if (!out || !record || available<20 || w<1 || h<1 || w>640 || h>420) return false;
    const auto length=word(record);
    if (length<20 || length>available || length>2097152) return false;
    const auto seed=(id*2654435761u)^(uint32_t(w)<<16)^uint32_t(h);
    if (crc32(seed,record+8,length-8)!=word(record+4)) return false;
    const auto flags=word(record+8);
    const auto size=flags&0x3fffffffu;
    if (!flags) {
        if (length!=20+4u*w*h) return false;
        std::memcpy(out,record+20,length-20);
        return true;
    }
    if (!size || size>length-20 || (length-20-size)%8) return false;
    if (!TrioRaster(record+20,size,small(record+12),small(record+14),
                    small(record+16),small(record+18),w,h,flags>>31,out)) return false;
    if (flags&0x40000000u) {
        for (int i=0;i<w*h;++i) if (!(out[i]>>24)) out[i]=0;
    }
    for (uint32_t i=20+size;i<length;i+=8) {
        uint32_t pos=word(record+i);
        if (pos>=unsigned(w*h)) return false;
        out[pos]=word(record+i+4);
    }
    return true;
}
