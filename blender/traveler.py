"""A rear/three-quarter hero for the cloud terraces. Local units are metres.
The figure looks along +Y. Wind is local -X. No dependency on a bake, frame
handler or external file. Use build_traveler() after creating the scene.
"""
from math import cos, sin, pi, exp, sqrt
import bpy
from mathutils import Vector as V

TAU = 2*pi


def _clamp(x):
    return min(1., max(0., x))


def _smooth(x):
    x = _clamp(x)
    return x*x*(3.-2.*x)


def _sample(nodes, u):
    """Catmull-Rom interpolation of arbitrary sections, including widths."""
    q = _clamp(u)*(len(nodes)-1)
    i = min(len(nodes)-2, int(q))
    t = q-i
    a, b, c, d = nodes[max(0, i-1)], nodes[i], nodes[i+1], nodes[min(i+2, len(nodes)-1)]
    return tuple(b + .5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*(b-c)-a+d)))
                 for a,b,c,d in zip(a,b,c,d))


def _material(label, rgb, rough=.55, metal=0., fabric=False):
    name = 'TWT.Traveler.' + label
    old = bpy.data.materials.get(name)
    if old:
        return old
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    tree = m.node_tree
    bs = tree.nodes.get('Principled BSDF')
    for key,value in [('Base Color', (*rgb, 1)), ('Roughness', rough), ('Metallic', metal),
                      ('Sheen Weight', .19 if fabric else 0.),
                      ('Sheen Roughness', .55), ('Specular IOR Level', .29)]:
        socket = bs.inputs.get(key)
        if socket is not None:
            socket.default_value = value
    if fabric:
        tex = tree.nodes.new('ShaderNodeTexCoord')
        noise = tree.nodes.new('ShaderNodeTexNoise')
        bump = tree.nodes.new('ShaderNodeBump')
        tex.location, noise.location, bump.location = (-840, -240), (-600, -230), (-330, -210)
        noise.inputs['Scale'].default_value = 360
        noise.inputs['Detail'].default_value = 1.2
        bump.inputs['Strength'].default_value = .13
        bump.inputs['Distance'].default_value = .00031
        tree.links.new(tex.outputs['Object'], noise.inputs['Vector'])
        tree.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'], bs.inputs['Normal'])
    return m


def build_traveler(name, origin, yaw=0.0, scale=1.0, tone='ivory'):
    """Return one transformable root. The ground contact is at local z=0."""
    if tone not in ('jade', 'ivory'):
        raise ValueError("tone must be 'ivory' or 'jade'")
    jade = tone == 'jade'
    cloak = _material(tone + '.silk', (.098,.247,.241) if jade else (.79,.755,.649), .53, fabric=True)
    facing = _material(tone + '.facing', (.193,.382,.35) if jade else (.622,.671,.61), .47, fabric=True)
    sash = _material(tone + '.sash', (.038,.113,.125) if jade else (.263,.342,.342), .44, fabric=True)
    trim = _material('silk thread', (.54,.37,.152), .40, .37)
    lining = _material('unbleached linen', (.84,.793,.681), .65, fabric=True)
    skin = _material('skin', (.465,.256,.152), .59)
    hair = _material('ink', (.012,.008,.007), .42)
    lock = _material('warm ink', (.026,.017,.013), .45)
    stone = _material('nephrite', (.269,.455,.363), .25)
    sole = _material('cloth slippers', (.036,.03,.022), .74)

    collection = bpy.context.collection or bpy.context.scene.collection
    root = bpy.data.objects.new(name, None)
    collection.objects.link(root)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = .18
    root.location = origin
    root.rotation_euler[2] = yaw
    root.scale = (scale,)*3
    root['costume'] = tone

    def grid(label, mats, rings, sides, point, bands=None, loop=True, flip=False, caps=False):
        """point() gives xyz or xyz, dx,dy,dz,phase. Two additive keys make
        a travelling wave instead of oscillating every part at once."""
        verts, faces, slots, waves = [], [], [], []
        for i in range(rings):
            for j in range(sides):
                p = point(i/(rings-1), j/(sides if loop else sides-1))
                if len(p) > 3:
                    waves.append((len(verts), p[3:6], p[6]))
                verts.append(p[:3])
        for i in range(rings-1):
            idx = bands(i, rings-1) if bands else 0
            for j in range(sides if loop else sides-1):
                a = i*sides+j
                b = i*sides+(j+1)%sides
                faces.append((a,b,b+sides,a+sides))
                slots.append(idx)
        if caps:
            faces.extend([tuple(reversed(range(sides))), tuple(range(len(verts)-sides,len(verts)))])
            slots.extend((0,0))
        if flip:
            faces = [f[::-1] for f in faces]
        mesh = bpy.data.meshes.new(name+'.'+label)
        mesh.from_pydata(verts, [], faces)
        for m in mats:
            mesh.materials.append(m)
        for poly,k in zip(mesh.polygons, slots):
            poly.use_smooth = True
            poly.material_index = k
        mesh.update()
        ob = bpy.data.objects.new(mesh.name, mesh)
        collection.objects.link(ob)
        ob.parent = root
        if waves:
            ob.shape_key_add(name='Basis', from_mix=False)
            for key,fn,expr in (('Breeze', cos, '.68*sin(frame*.067)+.27*sin(frame*.118+.51)'),
                                ('Wake', sin, '.68*cos(frame*.067)+.27*cos(frame*.118+.51)')):
                sk = ob.shape_key_add(name=key, from_mix=False)
                sk.slider_min = -1.
                for n,vec,phase in waves:
                    sk.data[n].co = V(verts[n])+V(vec)*fn(phase)
                sk.driver_add('value').driver.expression = expr
        return ob

    def oval(label, mat, center, radii, grooves=0, sides=32):
        def pt(t, u):
            z = (t-.5)*(pi-.01)
            a = TAU*u
            r = cos(z)*(1+.012*sin(grooves*a+z) if grooves else 1)
            return (center[0]+r*radii[0]*cos(a), center[1]+r*radii[1]*sin(a),
                    center[2]+radii[2]*sin(z))
        return grid(label,[mat],17,sides,pt,caps=True)

    def strand(label, mat, controls, sway=0., phase=0., sides=10):
        # Parallel-transported frames keep the hair and piping smooth at bends.
        N = 5*(len(controls)-1)+1
        path = [_sample(controls,i/(N-1)) for i in range(N)]
        axis = V((1,0,0))
        frames = []
        for i, v in enumerate(path):
            d = (V(path[min(i+1,N-1)][:3])-V(path[max(i-1,0)][:3])).normalized()
            if abs(axis.dot(d))>.999:
                axis = d.orthogonal()
            axis = (axis-d*axis.dot(d)).normalized()
            frames.append((axis, d.cross(axis)))
        def pt(t,u):
            i = round(t*(N-1))
            p, (a,b) = path[i],frames[i]
            xyz = tuple(V(p[:3])+p[3]*(cos(TAU*u)*a+sin(TAU*u)*b))
            f = sway*t*t
            return xyz+(-f,-.4*f,.34*f,phase-4.6*t) if sway else xyz
        return grid(label,[mat],N,sides,pt,caps=True)

    for s in [-1,1]:
        oval('shoe', sole, (s*.09, .026+s*.032,.042),(.056,.133,.042))
        oval('ankle', sole, (s*.09,-.002+s*.032,.106),(.05,.061,.083))

    # Pleated robe. The bias-cut portion trails on the paving to the left.
    # Hem displacement is primarily horizontal, preserving foot contact.
    def skirt(t,u):
        a = u*TAU
        x,y = cos(a),sin(a)
        fall = 1-t
        trail = max(0.,-.82*x-.572*y)**3
        hem = _smooth((.28-t)/.28)
        z0 = .048 + .008*sin(6*a+1.2)+.007*cos(11*a)-.021*trail
        z = z0 + (1.092-z0)*t
        folds = (.015*sin(9*a+1.05*t)+.009*cos(16*a-.6*t)+.005*sin(27*a+1.7*t))
        rip = folds*(.31+.69*fall)+.005*sin(13*a+t*4)
        lift = trail*hem
        rx = .154+.046*_smooth(fall*4)+.103*fall**2 + rip
        ry = .113+.038*_smooth(fall*4)+.084*fall**2 + rip
        drape = .43*lift + .078*trail*fall**2
        return (x*rx-.074*fall**2-drape,
                y*ry-.032*fall**2-.46*drape,
                z, -(.022+.053*trail)*fall**1.6, .018*y*fall**2,
                .006*lift, -3.3*fall+.44*sin(3*a))
    grid('pleated train',[cloak,facing,trim],57,144,skirt,
         lambda i,n:1 if i<2 else 2 if i==2 else 0)
    # Subtle silver-gold cord just clear of the hem, following the same waves.
    def edge(t,u):
        a=TAU*t
        x,y,z,*motion=skirt(.037,u)
        return (x+.0027*cos(a)*cos(u*TAU),y+.0027*cos(a)*sin(u*TAU),z+.0027*sin(a),*motion)
    grid('hem thread',[trim],7,144,edge)

    torso = [(1.027,.151,.112,0), (1.087,.149,.111,0), (1.136,.158,.119,.002),
             (1.23,.174,.123,.009),(1.34,.198,.115,.009),(1.405,.196,.099,.004),
             (1.444,.137,.079,0),(1.466,.064,.061,.002)]
    def coat(t,u):
        z,rx,ry,cy = _sample(torso,t)
        a = TAU*u
        f = (.006*cos(9*a+3*t)+.003*sin(19*a-5*t))*(1-t)
        return (cos(a)*(rx+f),cy+sin(a)*(ry+f),z)
    grid('blouse',[cloak],40,92,coat,caps=True)

    def band(label, mat, z0,z1,rx,ry,slant):
        def pt(t,u):
            a=u*TAU
            f=.0024*sin(4*a+5*t)+.002*sin(12*t)
            return (cos(a)*(rx+f),sin(a)*(ry+f),z0+t*(z1-z0)+slant*cos(a)+.004*sin(3*a))
        grid(label,[mat],17,96,pt)
    band('wrapped belt',sash,1.036,1.115,.162,.124,-.008)
    band('lower piping',trim,1.042,1.046,.165,.127,-.008)
    band('upper piping',trim,1.106,1.11,.165,.127,-.008)
    band('woven tie',facing,1.065,1.083,.167,.129,.011)
    oval('knot',facing,(-.064,-.124,1.076),(.04,.023,.03),12)
    oval('tie clasp',stone,(-.064,-.145,1.076),(.015,.005,.015))

    # Wide sleeves: top seam follows the bent forearm, bottom seam hangs
    # apart from it. Front ends come together around the hidden hands.
    sleeve = [(.126,.045,1.444,-.057,1.318,.051),
              (.18,.064,1.42,-.086,1.244,.064),
              (.214,.093,1.35,-.114,1.062,.078),
              (.236,.138,1.246,-.126,.895,.085),
              (.242,.186,1.182,-.109,.767,.085),
              (.219,.232,1.16,-.061,.666,.082),
              (.178,.276,1.17,.048,.618,.079),
              (.117,.312,1.185,.168,.638,.076),
              (.073,.331,1.193,.249,.68,.072)]
    for s in [-1,1]:
        def sleeve_pt(t,u):
            x,yt,zt,yb,zb,w = _sample(sleeve,t)
            a=TAU*u
            h=.5+.5*sin(a)
            drop=(1-h)*_smooth(2*t)
            f=.008*sin(7*a+5*t)+.005*sin(11*a-3*t)
            return (s*(x+cos(a)*(w+f))-.026*drop,
                    yb+(yt-yb)*h+.38*f, zb+(zt-zb)*h+.012*s*t,
                    -.022*drop,-.013*drop,.005*drop,.5*s-3*drop)
        grid('flowing sleeve',[cloak,facing,trim],49,64,sleeve_pt,
             lambda i,n:2 if i in [n-5,n-2] else 1 if i>n-6 else 0,flip=s==1,caps=True)
        oval('inner cuff',lining,(s*.062,.278,1.122+s*.012),(.085,.069,.054))

    oval('neck',skin,(0,.013,1.493),(.051,.055,.087))
    band('inner collar',lining,1.43,1.502,.068,.067,.002)
    band('folded collar',facing,1.425,1.485,.08,.078,-.004)
    for s in [-1,1]:
        lapel=[(s*.065,.031,1.497), (s*.069,.084,1.431), (s*.041,.127,1.349),
               (-s*.025,.14,1.262),(-s*.09,.11,1.185),(-s*.139,.064,1.101)]
        def collar_pt(t,u):
            x,y,z=_sample(lapel,t)
            return (x+s*(u-.5)*.043, y+.005*sin(u*pi)+s*.003,z-(u-.5)*.021)
        grid('cross collar',[facing,lining],28,9,collar_pt,lambda i,n:0,loop=False,flip=s==1)

    # Cheek and jaw profile with a quiet, slightly raised chin.
    profile=[(1.504,.019,.026,.068),(1.521,.046,.066,.032),
             (1.565,.066,.085,.018),(1.609,.071,.089,.015),
             (1.661,.069,.082,.013),(1.701,.051,.062,.008),(1.715,.005,.008,.006)]
    def face(t,u):
        z,rx,ry,c=_sample(profile,t)
        a=u*TAU
        x=rx*cos(a)
        nose=.016*exp(-(x/.010)**2-((z-1.571)/.024)**2)
        return (x,c+ry*sin(a)+(nose if sin(a)>0 else 0),z)
    grid('profile',[skin],37,64,face,caps=True)
    for s in [-1,1]:
        oval('ear',skin,(s*.068,.009,1.573),(.012,.014,.023),sides=16)
        strand('brow',hair,[(s*.011,.104,1.612,.0014),(s*.032,.095,1.616,.0025),
                            (s*.047,.084,1.613,.0004)])
        strand('eyelid',lock,[(s*.016,.103,1.595,.0006),(s*.03,.098,1.594,.0014),
                              (s*.042,.089,1.595,.0003)])
    # Pulled-back hair with a long nape, high forehead and sideburns.
    def cap(t,u):
        a=TAU*u
        start=-.29+.72*sin(a)-.22*exp(-(sin(a)/.24)**2)
        b=start+(pi/2-.008-start)*t
        f=cos(b)*(1+.009*cos(36*a+3*b))
        return (.081*cos(a)*f,.005+.105*sin(a)*f,1.609+.116*sin(b))
    grid('swept hair',[hair],26,100,cap,caps=True)
    oval('topknot',hair,(0,-.029,1.737),(.048,.044,.043),17,56)
    oval('chignon',lock,(0,-.061,1.711),(.05,.041,.039),15,48)
    strand('pin',trim,[(-.101,-.051,1.738,.0018),(0,-.049,1.73,.0036),
                      (.091,-.047,1.723,.0047)])
    oval('pin finial',stone,(.092,-.047,1.723),(.012,.009,.009))
    for i in range(9):
        q=(i-4)/4
        strand('unbound hair',hair if i%3 else lock,
               [(q*.022,-.075,1.677,.012), (q*.041,-.085,1.56,.015),
                (q*.039-.006,-.111,1.422,.013), (q*.046-.047,-.145,1.302,.009),
                (q*.054-.129,-.166,1.212+.029*sin(i),.0047),
                (q*.058-.207,-.173,1.172+.031*cos(2*i),.0005)],.039, .25*q,8)

    def ribbon(label,mat,controls,width,amp,phase):
        def pt(t,u):
            x,y,z=_sample(controls,t)
            twist=.4+1.06*sin(7*t+phase)
            r=(u-.5)*width*(1-.17*t)
            f=amp*_smooth(t)
            return (x+r*cos(twist), y+r*sin(twist)+.002*sin(pi*u),
                    z-.72*r*cos(twist)+.013*sin(6*t+phase)*t,
                    -.89*f,-.25*f,.72*f,phase-5.3*t)
        grid(label,[mat],56,7,pt,loop=False)
    for i in range(2):
        ribbon('waist silk',facing if i else lining,
               [(-.063,-.136,1.076),(-.127,-.182,.954),(-.259,-.212,.815),
                (-.437-.036*i,-.236,.765-.062*i),(-.57+.046*i,-.269,.654-.078*i),
                (-.714+.07*i,-.25,.569-.113*i)], .046-.01*i,.071,.91*i)
        ribbon('hair tie',lining if i else sash,
               [(-.012,-.097,1.715),(-.071,-.117,1.654),(-.18,-.137,1.643-.029*i),
                (-.28,-.132,1.588-.026*i),(-.421+.052*i,-.124,1.545-.048*i)],
               .016-.003*i,.045,.58*i)
    return root
