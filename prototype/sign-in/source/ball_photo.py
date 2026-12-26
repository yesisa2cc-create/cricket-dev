# Cuts two real balls out of Ryan Dickey's photo (flickr.com/photos/meesterdickey/432953804, CC BY 2.0) and makes site/ball.webp (two side by side).
import cv2,numpy as np,sys
P='/home/user/oi/im/bc47ba8b03231c56.jpg'
im=cv2.imread(P)
E=[(178.3,393.8,164.5,166.5,0),(700.5,302.0,140.5,139.5,0)]   # cx,cy,rx,ry
S=400;out=[]
for k,(cx,cy,rx,ry,_) in enumerate(E):
    n=S*2;g=np.linspace(-1.03,1.03,n,dtype=np.float32);X,Y=np.meshgrid(g,g)
    a=cv2.remap(im,cx+X*rx,cy+Y*ry,cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE)
    out.append((a,X,Y))
if len(sys.argv)>1:
    v=[]
    for a,X,Y in out:
        b=a.copy();cv2.circle(b,(S,S),int(S/1.03),(0,255,0),1);v.append(b)
    cv2.imwrite('/tmp/fit.png',np.hstack(v))
def poly(n,p):
    m=np.zeros((n,n),np.uint8);cv2.fillPoly(m,[np.array(p,np.int32)],255);return m
n=S*2;M=[poly(n,[(60,590),(130,612),(200,650),(270,705),(318,750),(345,800),(0,800),(0,570)]),poly(n,[(0,540),(40,590),(75,640),(95,680),(120,720),(150,770),(190,800),(0,800)])|poly(n,[(660,640),(700,600),(735,555),(760,580),(720,660),(670,690)])]
res=[]
for (a,X,Y),m in zip(out,M):
    # the slivers hidden behind other balls: plain leather carried on from beside them, with a little grain
    f=cv2.inpaint(a,m,9,cv2.INPAINT_TELEA);f=np.where((cv2.GaussianBlur(m,(0,0),4)>8)[...,None],cv2.GaussianBlur(f,(0,0),5),f).astype(np.float32)
    w=cv2.GaussianBlur(m,(0,0),5)[...,None]/255.;a=a*(1-w)+(f+np.random.default_rng(3).normal(0,3,(n,n,1)))*w
    b,g,r=[a[...,i]/255. for i in range(3)]
    # the camera turned the leather pink: bring blue back to where green is, then deepen to a match-ball red
    b=g+(b-g)*.30;l=(r+g+b)/3;r,g,b=[l+(c-l)*.90 for c in(r,g,b)]
    a=np.dstack([b*.92,g*.95+.004,r*.86]);a=np.clip(a,0,1)**1.10
    R=np.sqrt(X*X+Y*Y);al=np.clip((1.0-R)*S/1.03/1.6+.2,0,1)
    a=a*(1-.35*np.clip((R-.82)/.18,0,1)**2)[...,None]          # edge turns away from the light
    o=np.dstack([a*255,al*255]).clip(0,255).astype(np.uint8);res.append(cv2.resize(o,(360,360),interpolation=cv2.INTER_AREA))
from PIL import Image
o=np.hstack(res)[...,[2,1,0,3]];Image.fromarray(o).save('site/ball.webp',quality=88,method=6)
import os;print(os.path.getsize('site/ball.webp'))
z=Image.new('RGB',(1440,720),(52,74,40));q=Image.fromarray(o).resize((1440,720),1);z.paste(q,(0,0),q);z.save('/tmp/bp.png')
