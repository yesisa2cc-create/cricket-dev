import bpy,sys,math,numpy as np
from mathutils import Vector,Euler,Matrix
mode=sys.argv[1];pct=int(sys.argv[2]);spp=int(sys.argv[3]);out=sys.argv[4]
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=spp;S.cycles.use_denoising=True;S.cycles.max_bounces=5;S.render.threads_mode='AUTO'
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.render.resolution_percentage=pct;S.render.image_settings.file_format='PNG'
rng=np.random.default_rng(4);U=10.0 # 1 unit = 10 cm
def link(o):S.collection.objects.link(o);return o
def mat(n):
  m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED');return m,t,b
def emi(n,c,s):
  m,t,b=mat(n);b.inputs['Base Color'].default_value=(0,0,0,1);b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=s;return m
def mesh(n,v,f,m):
  d=bpy.data.meshes.new(n);d.from_pydata([tuple(map(float,x)) for x in v],[],[tuple(map(int,x)) for x in f]);d.update();o=link(bpy.data.objects.new(n,d));d.materials.append(m);return o
def box(n,x0,x1,y0,y1,z0,z1,m):
  v=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)];return mesh(n,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(1,5,7,3),(0,2,6,4)],m)
R=.36
# ---- ball
def ball():
  bpy.ops.mesh.primitive_uv_sphere_add(segments=256,ring_count=256,radius=R);o=bpy.context.object;me=o.data
  n=len(me.vertices);c=np.empty(n*3);me.vertices.foreach_get('co',c);c=c.reshape(-1,3);la=c[:,2]/R
  ridge=.018*np.exp(-(la/.085)**4)-.012*np.exp(-(la/.007)**2)
  c*=(1+ridge)[:,None];me.vertices.foreach_set('co',c.ravel());me.update()
  for p in me.polygons:p.use_smooth=True
  m,t,b=mat('leather');N=t.nodes;L=t.links.new
  tc=N.new('ShaderNodeTexCoord');sep=N.new('ShaderNodeSeparateXYZ');L(tc.outputs['Object'],sep.inputs[0])
  n1=N.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=7;n1.inputs['Detail'].default_value=6;L(tc.outputs['Object'],n1.inputs['Vector'])
  cr=N.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.3;cr.color_ramp.elements[0].color=(.17,.004,.006,1);cr.color_ramp.elements[1].position=.75;cr.color_ramp.elements[1].color=(.36,.012,.012,1);L(n1.outputs['Fac'],cr.inputs['Fac'])
  # stamp on the +Z cheek, in gold foil
  mp=N.new('ShaderNodeMapping');mp.vector_type='POINT';k=1/.38;mp.inputs['Scale'].default_value=(k,k,k);mp.inputs['Location'].default_value=(.5,.5,0);L(tc.outputs['Object'],mp.inputs['Vector'])
  im=N.new('ShaderNodeTexImage');im.image=bpy.data.images.load('/home/user/r3d/mark.png');im.image.colorspace_settings.name='Non-Color';im.extension='CLIP';L(mp.outputs[0],im.inputs['Vector'])
  gt=N.new('ShaderNodeMath');gt.operation='GREATER_THAN';gt.inputs[1].default_value=0;L(sep.outputs['Z'],gt.inputs[0])
  sm=N.new('ShaderNodeMath');sm.operation='MULTIPLY';L(im.outputs['Color'],sm.inputs[0]);L(gt.outputs[0],sm.inputs[1])
  mx=N.new('ShaderNodeMix');mx.data_type='RGBA';L(sm.outputs[0],mx.inputs[0]);L(cr.outputs[0],mx.inputs[6]);mx.inputs[7].default_value=(.85,.55,.2,1);L(mx.outputs[2],b.inputs['Base Color']);L(sm.outputs[0],b.inputs['Metallic'])
  n2=N.new('ShaderNodeTexVoronoi');n2.inputs['Scale'].default_value=95;L(tc.outputs['Object'],n2.inputs['Vector'])
  n3=N.new('ShaderNodeTexNoise');n3.inputs['Scale'].default_value=22;n3.inputs['Detail'].default_value=8;L(tc.outputs['Object'],n3.inputs['Vector'])
  rr=N.new('ShaderNodeMapRange');rr.inputs[1].default_value=.35;rr.inputs[2].default_value=.7;rr.inputs[3].default_value=.24;rr.inputs[4].default_value=.5;L(n3.outputs['Fac'],rr.inputs[0]);L(rr.outputs[0],b.inputs['Roughness'])
  b1=N.new('ShaderNodeBump');b1.inputs['Strength'].default_value=.18;b1.inputs['Distance'].default_value=.004;L(n2.outputs['Distance'],b1.inputs['Height'])
  b2=N.new('ShaderNodeBump');b2.inputs['Strength'].default_value=.35;b2.inputs['Distance'].default_value=.01;L(n3.outputs['Fac'],b2.inputs['Height']);L(b1.outputs[0],b2.inputs['Normal']);L(b2.outputs[0],b.inputs['Normal'])
  b.inputs['Coat Weight'].default_value=.35;b.inputs['Coat Roughness'].default_value=.12
  me.materials.append(m)
  th,_,bt=mat('thread');bt.inputs['Base Color'].default_value=(.82,.74,.58,1);bt.inputs['Roughness'].default_value=.75
  V=[];F=[];K=8
  for ri,z in enumerate((-.07,-.045,-.02,.02,.045,.07)):
    N1=78
    for i in range(N1):
      a=2*math.pi*(i+(ri%2)*.5)/N1;L0=2*math.pi/N1*.36*R;lat=math.asin(z)
      rad=R*(1+.018*math.exp(-(z/.085)**4)+.006)
      nrm=np.array([math.cos(lat)*math.cos(a),math.cos(lat)*math.sin(a),math.sin(lat)]);tan=np.array([-math.sin(a),math.cos(a),0]);bi=np.cross(nrm,tan)
      sl=.28*(1 if ri%2 else -1);d=tan*math.cos(sl)+bi*math.sin(sl);e=np.cross(nrm,d);base=len(V)
      for s in range(5):
        u=-1+s*.5;w=.0052*math.sqrt(max(0,1-(abs(u)*.93)**3));p=nrm*(rad-.0035*u*u)+d*L0*u
        for q in range(K):
          g=2*math.pi*q/K;V.append(p+(e*math.cos(g)+nrm*math.sin(g))*w)
      for s in range(4):
        for q in range(K):F.append((base+s*K+q,base+s*K+(q+1)%K,base+(s+1)*K+(q+1)%K,base+(s+1)*K+q))
  s=mesh('st',V,F,th)
  for p in s.data.polygons:p.use_smooth=True
  s.parent=o;return o
# ---- lights and sky
W=bpy.data.worlds.new('w');S.world=W;W.use_nodes=True;t=W.node_tree;t.nodes.clear();N=t.nodes;L=t.links.new
ow=N.new('ShaderNodeOutputWorld');bg=N.new('ShaderNodeBackground');cr=N.new('ShaderNodeValToRGB');se=N.new('ShaderNodeSeparateXYZ');tc=N.new('ShaderNodeTexCoord')
L(tc.outputs['Generated'],se.inputs[0]);L(se.outputs['Z'],cr.inputs[0]);L(cr.outputs[0],bg.inputs[0]);L(bg.outputs[0],ow.inputs[0]);E=cr.color_ramp.elements
E[0].position=0;E[0].color=(.62,.27,.09,1);E[1].position=.5;E[1].color=(.006,.011,.035,1)
for p,c in((.055,(.30,.15,.10,1)),(.13,(.07,.075,.14,1)),(.26,(.017,.03,.085,1))):
  e=E.new(p);e.color=c
bg.inputs[1].default_value=1.0
def area(loc,to,size,pw,c):
  l=bpy.data.lights.new('a','AREA');l.size=size;l.energy=pw;l.color=c;o=link(bpy.data.objects.new('a',l));o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False
area((-14,20,16),(0,0,0),4,9000,(1,.93,.82));area((15,18,15),(0,0,0),4,8000,(.86,.92,1));area((-6,-10,11),(0,0,0),5,2300,(1,.95,.9))
cam=bpy.data.cameras.new('c');co=link(bpy.data.objects.new('c',cam));S.camera=co
if mode in('ball','ball1'):
  o=ball();o.location=(0,0,R)
  g,_,b=mat('g');b.inputs['Base Color'].default_value=(.045,.11,.02,1);p=mesh('p',[(-900,-900,0),(900,-900,0),(900,900,0),(-900,900,0)],[(0,1,2,3)],g);p.visible_camera=False
  S.render.film_transparent=True;cam.clip_end=50;cam.type='ORTHO';cam.ortho_scale=.76;co.location=(0,-9,1.3);co.rotation_euler=(Vector((0,0,R))-co.location).to_track_quat('-Z','Y').to_euler()
  S.render.resolution_x=S.render.resolution_y=192
  # stamp cheek towards the camera, seam crossing the upper right
  base=Euler((math.radians(44),0,0)).to_matrix()
  fr=range(48) if mode=='ball' else [0,20]
  for i in fr:
    o.rotation_euler=(Matrix.Rotation(-2*math.pi*i/48,3,'Y')@Matrix.Rotation(math.radians(-35),3,'Y')@base).to_euler();S.render.filepath=f'{out}{i:02d}.png';bpy.ops.render.render(write_still=True)
  sys.exit()
# ---- the ground
D=9.0;H=1.31;co.location=(0,-D,H);co.rotation_euler=(math.pi/2,0,0);cam.sensor_fit='HORIZONTAL';cam.sensor_width=36;cam.lens=58.8;cam.shift_y=.369;cam.clip_end=5000
cam.dof.use_dof=True;cam.dof.focus_distance=D-.1;cam.dof.aperture_fstop=.40;cam.dof.aperture_blades=0
S.render.resolution_x=1300;S.render.resolution_y=1700
gm,t,b=mat('blade');N=t.nodes;L=t.links.new;at=N.new('ShaderNodeAttribute');at.attribute_name='col';L(at.outputs['Color'],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.45;b.inputs['Transmission Weight'].default_value=0;b.inputs['Subsurface Weight'].default_value=0
front=mode=='front'
def blades(n,d0,d1):
  u=rng.random(n);d=np.sqrt(d0*d0+u*(d1*d1-d0*d0));x=(rng.random(n)-.5)*d*.68;y=d-D
  if front:
    k=y<-.12;x,y,d=x[k],y[k],d[k];n=len(x)
  h=rng.normal(.155,.035,n).clip(.06,.26)*(1+.25*np.sin(x*3.1+y*2.3));w=rng.uniform(.010,.017,n)*np.maximum(1,d/14);a=rng.random(n)*6.283;ln=rng.random(n)**1.5*.16;la=rng.random(n)*6.283
  dx,dy=np.cos(a)*w,np.sin(a)*w;lx,ly=np.cos(la)*ln,np.sin(la)*ln
  P=[]
  for s,wf in((0,1),(.4,.95),(.75,.65)):
    z=h*s;P+=[np.stack([x+lx*s*s-dx*wf,y+ly*s*s-dy*wf,z],1),np.stack([x+lx*s*s+dx*wf,y+ly*s*s+dy*wf,z],1)]
  P.append(np.stack([x+lx,y+ly,h*.97],1));V=np.stack(P,1).reshape(-1,3);b0=np.arange(n)[:,None]*7
  tri=np.array([0,1,3,0,3,2,2,3,5,2,5,4,4,5,6]);F=(b0+tri).reshape(-1)
  me=bpy.data.meshes.new('b');me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(len(F));me.loops.foreach_set('vertex_index',F.astype(np.int32));nf=len(F)//3;me.polygons.add(nf);me.polygons.foreach_set('loop_start',np.arange(nf,dtype=np.int32)*3);me.update()
  g=rng.random(n);base=np.stack([.05+.07*g,.15+.13*g,.015+.02*g],1);dry=rng.random(n)<.05;base[dry]=(.3,.26,.1)
  st=np.where(np.sin(y*.35)>0,1.15,.8)[:,None];base=base*st;c=np.repeat(base[:,None,:],7,1);c*=np.array([.35,.35,.8,.8,1.05,1.05,1.25])[None,:,None]
  col=np.concatenate([c.reshape(-1,3),np.ones((n*7,1))],1);A=me.color_attributes.new('col','FLOAT_COLOR','POINT');A.data.foreach_set('color',col.ravel().astype(np.float32));me.materials.append(gm);link(bpy.data.objects.new('b',me))
blades(75000,6.6,12);
if not front:blades(110000,12,34)
soil,_,b=mat('soil');b.inputs['Base Color'].default_value=(.035,.075,.015,1);b.inputs['Roughness'].default_value=1
gr=mesh('gr',[(-900,-10,0),(900,-10,0),(900,2500,0),(-900,2500,0)],[(0,1,2,3)],soil)
if front:
  gr.is_holdout=True;S.render.film_transparent=True
else:
  k,_,b=mat('tree');b.inputs['Base Color'].default_value=(.01,.02,.014,1)
  V=[];F=[]
  xs=np.linspace(-450,450,220);hh=75+22*np.sin(xs*.021)+13*np.sin(xs*.07+1)+7*np.sin(xs*.19)+rng.normal(0,3,220)
  for i,(x,h) in enumerate(zip(xs,hh)):V+=[(x,1250,0),(x,1250,h)];F+=[(2*i,2*i+2,2*i+3,2*i+1)] if i<219 else []
  mesh('trees',V,F,k)
  wl,_,b=mat('wall');b.inputs['Base Color'].default_value=(.55,.5,.42,1);b.inputs['Emission Color'].default_value=(.5,.4,.3,1);b.inputs['Emission Strength'].default_value=.22
  rf,_,b=mat('roof');b.inputs['Base Color'].default_value=(.10,.03,.025,1)
  X=-215;Y=950;box('pv',X-85,X+85,Y,Y+50,0,34,wl);mesh('rf',[(X-95,Y-6,33),(X+95,Y-6,33),(X+70,Y+25,62),(X-70,Y+25,62)],[(0,1,2,3)],rf)
  win=emi('win',(1,.6,.24),4)
  for i in range(7):box('wn',X-76+i*23,X-62+i*23,Y-1.5,Y-1,8,25,win)
  ss,_,b=mat('ss');b.inputs['Base Color'].default_value=(.8,.8,.8,1);b.inputs['Emission Color'].default_value=(.8,.85,1,1);b.inputs['Emission Strength'].default_value=.25;box('ss',120,185,Y,Y+3,6,44,ss)
  lamp=emi('lamp',(1,.88,.68),26);pole,_,b=mat('pole');b.inputs['Base Color'].default_value=(.03,.03,.04,1)
  for tx,ty,tz in((-235,1150,235),(262,1100,215),(70,1500,190)):
    box('pl',tx-2,tx+2,ty,ty+3,0,tz,pole)
    for i in range(4):
      for j in range(3):box('l',tx-39+i*25,tx-36+i*25,ty-2,ty-1,tz-24+j*24,tz-21+j*24,lamp)
S.render.filepath=out;bpy.ops.render.render(write_still=True)
