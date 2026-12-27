# Cuts Ahsan's own ball out of two of Ahsan's photos (27 Dec 2026) and makes signin-ball.webp: two views side by side, 360 px each, clear background.
# The maker's gold lettering is painted out, because the pages must not look endorsed by the maker. Usage: own_ball.py <seam photo.png> <side photo.png> <out.webp>
import cv2,numpy as np,sys
from PIL import Image
S=480   # working half size
B=[((1255,1883,682),[[(560,190),(960,190),(960,480),(560,480)] ,[(0,520),(150,520),(150,960),(0,960)]]),
   ((1069,1678,541),[[(0,40),(385,0),(385,130),(250,360),(110,520),(0,560)]])]
res=[]
for f,((cx,cy,r),pol) in zip(sys.argv[1:3],B):
    n=2*S;g=np.linspace(-1,1,n,dtype=np.float32);X,Y=np.meshgrid(g,g);im=np.asarray(Image.open(f).convert('RGB'))
    k=r/S;im=cv2.GaussianBlur(im,(0,0),max(.01,k*.45)) if k>1 else im
    a=cv2.remap(im,cx+X*r,cy+Y*r,cv2.INTER_CUBIC)
    q=np.maximum(np.hypot(X,Y)/.985,1);a=cv2.remap(a,((X/q+1)*(n-1)/2).astype(np.float32),((Y/q+1)*(n-1)/2).astype(np.float32),cv2.INTER_LINEAR)   # leather carried on past the edge, so no carpet creeps in
    z=np.zeros((n,n),np.uint8)
    for p in pol:cv2.fillPoly(z,[np.array(p,np.int32)],255)
    F=cv2.GaussianBlur(a,(0,0),1).astype(np.float32);base=cv2.medianBlur(a,75).astype(np.float32)
    m=((F[...,1]-base[...,1]>9)&(F[...,1]-F[...,2]>-4)&(z>0)).astype(np.uint8)*255     # gold: more green than the leather round it
    m=cv2.dilate(cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13)))
    p=cv2.inpaint(a,m,7,cv2.INPAINT_TELEA);p=np.where(m[...,None]>0,cv2.GaussianBlur(p,(0,0),3),p).astype(np.float32)
    p+=np.random.default_rng(3).normal(0,2.2,(n,n,1))*(m[...,None]>0)
    w=cv2.GaussianBlur(m,(0,0),1.5)[...,None]/255.;a=a*(1-w)+p*w
    if len(sys.argv)>4:Image.fromarray(np.hstack([a.clip(0,255).astype(np.uint8),np.dstack([m]*3)])).save(f'/tmp/m{len(res)}.png')
    R=np.hypot(X,Y);a=(a/255).clip(0,1)
    a=a*(1-.35*np.clip((R-.82)/.18,0,1)**2)[...,None]          # edge turns away from the light, and hides the carpet's glow
    al=np.clip((1-R)*S/1.6,0,1)
    o=(np.dstack([a,al])*255).clip(0,255).astype(np.uint8);res.append(np.asarray(Image.fromarray(o).resize((360,360),Image.LANCZOS)))
o=Image.fromarray(np.hstack(res));o.save(sys.argv[3],quality=88,method=6)
