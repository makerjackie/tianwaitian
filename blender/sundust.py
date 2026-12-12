"""Sunlit suspended particles in the hall. Coordinates are locked to the world."""
import bpy, random
from math import sin,cos,pi,sqrt,tau

def build(st):
    # Use a continuous 3D dust field. Its long axis runs from the broken clerestory
    # on the east flank to the lower aisle. The rays are never turned to the lens.
    mat=bpy.data.materials.new('尘光 • 破晓')
    st.tree(mat)
    node,inp,op,vec=st.node,st.inp,st.op,st.vec
    P=node('NewGeometry',-1380,150).outputs['Position']
    def add(a,b):return op('ADD',a,b)
    def mul(a,b):return op('MULTIPLY',a,b)
    def bell(cx,cy,cz,sx,sy,sz):
        q=vec('SUBTRACT',P,(cx,cy,cz))
        q=vec('MULTIPLY',q,(1/sx,1/sy,1/sz))
        d=vec('DOT_PRODUCT',q,q)
        return op('SUBTRACT',1,d,cl=True)
    hall=bell(4,112,21,94,54,37)
    outer=bell(62,181,36,97,52,61)
    # Pattern perpendicular to the rays, cut into streaks by the grilles.
    y=vec('DOT_PRODUCT',P,(-.346,.934,0))
    z=vec('DOT_PRODUCT',P,(-.145,-.054,.994))
    a=node('CombineXYZ',-840,350)
    inp(a,0,mul(y,.113));inp(a,1,mul(z,.249));inp(a,2,.32)
    f=st.fbm(a.outputs[0],.97,2.3,0,300,.57)
    window=op('MULTIPLY',op('SUBTRACT',f,.467),6.7,cl=True)
    window=mul(window,window)
    mask=mul(add(hall,mul(.65,outer)),window)
    layer=st.fbm(P,.058,2.5,220,140,.54)
    mask=mul(mask,add(.48,mul(.95,layer)))
    vol=node('VolumePrincipled',820,120)
    inp(vol,'Color',(.98,.756,.447,1));inp(vol,'Anisotropy',.49)
    inp(vol,'Density',mul(.00395,mask));inp(vol,'Emission Color',(1,.577,.217,1));inp(vol,'Emission Strength',mul(.00415,mask))
    out=node('OutputMaterial',1140,160);inp(out,'Volume',vol.outputs[0])
    import storm
    storm._layout(mat,out)
    g=st.Mesh();g.box((25,143,42),(306,206,132),mat);g.finish('湿空气 • 金尘')
    # Airborne seeds and flecks of gilding. Batched into independently movable eddies.
    rng=random.Random(1313)
    speck=st.surface('飞絮 • 日华',(.92,.55,.197),.44,.31,1.,0,light=1.65)
    for k in range(8):
        g=st.Mesh()
        for j in range(153):
            x=rng.uniform(-22,32);y=rng.uniform(76,163);z=rng.uniform(6.9,41)
            r=rng.uniform(.003,.034)*(.36+abs(sin(x*.34+y*.5))*.69)
            t=rng.random()*tau
            a=g.verts([(x+r*cos(t),y+r*sin(t),z),(x,y,z+r*1.16),
                       (x-r*cos(t),y-r*sin(t),z),(x+.23*r,y+r*.52,z-r*.92)])
            g.face((a,a+1,a+2,a+3),speck)
        ob=g.finish('斜阳 • 飞絮')
        for j in range(11):
            t=j*3
            ob.location=(.8*cos(t*.72+k)-.71*(t-11),.64*sin(t*.95+k*3)+.116*(t-11),.36*sin(j*2.21+k))
            ob.keyframe_insert('location',frame=1+72*j)
    # The gate wall is faced in glazed brick and inset with stepped bronze tracery.
    g=st.Mesh()
    for sign in [-1,1]:
        for sg in [-1,1]:
            for i in range(31):
                h=6.57+i*1.37
                left=sqrt(max(0,22.08**2-(h-26)**2))
                if left<24:g.beam((7+sg*left,145+sign*1.177,h),(7+sg*24.3,145+sign*1.177,h),.043,.04,st.bronze)
                for u in [13+(i%2)*1.8,16.6+(i%2)*1.8,20.2+(i%2)*1.8,23.8+(i%2)*1.8]:
                    if u*u+(h-25.315)**2>23.01**2:
                        g.box((7+sg*u,145+sign*1.178,h+.68),(.051,.04,1.36),st.bronze)
            for X,Z in [(16.62,43.8),(16.62,9.1)]:
                if Z<10:X+=1.5
                for w,r,m in [(2.4,.15,st.bronze),(2.15,.061,st.gold),(1.89,.087,st.teak),(1.77,.035,st.gold)]:
                    g.tube([(7+sg*X+w*cos(j*tau/48),145+sign*1.33,Z+w*sin(j*tau/48)) for j in range(49)],r,m)
                for k in range(10):
                    pts=[]
                    for j in range(17):
                        a=(j/16+k)*tau/10
                        w=.35+1.18*sin(j*pi/16)**.7
                        pts.append((7+sg*X+w*cos(a),145+sign*1.34,Z+w*sin(a)))
                    g.tube(pts,.065,st.gold,6)
    g.finish('月洞 • 砖缝与宝相花')
