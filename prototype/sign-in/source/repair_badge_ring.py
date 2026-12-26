# Repairs logo.png: its cut-out sliced the outer gold ring off at the top left. Redraws that ring all the way round, lit like the inner one.
from PIL import Image
import numpy as np
K=2.4;N=1008
a=Image.open('/home/user/cricket-dev/logo.png').convert('RGBA')
A=np.array(a).astype(float)
def smp(x,y):
  x=np.clip(x,0,418.99);y=np.clip(y,0,418.99);i=x.astype(int);j=y.astype(int);f=(x-i)[...,None];g=(y-j)[...,None]
  return (A[j,i]*(1-f)+A[j,i+1]*f)*(1-g)+(A[j+1,i]*(1-f)+A[j+1,i+1]*f)*g
th=np.radians(np.arange(0,360,1.));c0=209.5
def peak(r0,r1):
  r=np.arange(r0,r1,.25);P=smp(c0+r[None]*np.cos(th[:,None]),c0+r[None]*np.sin(th[:,None]))
  v=P[...,0]*(P[...,3]>200);k=v.argmax(1);return r[k],v.max(1),P[np.arange(360),k,:3]
ri,vi,ci=peak(189,200);ro,vo,co=peak(202,212)
def fit(r,m):
  M=np.c_[np.ones(m.sum()),np.cos(th[m]),np.sin(th[m])];return np.linalg.lstsq(M,r[m],rcond=None)[0]
deg=np.arange(360);good=(vo>105)&~((deg>205)&(deg<292));
for _ in range(4):
  f=fit(ro,good);e=np.abs(ro-(f[0]+f[1]*np.cos(th)+f[2]*np.sin(th)));good&=e<1.2
gi=np.ones(360,bool);fi=fit(ri,gi);print('outer',f,'inner',fi,'good',good.sum(),'missing',deg[vo<105][[0,-1]])
sm=lambda c:np.real(np.fft.ifft(np.fft.fft(c,axis=0)*np.exp(-(np.fft.fftfreq(360)*360/7.)**2)[:,None],axis=0))
col=sm(ci)  # smooth light round the ring, from the unbroken inner ring
k=np.median((co[good]/np.maximum(ci[good],1)),0);col=np.clip(col*np.clip(k,.8,1.05),0,255)
yy,xx=np.mgrid[0:N,0:N];cx,cy=c0+f[1],c0+f[2];R=f[0]
s=(R+2.2)*2/N;X=cx+(xx+.5-N/2)*s;Y=cy+(yy+.5-N/2)*s;r=np.hypot(X-cx,Y-cy);t=np.arctan2(Y-cy,X-cx)
im=np.array(a.resize((420*4,420*4),Image.LANCZOS)).astype(float);u=np.clip(((X+.5)*4-.5),0,1678);v=np.clip(((Y+.5)*4-.5),0,1678)
i=u.astype(int);j=v.astype(int);p=(u-i)[...,None];q=(v-j)[...,None];img=((im[j,i]*(1-p)+im[j,i+1]*p)*(1-q)+(im[j+1,i]*(1-p)+im[j+1,i+1]*p)*q)[...,:3]
# dark band under the ring, taken just inside it at the same angle
rb=R-6.2;bnd=smp(cx+rb*np.cos(t),cy+rb*np.sin(t))[...,:3]*.72
w=np.clip((r-(R-4.6))/1.6,0,1)[...,None];img=img*(1-w)+bnd*w
d=np.degrees(t)%360;i0=d.astype(int)%360;fr=(d-np.floor(d))[...,None];g=col[i0]*(1-fr)+col[(i0+1)%360]*fr
aa=.35;m=np.clip((1.55-np.abs(r-R))/aa/2+.5,0,1)[...,None];bev=np.clip(1.12-.32*np.abs(r-R+.35)/1.5,.7,1.12)[...,None]
img=img*(1-m)+np.clip(g*bev,0,255)*m
al=np.clip((R+2.0-r)/aa/2+.5,0,1)*255
o=Image.fromarray(np.dstack([np.clip(img,0,255),al]).round().astype(np.uint8),'RGBA')
o.resize((840,840),Image.LANCZOS).save('site/badge.webp',quality=90,method=6);o.save('/tmp/badge.png')
z=Image.new('RGB',(1700,850),(20,44,84));b=o.resize((840,840));z.paste(b,(0,5),b);c=o.crop((40,40,460,460)).resize((840,840));z.paste(c,(855,5),c);z.save('/tmp/ring.png')
