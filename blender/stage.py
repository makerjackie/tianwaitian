"""Tianwaitian. Geometry in metres. Z up, looking north along +Y."""
import bpy, math, random, sys, os
from math import sin,cos,pi,sqrt,atan2,tau,radians,exp
from mathutils import Vector, Matrix, noise
from pathlib import Path
DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR))
ROOT=Path(os.environ.get('TWT_BUILD_DIR', DIR/'build')).expanduser().resolve()
(ROOT/'notes').mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
R=S.render
R.engine='BLENDER_EEVEE'
R.resolution_x=1920;R.resolution_y=1080;R.resolution_percentage=100;R.fps=24
S.frame_start=1;S.frame_end=720;R.use_overwrite=False;R.use_placeholder=False
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast'
S.view_settings.exposure=-.43
R.image_settings.file_format='PNG';R.image_settings.color_mode='RGB';R.image_settings.compression=15
R.use_motion_blur=True; R.motion_blur_shutter=.284
e=S.eevee;e.taa_render_samples=12;e.use_raytracing=True;e.use_fast_gi=True
e.fast_gi_distance=6;e.fast_gi_ray_count=2;e.fast_gi_step_count=8
e.use_volume_custom_range=True;e.volumetric_start=.6;e.volumetric_end=736
e.volumetric_samples=144;e.volumetric_tile_size='4';e.volumetric_sample_distribution=.645
e.use_volumetric_shadows=True;e.volumetric_shadow_samples=16
e.shadow_pool_size='1536';e.shadow_resolution_scale=.84
e.shadow_ray_count=2;e.shadow_step_count=6
R.filepath='//frames/'
random.seed(408);rand=random.random
def group(n):
    global G
    G=bpy.data.collections.new(n); S.collection.children.link(G)
def place(n,data,loc=(0,0,0)):
    obj=bpy.data.objects.new(n,data);G.objects.link(obj);obj.location=loc
    return obj
def tree(mat):
    global N,L
    mat.use_nodes=True;N=mat.node_tree.nodes;N.clear();L=mat.node_tree.links
def node(k,x,y,**kw):
    a=N.new('ShaderNode'+k);a.location=x,y
    for p,v in kw.items():setattr(a,p,v)
    return a
def inp(n,k,v):
    if hasattr(v,'bl_idname'):L.new(v,n.inputs[k])
    else:n.inputs[k].default_value=v
def op(name,a,b=0,x=0,y=0,cl=False):
    v=node('Math',x,y,operation=name,use_clamp=cl);inp(v,0,a);inp(v,1,b);return v.outputs[0]
def vec(name,a,b,x=0,y=0):
    v=node('VectorMath',x,y,operation=name);inp(v,0,a);inp(v,1,b)
    return v.outputs[1 if name in ('DOT_PRODUCT','DISTANCE') else 0]
def ramp(f,stops,x=0,y=0):
    n=node('ValToRGB',x,y); c=n.color_ramp;c.interpolation='EASE'
    c.elements.remove(c.elements[-1])
    for i,(p,rgb) in enumerate(stops):
        el=c.elements.new(p) if i else c.elements[0];el.position=p;el.color=(*rgb,1)
    inp(n,0,f);return n.outputs[0]
def fbm(q,scale,detail,x,y,rough=.59):
    n=node('TexNoise',x,y);inp(n,0,q);inp(n,'Scale',scale);inp(n,'Detail',detail);inp(n,'Roughness',rough)
    return n.outputs['Fac']
def surface(name,col,metal=0,rough=.5,scale=1.0,depth=.025,grain=(1,1,1),light=0):
    m=bpy.data.materials.new(name);tree(m)
    bs=node('BsdfPrincipled',380,0);out=node('OutputMaterial',720,0);inp(out,0,bs.outputs[0])
    c=node('NewGeometry',-1140,80).outputs['Position']
    p=vec('MULTIPLY',c,grain,-960,60); f=fbm(p,scale,5,-740,150)
    color=ramp(f,[(.23,tuple(k*.54 for k in col)),(.55,col),(.8,tuple(min(1,k*1.31+.01) for k in col))],-450,200)
    inp(bs,0,color);inp(bs,'Metallic',metal);inp(bs,'Roughness',op('ADD',op('MULTIPLY',f,.34,-260,-40),rough-.17,10,0,True))
    if depth:
        h=fbm(p,scale*12,3,-520,-270)
        b=node('Bump',60,-260);inp(b,'Height',h);inp(b,'Strength',.34);inp(b,'Distance',depth);inp(bs,'Normal',b.outputs[0])
    if light:inp(bs,'Emission Color',(*col,1));inp(bs,'Emission Strength',light)
    m.diffuse_color=(*col,1)
    return m
red=surface('01 辰砂漆 | oxblood',(.211,.025,.012),.097,.319,1.4,.013,(2.33,2.41,.147))
red2=surface('辰砂漆 • 日晒后',(.171,.019,.009),.11,.362,.91,.021,(2.72,2.23,.137))
red3=surface('辰砂漆 • 桐油',(.228,.028,.012),.095,.288,1.57,.015,(1.87,2.02,.151))
teak=surface('02 乌木 | rafters',(.061,.021,.012),.075,.39,.9,.025,(.3,2,3))
gold=surface('03 锤揲金 | ridge fillets',(.88,.464,.132),.88,.245,3,.009,light=.065)
bronze=surface('04 铜绿 | patina',(.035,.087,.076),.58,.39,1,.027)
tile=surface('05 黛青琉璃 | ceramic',(.028,.055,.075),.31,.285,2.7,.013)
stone=surface('06 汉白玉 | carved stone',(.44,.398,.345),.055,.4,.216,.016,(1,1,3))
grey=surface('07 旧青石 | arch',(.158,.141,.121),.06,.49,.234,.027)
slate=surface('08 雨后 | polished basalt',(.05,.052,.06),.27,.222,.54,.012,(.62,1,2))
fire=surface('09 纱灯 | lamp', (1,.353,.065),0,.41,1,0,light=4.1)
silk=surface('10 窗纱 | silk',(.31,.113,.035),0,.52,1.1,0,light=.53)
rock=surface('11 峰岩 | cliff',(.084,.093,.097),0,.77,.088,1.3,(1.7,1.2,.27))
jade=surface('12 石绿 | brackets',(.023,.119,.11),.12,.42,1.2,.018)
moss=surface('13 山色 | canopy',(.025,.063,.046),0,.8,1,.1)
# Batched face material assignment avoids thousands of tiny object updates.
class Mesh:
    def __init__(self):
        self.v=[];self.f=[];self.i=[];self.m=[];self.s=[]
    def verts(self,vs):
        j=len(self.v);self.v.extend(vs);return j
    def face(self,face,m,s=False):
        if m not in self.m:self.m.append(m)
        self.f.append(face);self.i.append(self.m.index(m));self.s.append(s)
    def box(self,c,sz,m,axis=None):
        x,y,z=sz[0]*.5,sz[1]*.5,sz[2]*.5
        pts=((-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z))
        if axis:
            j=self.verts([Vector(c)+axis@Vector(v) for v in pts])
        else:j=self.verts([(c[0]+a,c[1]+b,c[2]+d) for a,b,d in pts])
        for f in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.face(tuple(j+k for k in f),m)
    def beam(self,a,b,w,h,m):
        u=Vector(a);v=Vector(b);d=v-u
        if d.length>.0001:self.box((u+v)*.5,(w,h,d.length),m,d.to_track_quat('Z','Y').to_matrix())
    def lathe(self,c,profile,m,n=32):
        j=self.verts([(c[0]+r*cos(t*tau/n),c[1]+r*sin(t*tau/n),c[2]+h) for h,r in profile for t in range(n)])
        for l in range(len(profile)-1):
            for k in range(n):
                a=j+k+l*n;b=j+(k+1)%n+l*n; self.face((a,b,b+n,a+n),m,True)
        self.face(tuple(range(j+n-1,j-1,-1)),m);a=j+(len(profile)-1)*n;self.face(tuple(range(a,a+n)),m)
    def tube(self,pts,r,m,n=8):
        pts=[Vector(q) for q in pts]; prev=None
        for l,p in enumerate(pts):
            d=(pts[min(l+1,len(pts)-1)]-pts[max(0,l-1)]).normalized()
            if l==0:prev=Vector((1,0,0)) if abs(d.x)<.92 else Vector((0,1,0))
            u=(prev-d*prev.dot(d)).normalized();v=d.cross(u);prev=u
            rad=r[l] if isinstance(r,list) else r
            j=self.verts([p+rad*(u*cos(k*tau/n)+v*sin(k*tau/n)) for k in range(n)])
            if l:
                for k in range(n):
                    a=j+k;b=j+(k+1)%n;self.face((a-n,b-n,b,a),m,True)
        self.face(tuple(range(j,j+n)),m)
    def finish(self,name,bev=0):
        if not self.v:return
        data=bpy.data.meshes.new(name);data.from_pydata(self.v,[],self.f)
        for m in self.m:data.materials.append(m)
        data.polygons.foreach_set('material_index',self.i);data.polygons.foreach_set('use_smooth',self.s);data.update()
        ob=place(name,data)
        if bev:
            mod=ob.modifiers.new('Stone arris','BEVEL');mod.segments=2;mod.width=bev;mod.limit_method='ANGLE';mod.harden_normals=True
        return ob
def lamp(g,x,y,z,s):
    a=(x,y,z)
    for off,rr,mat in [(0,.32,bronze),(.11,.28,gold),(.77,.28,bronze),(.83,.37,gold)]:
        g.lathe(a,[(off*s,rr*s),((off+.055)*s,rr*s)],mat,12)
    g.lathe(a,[(.15*s,.22*s),(.78*s,.22*s)],fire,8)
    g.lathe(a,[(.88*s,.37*s),(1.04*s,.095*s),(1.16*s,.025*s)],bronze,8)
    for k in range(4):
        g.box((x+.21*s*cos(k*pi/2),y+.21*s*sin(k*pi/2),z+.46*s),(.029*s,.029*s,.64*s),gold)
def rail(g,a,b,s=1,dark=False,lamps=0):
    A=Vector(a);B=Vector(b);u=(B-A).normalized();count=max(1,round((B-A).length/(2.75*s)))
    l=(B-A).length/count; mat=teak if dark else stone
    def p(i,z):return A+u*(i*l)+Vector((0,0,z*s))
    for h,w,t,m in [(.08,.26,.13,mat),(.26,.17,.09,mat),(.84,.145,.126,mat),(.93,.105,.035,gold if dark else mat)]:
        g.beam(p(0,h),p(count,h),w*s,t*s,m)
    for i in range(count+1):
        g.lathe(p(i,0),[(0,.182*s),(.22*s,.182*s),(.29*s,.122*s),(.95*s,.12*s),(1.04*s,.16*s),(1.11*s,.12*s)],mat,8)
        g.lathe(p(i,1.11),[(0,.094*s),(.10*s,.123*s),(.19*s,.09*s),(.25*s,.02*s)],gold if dark else mat,8)
        if lamps and i%lamps==0:lamp(g,*p(i,1.31),s*.64)
        if i==count:break
        for k in range(1,8):
            f=i+k/8;g.beam(p(f,.29),p(f,.82),.064*s,.057*s,mat)
            g.beam(p(f-.06,.43 if k%2 else .66),p(f+.06,.43 if k%2 else .66),.064*s,.057*s,mat)
def deck(x,y,z,w,d,name,dark=True,step=3):
    g=Mesh()
    for off,a,h,m in [(-1.35,-.6,1.8,grey),(-1.93,.1,.27,bronze),(-1.77,.3,.07,gold),(-.73,.39,.22,stone),(-.54,.42,.095,gold),(-.36,.57,.22,grey)]:
        g.box((x,y,z+off),(w+a,d+a,h),m)
    nx=round(w/step);ny=round(d/(step*.71))
    for i in range(nx):
        for j in range(ny):
            g.box((x-w/2+(i+.5)*w/nx,y-d/2+(j+.5)*d/ny,z-.128),(w/nx-.014,d/ny-.014,.256),slate if dark else stone)
    g.finish(name,.024)
def column(g,x,y,z,h,r,carved=True):
    o=(x,y,z)
    g.box((x,y,z+.22*r),(3.08*r,3.08*r,.44*r),stone)
    def ring(prof,m,ns=40):g.lathe(o,[(a*r,b*r) for a,b in prof],m,ns)
    ring([(.42,1.47),(.52,1.53),(.61,1.4),(.74,1.28),(.91,1.31),(.98,1.22),(1.08,1.07)],stone)
    ring([(.6,1.42),(.67,1.43),(.71,1.36)],gold)
    ring([(.98,1.20),(1.14,1.2),(1.2,1.02),(1.33,1.02)],bronze)
    ring([(1.19,1),(h/r*.55,1.008),(h/r,.90)],[red,red2,red3,red][int(abs(3*x+7*y+z))%4],64)
    for zz,rr in [(1.13,1.225),(1.27,1.09),(1.5,1.06),(h/r-1.23,.962),(h/r-.92,.99),(h/r-.14,1.01)]:
        ring([(zz-.04,rr),(zz+.04,rr),(zz+.079,rr-.06)],gold)
    if carved:
        import dragon
        dragon.build_dragon('蟠螭 • 鎏金', (x,y,z+1.55*r),r,min((4.42+.38*cos(x+y))*r,h*.385),.21+sin(x*.11+y*.19)*1.28)
    g.box((x,y,z+h-.22*r),(2.54*r,2.54*r,.49*r),teak)
def brackets(g,x,y,z,r):
    for k in range(4):
        a=z+k*.42*r;w=(2.1+k*1.21)*r
        for ax in range(2):
            def pos(l,v):return (x+(l if not ax else 0),y+(l if ax else 0),a+v*r)
            g.beam(pos(-w*.5,0),pos(w*.5,0),.36*r,.39*r,jade if k%2 else teak)
            for sign in (-1,1):
                g.beam(pos(sign*w*.27,-.11),pos(sign*(w*.5+.18*r),.29),.4*r,.31*r,red)
                g.box(pos(sign*w*.49,.23),(.54*r,.54*r,.23*r),teak)
                g.box(pos(sign*w*.49,.39),(.59*r,.59*r,.08*r),gold)
def roof(cx,cy,z,w,d,h,quality=1):
    """Four ruled, swept surfaces. Eaves rise at the corners. Every ridge has geometry."""
    g=Mesh();nx=max(32,int(w/.51*quality));ny=max(32,int(d/.51*quality))
    steps=13; k=w*.5; l=d*.5; crest=max(w*.09,(w-d)*.5)
    def p(side,u,v):
        # u runs from -1 to +1 along eave, v goes from eave to ridge
        x=k+(crest-k)*v;y=l*(1-v)
        zz=z+h*(.33*v+.67*v*v+.246*abs(u)**4.3*(1-v)**3.3)
        a,b=((x*u,-y),(x,y*u),(-x*u,y),(-x,-y*u))[side]
        return Vector((cx+a,cy+b,zz))
    for side in range(4):
        n=ny if side%2 else nx
        for i in range(n+1):
            u=2*i/n-1; strip=[p(side,u,j/steps) for j in range(steps+1)]
            a=g.verts(strip)
            if i:
                for j in range(steps):
                    b=a+j;c=prev+j;g.face((c,b,b+1,c+1),tile,True)
                low=p(side,u-2/n,0); high=p(side,u,0);mid=(high+low)*.5
                for offset,width,depth,ma in [(-.38,.4,.63,teak),(-.64,.415,.045,gold),(-.2,.44,.08,bronze)]:
                    v=Vector((0,0,offset));g.beam(low+v,high+v,width,depth,ma)
            prev=a
            if not i%2:
                g.beam(strip[0]-Vector((0,0,.46)),strip[3]-Vector((0,0,.67)),.31,.365,red)
            # Rounded tile rolls narrow towards the ridge.
            g.tube(strip,[.167*(1-.77*j/steps) for j in range(steps+1)],tile,6)
            g.tube([strip[0],strip[0]+(strip[0]-strip[1]).normalized()*.24],.177,gold if (i%8==0) else bronze,8)
        line=[p(side,-1,j/steps)+Vector((0,0,.32)) for j in range(steps+1)]
        g.tube(line,.38,bronze,9);g.tube([v+Vector((0,0,.29)) for v in line],.122,gold)
        root=line[0];vec0=(line[0]-line[1]).normalized()
        g.tube([root+vec0*1.43*t+Vector((0,0,1.52*t**2)) for t in [0,.33,.66,1]], [.41,.32,.24,.037],gold)
        for i in range(1,5):
            v=p(side,-1,i*.026);g.lathe(v,[(.46,.2),(.78,.19),(.98,.14),(1.16,.025)],gold,7)
        g.lathe(root,[(-3.38,.06),(-2.91,.09),(-2.83,.39),(-2.55,.27),(-2.16,.18),(-2.11,.068),(-.42,.044)],gold,12)
    g.box((cx,cy,z+h+.4),(crest*2+.48,.85,1.02),bronze)
    g.box((cx,cy,z+h+.98),(crest*2+.64,.98,.14),gold)
    for sign in [-1,1]:
        g.tube([(cx+sign*(crest+t*2.2),cy,z+h+.66+2.55*t*t) for t in [0,.2,.4,.6,.8,1]],[.62,.77,.63,.53,.32,.034],gold,12)
    return g.finish('飞檐 • 筒瓦与脊兽')
def hall(x,y,z,w,d,h,nx,ny,grand=False):
    g=Mesh();r=min(h/12.8,w/nx*.123)
    xs=[x-w/2+w*i/nx for i in range(nx+1)]
    ys=[y-d/2+d*i/ny for i in range(ny+1)]
    for i,X in enumerate(xs):
        for j,Y in enumerate(ys):
            if (i not in (0,nx) and j not in (0,ny)) and (abs(X-x)>w*.24 or not grand):continue
            if grand and j%2:continue
            column(g,X,Y,z,h,r,grand and (i in (nx//2,nx//2+1) or j in (0,ny)))
            brackets(g,X,Y,z+h,r)
        for a,b,t,ma in [(.8,1.47,1.13,teak),(.35,.08,1.2,gold),(1.74,.42,1.17,jade)]:
            g.box((X,y,z+h+r*a),(r*t,d+2*r,r*b),ma)
    for Y in ys:
        for a,b,t,ma in [(.86,1.41,1.2,teak),(.24,.075,1.24,gold),(1.38,.085,1.25,gold),(1.82,.52,1.32,red)]:
            g.box((x,Y,z+h+r*a),(w+2*r,r*t,r*b),ma)
    base=z+h+1.98*r
    # coffered ceiling with alternating gilded fascia strips
    g.box((x,y,base),(w+3*r,d+3*r,.45),teak)
    for ax,num in [(0,nx*7),(1,ny*7)]:
        for j in range(num+1):
            off=(j/num-.5)*(w if not ax else d)
            for level,th,ma in [(-.42,.24,red),(-.57,.053,gold)]:
                g.box((x+off*(1-ax),y+off*ax,base+level),(th if not ax else w,d if not ax else th,th),ma)
    for X in xs[:-1]:
        for Y in (ys[0],ys[-1]):
            X0=X+w/nx*.5
            g.lathe((X0,Y,base),[(-h*.304,.048),(0,.043)],gold,6)
            lamp(g,X0,Y,base-h*.303-1.92,1.73)
    g.finish('重檐大殿 • 柱网与藻井')
    roof(x,y,base+.24,w+8*r,d+8*r,h*.542,.89 if grand else .6)
    if grand:
        for level,(a,b,c,hh) in enumerate([(.76,.71,.335,.29),(.52,.47,.73,.24)]):
            g=Mesh();Z=base+c*h;W=w*a;D=d*b;H=h*hh
            g.box((x,y,Z-H*.245),(W,D,H*2.48),teak)
            for axis in (0,1):
                length=W if not axis else D
                for sign in [-1,1]:
                    def rect(u,off,v,sz,breadth,t,ma):
                        delta=((D if not axis else W)/2+off)*sign
                        g.box((x+(u if not axis else delta),y+(delta if not axis else u),Z+v),(sz if not axis else breadth,breadth if not axis else sz,t),ma)
                    rect(0,.6,0,length+1.2,1.3,.58,red)
                    rect(0,.71,.32,length+1.2,1.39,.08,gold)
                    n=int(length/1.15)
                    for j in range(n):
                        u=(j+.5-n*.5)*length/n
                        rect(u,.05,H*.51,length/n*.8,.18,H*.55,silk if rand()>.24 else bronze)
                        rect(u,.22,H*.51,.082,.15,H*.57,teak)
                        if j%5==0:rect(u-.5,.42,H*.5,.49,.72,H,red)
                    for zz in [.28,.5,.72,.93]:rect(0,.25,H*zz,length,.36,.194,teak)
            g.finish('金窗 • 层楼')
            roof(x,y,Z+H,W+12,D+12,H*1.38,.75)
def island(x,y,z,rx,ry,depth,seed):
    g=Mesh(); n=104; levels=34
    for j in range(levels+1):
        v=j/levels
        for i in range(n):
            a=tau*i/n
            q=Vector((cos(a)*3+seed,sin(a)*3,v*1.6))
            rough=noise.fractal(q,1.02,2.03,5)
            k=(.83+.14*sin(4*v)+.135*rough+.037*noise.noise(q*14))*(1-.52*v**3)
            X=x+rx*k*cos(a);Y=y+ry*k*sin(a);Z=z-depth*v+.58*rough
            t=g.verts([(X,Y,Z)])
            if j:
                b=t+1 if i<n-1 else t+1-n
                g.face((t,b,b-n,t-n),moss if j<5 and rough>.22 else rock)
    g.face(tuple(range(n)),rock);g.finish('云根 • 石壁')
def arch():
    g=Mesh();zc=-6.;rx=26.;rz=19.;C=7.;Y=49.
    def curve(i,h):
        a=pi*i/66
        return (C-(rx+h)*cos(a),Y,zc+(rz+h)*sin(a))
    for i in range(66):
        a=curve(i,0);b=curve(i+1,0)
        for k in (-1,1):
            j=g.verts([(a[0],Y+4*k,a[2]),(b[0],Y+4*k,b[2]),(b[0],Y+4*k,16),(a[0],Y+4*k,16)])
            g.face((j,j+1,j+2,j+3) if k<0 else (j+3,j+2,j+1,j),grey)
            for h,m,t in [(.68,stone,1.25),(1.39,gold,.12),(.02,bronze,.165)]:
                g.beam(Vector(curve(i,h))+Vector((0,4.1*k,0)),Vector(curve(i+1,h))+Vector((0,4.1*k,0)),t,t,m)
        j=g.verts([(a[0],Y-4,a[2]),(a[0],Y+4,a[2]),(b[0],Y+4,b[2]),(b[0],Y-4,b[2])])
        g.face((j,j+1,j+2,j+3),grey)
        if i%3==0:g.beam((a[0],Y-4,a[2]),(a[0],Y+4,a[2]),.14,.16,bronze)
    for side in (-1,1):
        g.box((C+side*45,Y,4),(38,7.98,24),grey)
        rail(g,(C-64,Y+3.84*side,16.46),(C+64,Y+3.84*side,16.46),1.4,False,4)
        for i in range(3):
            x=C+side*(27+i*13)
            g.box((x,Y,0),(6,10,31),stone);g.box((x,Y,14),(7,11,1.3),bronze)
            column(g,x,Y,16.45,6, .74,False)
            lamp(g,x,Y,22.6,1.28)
    g.box((C,Y,16.15),(128,8.87,.62),stone)
    g.box((C,Y,15.76),(128,8.96,.16),gold)
    for side in (-1,1):
        for k in range(3):
            X=C+side*(27+k*13)
            for j in range(9):
                g.box((X,Y,14.48-j*1.36),(6.24,10.26,.121),bronze if not j%3 else grey)
            for yy in [Y-5.1,Y+5.1]:
                g.box((X,yy,6.4),(4.97,.39,12.7),stone)
                for dx in (-2.2,2.2):g.box((X+dx,yy,6.4),(.15,.555,12.65),gold)
        for j in range(26):
            x=C+side*(j+1)*2.36
            g.box((x,Y,15.56),(.41,9.18,.43),bronze)
            g.box((x,Y,15.24),(.27,9.25,.23),gold)
            if not j%4:
                for yy in (Y-4.46,Y+4.46):
                    g.lathe((x,yy,13.91),[(0,.078),(.44,.089),(.52,.2),(.97,.17),(1.31,.048)],gold,10)
    # Inset bronze lattice in the tall spandrels.
    for side in (-1,1):
        for j in range(3):
            xx=7+side*(27+j*13)
            for yy in [43.64,54.36]:
                for k in (-1,1):
                    g.box((xx+k*2.11,yy,7.03),(.16,.23,11.57),bronze)
                for zz in (1.28,12.8):g.box((xx,yy,zz),(4.33,.21,.14),bronze)
                for zz in (3.34,7.03,10.6):
                    for rr,ma in [(1.76,bronze),(1.49,gold)]:
                        g.tube([(xx+rr*cos(i*tau/32),yy,zz+rr*sin(i*tau/32)) for i in range(33)],.082 if ma==bronze else .043,ma,6)
                    for a in range(8):
                        g.tube([(xx+(.69+.48*sin(k*pi/16))*cos(a*pi/4+k*pi/32),yy,zz+(.69+.48*sin(k*pi/16))*sin(a*pi/4+k*pi/32)) for k in range(9)],.049,bronze,5)
    g.finish('凌波 • 玉带拱桥')
def sky():
    W=bpy.data.worlds.new('霁 • Clear air');S.world=W;tree(W)
    out=node('OutputWorld',920,20);bg=node('Background',660,20)
    inp(out,'Surface',bg.outputs[0])
    n=node('TexCoord',-1200,60).outputs['Normal']
    # World texture coordinates point towards the viewer.
    ray=vec('MULTIPLY',n,(-1,-1,-1),-990,100)
    axis=Vector((.934,.346,.155)).normalized()
    sep=node('SeparateXYZ',-800,250);inp(sep,0,ray)
    alt=op('ADD',sep.outputs[2],.16,-620,330,True)
    color=ramp(alt,[(0,(.71,.84,1.01)),(.161,(.53,.758,1.19)),(.3,(.049,.165,.401)),(.54,(.024,.081,.226)),(1,(.017,.052,.139))],-390,360)
    d=vec('DISTANCE',ray,axis,-740,-150)
    glow=ramp(d,[(0,(188,144,62)),(.017,(186,122,55)),(.019,(39,20,6.4)),(.079,(13.4,7.5,2.86)),(.218,(2.83,1.16,.31)),(.60,(0,0,0))],-415,-90)
    # High winds shear the thin ice layer into streaks.
    cirrusP=vec('MULTIPLY',ray,(3.6,2,19),-900,-555)
    layer=fbm(cirrusP,1.91,6,-622,-562,.64)
    cirrus=op('MULTIPLY',op('SUBTRACT',layer,.494,-397,-556),1.89,-194,-516,True)
    w=node('MixRGB',64,194)
    inp(w,0,cirrus);inp(w,1,color);inp(w,2,(1.21,1.14,1.06,1))
    inp(bg,0,vec('ADD',glow,w.outputs[0],318,0)); inp(bg,1,.44)
    def sun(label,v,color,intensity,angle):
        data=bpy.data.lights.new(label,'SUN');data.energy=intensity;data.angle=radians(angle);data.color=color
        ob=place(label,data,(0,0,130));ob.rotation_euler=(-Vector(v)).to_track_quat('-Z','Y').to_euler()
    sun('曦 • East',axis,(1,.65,.336),10.95,1.10)
    sun('穹光 • Cool bounce',(-.43,-.49,.94),(.388,.64,1),.456,23)
    for x,y,z in [(-8.12,3.8,1.57),(-2,-11.18,1.33),(-2.4,93,10),(16.4,93,10),(9,150,13),(-6.4,104.2,11.52),(24,138,12),(-8,132,13.2),(49,165,24)]:
        a=bpy.data.lights.new('灯影','POINT');a.energy=92 if y<20 else 1530;a.color=(1,.303,.092);a.shadow_soft_size=1.2;a.use_shadow=False
        place(a.name,a,(x,y,z))
def camera():
    # seconds, x y z, compass bearing, elevation, bank, focal length
    path=[
    (0,-16.8,-13.25,2.37,64,2,0,32),
    (1.44,-11.4,-9.8,2.66,61,.15,1,30),
    (2.64,-4.62,-4.65,2.5,51,-2.5,8,25),
    (3.76,4.2,3.52,2.38,28,-3.8,14,21),
    (5.24,10.8,23.6,2.26,4,.95,9,19.5),
    (6.57,9.8,48.9,2.13,-7,6.1,4,19.5),
    (7.68,6.4,65.7,2.31,-4.2,12,-2,20.5),
    (8.73,5.33,78.45,6.74,-2,11,-4,21),
    (9.75,5.17,84.21,7.37,-9,13.4,-2,20.4),
    (10.50,4.35,88.4,7.64,-17,19.1,0,17.2),
    (11.41,2.19,98.2,8.1,-23,29.4,-7,16.3),
    (12.55,-3.4,117.95,9.8,14,20.1,-12,17.4),
    (13.6,2.1,137.33,11.96,18,9.3,6,19),
    (14.6,8.64,155.83,14.17,1.5,-1.7,11,19),
    (15.64,6.73,176.99,14.91,6.3,-4.7,-9,19),
    (16.65,10.24,195.46,17.43,39,1.3,-19,19.4),
    (17.64,17.6,208.79,21.4,83,6.1,-20,20),
    (18.7,29.78,219.25,27.66,136,13.4,-13,20),
    (19.69,44.64,227.34,31.9,172,21.5,-6.6,18),
    (20.75,62.65,234.45,32.75,197,15.74,-2,18.6),
    (22.8,93.0,246.16,33.18,202.45,7.15,1.2,21),
    (24.85,117.3,260.64,30.28,201.06,4.2,2.8,23.2),
    (26.90,134.15,275.36,22.12,197.7,2.75,1.32,26),
    (28.47,140.63,282,16.61,195.1,2.9,.28,28),
    (30,143,285,14.38,193.3,3.1,0,30.2)]
    def val(t):
        i=0
        while i<len(path)-2 and t>path[i+1][0]:i+=1
        lo=path[max(0,i-1)];a=path[i];b=path[i+1];hi=path[min(len(path)-1,i+2)]
        dt=b[0]-a[0];u=(t-a[0])/dt
        def f(k):
            m0=(b[k]-lo[k])/(b[0]-lo[0]);m1=(hi[k]-a[k])/(hi[0]-a[0])
            if i==len(path)-2:m1*=.14
            return a[k]+(b[k]-a[k])*(3-2*u)*u*u+dt*u*(1-u)*((1-u)*m0-u*m1)
        return [f(k) for k in range(1,8)]
    data=bpy.data.cameras.new('24 fps • 148°');data.clip_start=.11;data.clip_end=2600;data.sensor_width=36
    cam=place('凌霄 • FPV',data);S.camera=cam;cam.rotation_mode='QUATERNION'
    old=None
    import csv
    with open(ROOT/'notes'/'flight.csv','w',encoding='utf-8',newline='') as out:
        wr=csv.writer(out);wr.writerow('frame x y z bearing pitch bank lens'.split())
        for i in range(1,721):
            t=(i-1)/24;x,y,z,yaw,pitch,bank,mm=val(t)
            cam.location=(x,y,z)
            q=(Matrix.Rotation(-radians(yaw),3,'Z')@Matrix.Rotation(radians(pitch+90),3,'X')@Matrix.Rotation(radians(bank*.62),3,'Z')).to_quaternion()
            if old and old.dot(q)<0:q.negate()
            old=q.copy();cam.rotation_quaternion=q;data.lens=mm
            cam.keyframe_insert('location',frame=i);cam.keyframe_insert('rotation_quaternion',frame=i);data.keyframe_insert('lens',frame=i)
            wr.writerow([i,x,y,z,yaw,pitch,bank*.62,mm])
    for f,n in [(1,'听风'),(78,'越栏'),(159,'桥下'),(253,'仰观'),(337,'穿月门'),(397,'掠云'),(449,'回望'),(647,'天地间')]:
        S.timeline_markers.new(n,frame=f)
def add_flight_guide():
    """An optional guide curve for the artist. It is never part of the shot."""
    import csv
    with (ROOT/'notes'/'flight.csv').open(encoding='utf-8',newline='') as stream:
        rows=list(csv.DictReader(stream))
    coll=bpy.data.collections.new('07 • 摄影机航迹')
    S.collection.children.link(coll)
    guide=bpy.data.curves.new('穿月门 • FPV 24fps','CURVE')
    guide.dimensions='3D'
    guide.bevel_depth=.065
    guide.bevel_resolution=2
    curve=guide.splines.new('POLY')
    curve.points.add(len(rows)-1)
    for point,row in zip(curve.points,rows):
        point.co=(*(float(row[k]) for k in 'xyz'),1.)
    obj=bpy.data.objects.new('航迹 · 开启集合后可见',guide)
    coll.objects.link(obj)
    obj.show_in_front=True
    obj.hide_render=True
    coll.hide_render=True
    coll.hide_viewport=True
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active
                view.clip_end=3600
                view.clip_start=.09
                view.region_3d.view_perspective='CAMERA'
                view.region_3d.view_camera_zoom=8
                view.overlay.show_overlays=False
                view.shading.type='SOLID'
                view.shading.color_type='MATERIAL'


def assemble():
    from pine import build_pine
    from traveler import build_traveler
    import peaks
    group('01 • 观云台')
    deck(0,-15,0,36,30,'墨玉地面');island(0,-15,-1.24,18.5,15,60,10)
    g=Mesh()
    rail(g,(-17.8,-.41,0),(17.8,-.41,0),.85,True,6)
    for x in [-17.8,17.8]:rail(g,(x,-.41,0),(x,-28,0),.85,True,5)
    for x in [-12,-8,14]:
        for y in [-5,-24]:
            column(g,x,y,0,17.4,1.32);brackets(g,x,y,17.4,1.32)
    for y in [-5,-24]:g.box((1,y,18.45),(29,1.43,1.67),red)
    for x in [-6,10.33]:
        g.box((x,-6,.722),(2.46,1.22,.107),teak)
        g.box((x,-6,.776),(2.33,1.15,.023),gold)
        for i in [-1,1]:
            for j in [-1,1]:g.box((x+i,-6+j*.46,.351),(.106,.106,.697),teak)
        lamp(g,x-.7,-6,.79,.49)
        for j in range(4):
            g.lathe((x+j*.252-.13,-6+rand()*.34,.79),[(0,.057),(.095,.083),(.099,.079)],bronze,14)
    # tapered stretchers and small braces give the tables a proper apron
    for X in [-6,10.33]:
        for sy in (-1,1):
            g.box((X,-6+sy*.494,.592),(2.17,.082,.144),red2)
            g.box((X,-6+sy*.494,.527),(2.21,.097,.013),gold)
            for sx in (-1,1):
                g.beam((X+sx*.961,-6+sy*.46,.32),(X+sx*.708,-6+sy*.46,.61),.082,.068,teak)
                g.box((X+sx,-6+sy*.46,.076),(.148,.148,.122),bronze)
    g.finish('朱廊 • 长案',.012);roof(1,-15,20.2,40,32,8,.6)
    build_pine('听涛',(-12.5,-1.89,0),.74,23)
    build_traveler('白衣',(-.36,-1.32,.012),-.33,1,'ivory')
    build_traveler('青衣',(-3.42,-2.4,.012),-.62,.954,'jade')
    # Rotate the entire gallery, including children, to the rising sun.
    launch=place('东望 • 观景台枢轴',None)
    for ob in list(S.objects):
        if ob.parent is None and ob!=launch:ob.parent=launch
    launch.rotation_euler.z=radians(-68)
    group('02 • 横跨山谷')
    arch()
    for j,(x,y,zz,ww,dd) in enumerate([(-55,23,0,51,53),(68,49,15.6,28,28),(-54,55,15.6,30,29)]):
        deck(x,y,zz,ww,dd,'侧台 • 玉阶',False)
        island(x,y,zz-1.7,ww*.54,dd*.54,64,j+17)
        hall(x,y,zz,ww*.77,dd*.67,28 if not j else 11,3,2)
    build_pine('松壑',(-34,5,0),1.38,87)
    pn=build_pine('迎客',(61,36.01,15.6),1.33,23)
    pn.rotation_euler.z=-.44
    # Granite buttresses, shadowed rain grooves on the east cliff
    for j in range(9):
        island(59+j*2.5,38.4+rand()*2,9.2+rand()*4.1,4+rand()*3,6.2+rand()*2,48,j+19)
    build_pine('崖松',(66.2,33,10.5),.71,73)
    build_pine('虬枝',(78.1,36,10.8),.58,141)
    group('03 • 天门')
    deck(7,125,6,294,88,'云殿 • 地面',True,4.4)
    island(7,125,4.1,149,45,83,134)
    hall(7,125,6,260,60,100,5,4,True)
    import pedestal,landings,banners
    banners.build(sys.modules[__name__])
    pedestal.build(sys.modules[__name__])
    landings.build(sys.modules[__name__])
    import skycloister,moongate
    moongate.build(sys.modules[__name__])
    skycloister.build(sys.modules[__name__])
    g=Mesh()
    for side in (-1,1):
        rail(g,(7+145*side,81,6),(7+145*side,169,6),1.39,False,5)
        for Y in (81.5,168.5):
            rail(g,(7+12*side,Y,6),(7+145*side,Y,6),1.32,False,4)
        for j in range(38):
            yy=(81-.398*(j+.5)) if side<0 else (169+.398*(j+.5))
            g.box((7,yy,5.899-j*.189),(23,.411,.21),stone)
            g.box((7,yy,5.88-j*.189),(4.08,.418,.25),grey)
        for x in (-5.48,19.48):
            g.beam((x,125+side*44,6.05),(x,125+side*59,-1.2),1.05,.84,stone)
            for j in range(0,9,2):
                lamp(g,x,125+side*(44+j*1.7),6.45-j*.808,.81)
    # Flights stand on a battered masonry plinth and meet a landing.
        yc=125+side*59
        g.box((7,yc,-1.44),(30,9, .64),stone)
        g.box((7,yc,-2.01),(30.5,9.42,.64),bronze)
        g.box((7,yc,-1.766),(30.58,9.55,.087),gold)
        g.box((7,yc,-9.87),(29.57,8.63,15.27),grey)
        for k in range(7):
            g.box((7,yc,-2.56-k*1.1),(29.9,8.95,.12),bronze if k==0 else grey)
        for xx in [-6.4,-1.9,2.6,7.1,11.6,16.1,20.6]:
            column(g,xx,yc+side*4.5,-13,10.7,.72,False)
        # A stone dragon walkway, brass edges and shallow grooves on the nosings
        for j in range(38):
            yy=125+side*(44+.398*(j+.98))
            g.box((7,yy,5.961-j*.189),(23.64,.056,.073),stone)
            for dx in (-2.1,2.1):g.box((7+dx,yy-.185*side,6.008-j*.189),(.071,.384,.027),gold)
            for dx in (-6.92,6.92):
                g.box((7+dx,yy+side*.036,5.892-j*.189),(9.326,.026,.054),bronze)
                for offset in (-2.175,.79):
                    g.box((7+dx+offset,yy-side*.19,6.002-j*.189),(.014,.394,.009),grey)
        for j in range(19):
            zz=5.62-j*.378
            g.box((7,125+side*(44+.796*(j+.5)),(zz-16)*.5),(23.6,.818,zz+16),grey)
        for x in [-6.97,20.97]:
            lamp(g,x,yc,-1.12,1.7)
    # Two long bronze inlays lead through the central bay of the hall.
    for side in [-1,1]:
        for off,width,ma in [(4.31,.042,gold),(4.53,.316,bronze),(4.75,.043,gold)]:
            g.box((7+side*off,125,6.008),(width,87,.019),ma)
        for y in range(84,168,6):
            x=7+side*5.6
            if y<96 or y>155:lamp(g,x,y,6.01,1.11)
    # Massive dressed stone brackets supporting the long outer gallery.
    for side in (-1,1):
        for j in range(29):
            x=7+10*(j-14)
            if abs(x-7)<20:continue
            for h,w,t,m in [(2.7,4.74,2.6,grey),(3.59,6.84,.74,stone),(2.1,4.89,.33,bronze),(-4,4.51,13.2,grey)]:
                g.box((x,125+side*41.7,h),(w,3.6,t),m)
            g.beam((x,125+side*42.4,3.88),(x,125+side*35.3,-8.29),2.52,1.6,grey)
    g.finish('望柱 • 登天阶',.027)
    for j,(x,y,k) in enumerate([(-36,83,.8),(39,85,.64),(-42,158,1.06),(41,165,.94)]):
        build_pine('虬松', (x,y,6),k,321+j*13)
    build_traveler('扶栏远望',(24,167,6.01),-.24,1,'ivory')
    # Keep the observer and the mass of the palace in the same perspective.
    build_traveler('阶前 • 倚风',(-4.8,104.82,6.016),-.44,1.01,'ivory')
    build_traveler('阶前 • 随侍',(-6.27,103.1,6.017),-.40,.96,'jade')
    group('03b • 归望台')
    deck(133.5,269.9,8.6,47,46,'归望台 • 雨后镜面',True,2.67)
    island(134,270,7.32,24.4,24.6,49,18)
    balcony=Mesh()
    rail(balcony,(110.36,247.21,8.61),(156.64,247.21,8.61),.88,False,7)
    for bx in (110.36,156.64):
        rail(balcony,(bx,247.21,8.61),(bx,292.48,8.61),.9,False,7)
    for j in (0,.31,1.21):
        balcony.box((133.5,247.65+j,8.609),(46.7,.061,.019),gold)
    balcony.finish('对岸 • 云纹栏杆',.01)
    tree=build_pine('回首 • 迎客松',(118.15,251.01,8.6),1.22,23)
    tree.rotation_euler.z=.47
    build_traveler('回首 • 白衣',(130.57,249.22,8.632),2.376,1,'ivory')
    build_traveler('回首 • 青衣',(133.15,251.27,8.632),2.382,.98,'jade')
    deck(154.5,268.8,8.575,18.5,47,'东庑 • 朱栏')
    hall(154.5,268.8,8.6,12.4,37,17,1,5)
    deck(104.1,269.9,8.575,13,46,'西庑 • 屋角')
    hall(104.1,269.9,8.6,8.8,39,10,1,5)
    island(154.5,268,7.1,10,27,58,140)
    island(104.1,268,7.1,8,26,59,42)
    for i in range(8):
        island(103+6.6*i,248+cos(i*.97)*1.77,5.58+1.53*sin(i),5.0,6.1,48,42+i)
    for x in (105.8,124.3,151.2):
        p=build_pine('雾隐', (x,245+sin(x),4.7),.47,round(x*10));p.rotation_euler.z=-1.8
    group('04 • 云台列峰')
    peaks._MASSIFS+=((-24,319,60,23,15,-.38,5),(-48,330,28,17,16,-.46,2),(206,-72,68,33,19,.84,3),(178,-37,32,12,11,-.62,2))
    peaks.build_peaks()
    # Buttresses at the base: use the same jointed granite as the full mountains.
    cliffs=peaks._Batch();pines=peaks._Batch();rng=random.Random(779)
    for X,Y,H,W,D in [(68,49,14.1,12,12),(-54,55,14,12,12),(-55,23,-2,24,23),(7,125,4.1,142,40)]:
        for i in range(14):
            a=i*tau/14+rng.uniform(-.14,.14)
            x=X+W*cos(a);y=Y+D*sin(a)
            h=max(1.2,H+rng.uniform(-6,2.5)) if abs(x-7)>16 else .3
            seats=peaks._outcrop(cliffs,rng,x,y,h,rng.uniform(3.8,7.3),rng.uniform(3.88,7.23),a,False)
            if seats and i%3!=0 and abs(x-7)>16:
                p,d=rng.choice(seats);peaks._pine(pines,rng,(p.copy(),d),rng.uniform(2.4,5.7))
    cliffs.finish('台基 • 风化岩角',G,rock)
    pines.finish('台基 • 崖柏',G,moss)
    import abutment
    abutment.build(sys.modules[__name__])
    group('05 • 朝日与流云')
    import cranes
    cranes.build(sys.modules[__name__])
    sky()
    import storm,sundust
    storm.build(sys.modules[__name__])
    sundust.build(sys.modules[__name__])
    import cloudbank
    cloudbank.build(sys.modules[__name__])
    import weathering
    weathering.build(sys.modules[__name__])
    S['制作']='天外天 • 程序化建模 / 24fps / 30s'
    S['摄影']='观云台 – 玉带桥 – 三重檐 – 回望云海'
    S['说明']='所有三维资产、动画、程序材质均已内置。静音渲染输出到 frames。'
    group('06 • 飞行')
    camera();S.frame_set(1)
    add_flight_guide()
    print('GEOMETRY',len(bpy.data.objects),sum(len(k.polygons) for k in bpy.data.meshes),'shared mesh faces',flush=True)
    print('SCENE',S.statistics(bpy.context.view_layer),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Tianwaitian.blend'),compress=True)
if __name__=='__main__':assemble()
