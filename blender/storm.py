"""Cloud sea for Tianwaitian. All clouds are volumes, measured in metres.
The lower displaced scattering surface is still built separately by cloudbank.
"""
import bpy

SUN = (.934, .346, .155)


def build(st):
    """Replace stage.clouds after the animated sky is set up."""
    n, inp, op, vec = st.node, st.inp, st.op, st.vec
    material = bpy.data.materials.new('云海 • 风卷重岚')
    st.tree(material)

    def add(a,b):
        return op('ADD',a,b)
    def sub(a,b):
        return op('SUBTRACT',a,b)
    def mul(a,b):
        return op('MULTIPLY',a,b)
    def absolute(v):
        return op('ABSOLUTE',v)
    def smooth(v,lo,hi,a=0.,b=1.,label=''):
        c=n('MapRange',0,0,clamp=True,interpolation_type='SMOOTHSTEP')
        c.label=label
        for k,t in enumerate((v,lo,hi,a,b)):
            inp(c,k,t)
        return c.outputs[0]
    def xyz(x,y,z):
        c=n('CombineXYZ',0,0)
        for i,v in enumerate((x,y,z)):
            inp(c,i,v)
        return c.outputs[0]
    def parts(p):
        c=n('SeparateXYZ',0,0)
        inp(c,0,p)
        return tuple(c.outputs[i] for i in range(3))
    def noise(p,scale,detail,label):
        f=st.fbm(p,scale,detail,0,0,.55)
        f.node.label=label
        return f
    def sample(p,metres):
        return vec('ADD',p,tuple(metres*d for d in SUN))

    # Inverse advection. The small scale field turns faster than the large
    # swells. Cross-coupled horizontal and vertical shears roll the interior
    # in the XZ plane. Their Y phase varies continuously along the cloud bank.
    seconds=n('Value',0,0)
    seconds.label='镜头秒数'
    t=seconds.outputs[0]
    t.driver_add('default_value').driver.expression='(frame-1.0)/24.0'
    P=n('NewGeometry',0,0).outputs['Position']
    x,y,z=parts(P)
    flow=vec('ADD',P,xyz(mul(t,.76),mul(t,-.19),mul(t,-.034)))
    u,v,w=parts(flow)
    swell=noise(flow,.0092,2.4,'云涌 • 110m')
    phase=add(mul(v,.037),mul(swell,6.4))
    spin=add(add(mul(w,.224),phase),mul(t,.377))
    curl=sub(add(mul(u,.151),mul(v,.081)),mul(t,.426))
    dx=mul(op('SINE',spin),3.04)
    dz=mul(op('SINE',curl),-2.85)
    dy=mul(op('COSINE',add(mul(u,.108),spin)),1.54)
    roll=vec('ADD',flow,xyz(dx,dy,dz))
    puff=noise(roll,.057,4.5,'涡旋 • 22m')
    # This faster shear pulls wisps off the sun-facing edge of individual puffs.
    fine=vec('ADD',roll,xyz(mul(t,.48),mul(sub(puff,.5),6.7),mul(t,-.345)))
    detail=noise(fine,.159,1.9,'碎絮 • 6m')
    ridges=sub(.151,absolute(sub(detail,.478)))
    h=add(mul(sub(swell,.5),47.5),mul(sub(puff,.499),39.))
    h=add(h,mul(ridges,12.7))

    # The visible banks rise on each side of the bridge and behind the gate.
    # Clearance is set in world space, independent of the camera and the wind.
    mid=smooth(y,-14.,9.,-15.6,7.8,'飞越凭栏')
    across=absolute(sub(x,mid))
    sides=smooth(across,9.,34.,0.,1.,'玉带桥 • 两翼')
    rear=smooth(y,165.,208.,0.,1.,'天门 • 远云')
    h=add(h,add(-5.02,add(mul(sides,3.51),mul(rear,5.95))))
    h=add(h,mul(mul(rear,sides),1.34))
    # Rain reaches the rock under the bridge, but cannot overtop the gallery.
    # An irregular upper limit avoids a clipped horizontal volume boundary.
    top=add(-1.46,add(mul(sides,15.4),mul(rear,15.)))
    hall=mul(smooth(y,69.,85.),smooth(y,166.,183.,1.,0.))
    hall=mul(hall,smooth(absolute(sub(x,7.)),142.,168.,1.,0.))
    terrace=mul(smooth(absolute(sub(x,133.5)),25.,47.,1.,0.),
                smooth(absolute(sub(y,270.)),24.,44.,1.,0.))
    top=op('MINIMUM',top,sub(28.,mul(hall,24.55)))
    top=op('MINIMUM',top,sub(28.,mul(terrace,22.9)))
    top=add(top,mul(sub(detail,.5),2.07))
    # Smooth minimum over the top 3.8m, easing the crest into the air.
    blend=smooth(sub(h,top),-1.9,1.9)
    h=add(h,mul(sub(top,h),blend))
    depth=sub(h,z)
    cover=smooth(depth,-.92,3.66,0.,1.,'雾缘 • 消散')
    # Even when a trough passes the rock, the deep layer stays optically thick.
    floor=smooth(z,-15.4,-6.8,1.,0.,'云根 • 遮蔽底层')
    density=op('MAXIMUM',cover,floor)

    # Two directional samples measure light intercepted by the billow and
    # small-scale wisps separately. The rim is warmer than the dense interior.
    occluder=noise(sample(roll,5.24),.057,3.5,'向阳 • 主体遮蔽')
    filament=noise(sample(fine,1.84),.159,1.4,'向阳 • 云缘遮蔽')
    facing=add(mul(sub(puff,occluder),3.73),mul(sub(detail,filament),1.43))
    edge=smooth(depth,-.67,4.8,1.,0.,'薄云透光')
    shade=add(add(.355,facing),mul(edge,.154))
    lit=st.ramp(shade,[(0.,(.029,.071,.207)),(.32,(.096,.184,.393)),
                       (.54,(.49,.552,.732)),(.75,(1.36,1.03,.679)),
                       (1.,(3.4,2.08,.91))])
    vol=n('VolumePrincipled',0,0)
    inp(vol,'Density',mul(density,.35))
    inp(vol,'Color',(.91,.926,1,1))
    inp(vol,'Anisotropy',.548)
    inp(vol,'Emission Color',lit)
    inp(vol,'Emission Strength',mul(density,add(.111,mul(edge,.076))))
    out=n('OutputMaterial',0,0)
    inp(out,'Volume',vol.outputs[0])
    _layout(material,out)
    g=st.Mesh()
    g.box((0,118,-26),(1530,1530,116),material)
    g.finish('流云 • 1530m')
    _distant(st)


def _layout(mat,out):
    depths={}
    def walk(n,d):
        if depths.get(n,-1)>=d:
            return
        depths[n]=d
        for s in n.inputs:
            for link in s.links:
                walk(link.from_node,d+1)
    walk(out,0)
    rows={}
    for node in mat.node_tree.nodes:
        d=depths.get(node,0)
        node.location=(460-260*d,rows.get(d,460))
        rows[d]=node.location.y-(590 if node.type=='TEX_NOISE' else 375)


def _distant(st):
    """Keep the established outer cumulus banks and distance-dependent haze."""
    tree,node,inp,vec,op,fbm,Mesh=st.tree,st.node,st.inp,st.vec,st.op,st.fbm,st.Mesh
    # Lofted banks of cumulus leaving a clear flight corridor.
    mat=bpy.data.materials.new('高积云 • cumulus');tree(mat)
    pos=node('TexCoord',-1230,120).outputs['Generated']
    r=vec('DISTANCE',pos,(.5,.5,.5),-690,160);f=fbm(pos,6,6,-700,-40)
    d=op('MULTIPLY',op('SUBTRACT',op('MINIMUM',op('MULTIPLY',f,.59,-510,55),.448,-340,145),r,-230,90),12,-30,50,True)
    v=node('VolumePrincipled',430,90);inp(v,'Density',op('MULTIPLY',d,.038,125,120));inp(v,'Anisotropy',.44)
    inp(v,'Color',(1,.993,.984,1));inp(v,'Emission Color',(.44,.60,.935,1));inp(v,'Emission Strength',op('MULTIPLY',d,.016,132,-100))
    out=node('OutputMaterial',790,0);inp(out,'Volume',v.outputs[0])
    for i,(x,y,z,w,l,h) in enumerate([(-245,65,21,200,245,140),(-191,272,34,240,263,201),(20,465,3,351,231,115),(116,-187,29,265,192,192),(-248,-160,13,290,241,139),
    (413,237,4,230,131,97),(341,313,12,205,182,117),(283,418,19,166,121,102),
    (467,126,5,184,211,90),(511,31,7,175,170,61),(360,-88,8,182,126,104),
    (266,-135,4,170,147,85),(146,-236,8,136,120,109),(6,-194,15,191,116,123),
    (-126,-241,2,176,176,148),(-365,-106,9,168,171,100),(-360,82,7,217,185,145)]):
        g=Mesh();g.box((0,0,0),(w,l,h),mat);ob=g.finish('云峰 %02d'%i);ob.location=(x,y,z)
        ob.keyframe_insert('location',frame=1);ob.location.x-=10;ob.keyframe_insert('location',frame=720)
    m=bpy.data.materials.new('晨霭 • air');tree(m)
    v=node('VolumePrincipled',0,0);# Increasing extinction beyond the temple dissolves the limit of the cloud field.
    view=node('CameraData',-1030,130).outputs['View Distance']
    far=op('MULTIPLY',op('SUBTRACT',view,145,-842,130),.00284,-647,130,True)
    fade=op('MULTIPLY',op('MULTIPLY',far,far,-482,110),.0064,-312,120)
    inp(v,'Density',op('ADD',fade,.0016,-164,110));inp(v,'Anisotropy',.38);inp(v,'Color',(.46,.665,.998,1))
    inp(v,'Emission Strength',op('ADD',op('MULTIPLY',fade,.454,-344,-180),.000189,-154,-188));inp(v,'Emission Color',(.294,.524,1.01,1));out=node('OutputMaterial',420,0);inp(out,'Volume',v.outputs[0])
    g=Mesh();g.box((0,95,87),(1480,1480,302),m);g.finish('湿空气')
