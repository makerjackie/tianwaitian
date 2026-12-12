"""Huangshan granite massifs beyond the cloud sea. No camera or world edits."""
from math import sin, cos, tau, exp, hypot
from random import Random
import bpy
from mathutils import Vector as V
from mathutils.noise import noise


# x, y, bare summit, shoulder radii, bearing of joint planes, number of pines.
# Two staggered ridges behind the southward reverse angle and a wide window
# towards the dawn. Nothing grows in or directly under the temple precinct.
_MASSIFS = (
    (-191,  74,  42, 23, 16, -.70, 4),
    (-247, 135,  77, 36, 23, -.53, 4),
    (-358,  26, 114, 45, 29, -.24, 2),
    (-418,  47,  68, 26, 20, -.24, 0),
    (-183, 281,  37, 25, 18,  .37, 2),
    (-243, 453, 118, 51, 31,  .32, 1),
    (-168, 468,  68, 32, 21,  .47, 0),
    ( -90, 400,  58, 28, 17, -.22, 4),
    ( -43, 416,  24, 16, 12, -.22, 1),
    (  72, 548,  49, 35, 24,  .08, 0),
    ( 127, 555,  74, 32, 19,  .17, 0),
    ( 287,  66,  28, 20, 17,  .80, 2),
    ( 428,  13,  85, 41, 29,  .55, 1),
    ( 477,  52,  63, 25, 19,  .51, 0),
    ( 335,-192,  47, 22, 18, -.72, 1),
    (  64,-291,  23, 21, 14,  .33, 1),
    (-148,-204,  57, 32, 21, -.36, 3),
    (-317,-351, 120, 52, 33, -.48, 1),
    (-383,-322,  77, 29, 25, -.48, 0),
    (-427,-296,  42, 26, 15, -.36, 0),
)

# Cloud-scatter colour in scene-linear RGB. The lowest rocks dissolve into
# the cloud bank first, with stronger silhouette retention on the upper faces.
AIR = (.274, .366, .470, 1.)
HAZE_PER_METRE = .00162


def _material(pine):
    mat = bpy.data.materials.new('远山 • 松影' if pine else '远山 • 花岗岩')
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()

    def new(kind, x, y, **settings):
        n = tree.nodes.new('ShaderNode' + kind)
        n.location = (x, y)
        for k, v in settings.items():
            setattr(n, k, v)
        return n

    def put(n, key, value):
        if hasattr(value, 'bl_idname'):
            tree.links.new(value, n.inputs[key])
        else:
            n.inputs[key].default_value = value

    def math(op, a, b, x, y, clamp=False):
        n = new('Math', x, y, operation=op, use_clamp=clamp)
        put(n, 0, a)
        put(n, 1, b)
        return n.outputs[0]

    def fbm(q, scale, detail, x, y):
        n = new('TexNoise', x, y)
        put(n, 0, q)
        put(n, 'Scale', scale)
        put(n, 'Detail', detail)
        put(n, 'Roughness', .63)
        return n.outputs['Fac']

    geo = new('NewGeometry', -1640, 0)
    position = geo.outputs['Position']
    rock = new('BsdfPrincipled', 130, 80)
    put(rock, 'Roughness', .88)
    put(rock, 'Specular IOR Level', .19)
    if pine:
        colour = (.019, .046, .035, 1.)
    else:
        # Rain-darkened joints, bleached dry slabs and olive moss on shelves.
        p = new('VectorMath', -1430, 345, operation='MULTIPLY')
        put(p, 0, position)
        put(p, 1, (1.1, 1., .21))
        stains = fbm(p.outputs[0], .21, 4., -1200, 420)
        grain = fbm(position, 1.3, 3., -1200, 139)
        value = math('ADD', math('MULTIPLY', stains, .76, -947, 462),
                     math('MULTIPLY', grain, .24, -947, 237), -743, 397)
        c = new('ValToRGB', -550, 440)
        put(c, 0, value)
        ramp = c.color_ramp
        ramp.elements.remove(ramp.elements[1])
        for i, (offset, rgb) in enumerate((
                (.24, (.023,.034,.034)), (.43, (.069,.081,.081)),
                (.56, (.168,.166,.147)), (.71, (.309,.286,.236)))):
            el = ramp.elements.new(offset) if i else ramp.elements[0]
            el.position = offset
            el.color = (*rgb, 1.)
        slope = new('SeparateXYZ', -1210, -131)
        put(slope, 0, geo.outputs['Normal'])
        moss = math('MULTIPLY', math('SUBTRACT',
                    math('ADD', slope.outputs[2], stains, -939, -48),
                    1.03, -730, -37), 2.9, -543, -37, True)
        mix = new('MixRGB', -188, 390)
        put(mix, 0, moss)
        put(mix, 1, c.outputs[0])
        put(mix, 2, (.049,.074,.045,1.))
        colour = mix.outputs[0]
        bump = new('Bump', -188, 46)
        put(bump, 'Strength', .55)
        put(bump, 'Distance', .52)
        put(bump, 'Height', value)
        put(rock, 'Normal', bump.outputs[0])
    put(rock, 'Base Color', colour)
    cam = new('CameraData', -1190, -466)
    alt = new('SeparateXYZ', -1390, -733)
    put(alt, 0, position)
    density = math('MULTIPLY', cam.outputs['View Distance'], HAZE_PER_METRE, -982, -445)
    foot = math('MULTIPLY', math('SUBTRACT', 21., alt.outputs[2], -1176, -711),
                .028, -958, -673, True)
    strength = math('ADD', density, foot, -722, -471)
    attenuation = math('POWER', .36787944, strength, -495, -461)
    amount = math('SUBTRACT', 1., attenuation, -246, -421, True)
    haze = new('Emission', 138, -349)
    put(haze, 'Color', AIR)
    mix = new('MixShader', 495, 77)
    put(mix, 0, amount)
    put(mix, 1, rock.outputs[0])
    put(mix, 2, haze.outputs[0])
    put(new('OutputMaterial', 755, 70), 0, mix.outputs[0])
    mat.diffuse_color = (.06,.12,.092,1.) if pine else (.19,.232,.264,1.)
    return mat


class _Batch:
    def __init__(self):
        self.xyz = []
        self.faces = []

    def ring(self, points, stitch=True):
        count = len(points)
        k = len(self.xyz)
        self.xyz.extend(points)
        if stitch:
            for j in range(count):
                a, b = k+j, k+(j+1)%count
                self.faces.append((a-count, b-count, b, a))
        return k

    def cap(self, top, count):
        k = len(self.xyz)
        self.xyz.append(top)
        for i in range(count):
            self.faces.append((k-count+i, k-count+(i+1)%count, k))

    def finish(self, label, collection, material):
        data = bpy.data.meshes.new(label)
        data.from_pydata(self.xyz, [], self.faces)
        data.materials.append(material)
        data.polygons.foreach_set('use_smooth', [True]*len(self.faces))
        data.update()
        ob = bpy.data.objects.new(label, data)
        collection.objects.link(ob)
        return ob


def _outcrop(mesh, rng, x, y, h, rx, ry, bearing, main=False):
    """Worn, jointed granite dome. Ring radii include slanted fault steps.

    Multiple contacting buttresses are placed on the same ridge azimuth.
    The vertical splitting lines are tied to the rock, never camera-facing.
    """
    u = rng.uniform
    n, rows = (44, 29) if main else (22, 16)
    ca, sa = cos(bearing), sin(bearing)
    skew = u(-.35,.35)
    lean = u(-.46,.44)
    slope = u(-.33,.33)
    phase = u(0, tau)
    exponent = u(.58,.92)
    cuts = [(u(0,tau), u(.06,.16), u(.09,.24), u(-.11,.11))
            for _ in range(8 if main else 5)]
    seams = [(u(.15,.87),u(.059,.145),u(-.16,.16)) for _ in range(3)]
    seats = []
    angular = []
    for i in range(n):
        a = tau*(i + u(-.20,.20))/n
        cx, sy = cos(a), sin(a)
        # Rounded rectangle cross section, undulating along fracture lines.
        bx = (1 if cx >= 0 else -1)*abs(cx)**exponent
        by = (1 if sy >= 0 else -1)*abs(sy)**exponent
        r = 1+.075*sin(3*a+phase)+.052*cos(5*a-2*phase)+.036*sin(9*a+phase)
        angular.append((a,bx,by,r))
    for j in range(rows):
        # Denser sampling at the shoulder transition.
        t = 1-(1-j/rows)**1.42
        z = -29+(h+29)*t
        profile = (1.29 - .49*t + .056*sin(8*t+phase)) * (1-t**6)**.34
        row = []
        for a, bx, by, corner in angular:
            faults = 1.
            for az, width, depth, drift in cuts:
                da = (a-az+drift*t+tau*.5)%tau - tau*.5
                faults -= depth*exp(-(da/width)**2)
            for level, step, tilt in seams:
                f = (t-level+tilt*bx+.026*sin(3*a+phase))/.04
                faults -= step * min(1.,max(0.,f))
            raw_x = rx*(bx*profile+lean*t)
            raw_y = ry*(by*profile+skew*t)
            ax, ay = x + ca*raw_x-sa*raw_y, y + sa*raw_x+ca*raw_y
            sculpt = (.13*noise((ax*.083,ay*.083,z*.033)) +
                      .065*noise((ax*.24,ay*.24,z*.146)) +
                      .025*noise((ax*.64,ay*.64,z*.51)))
            r = profile*(corner*faults + sculpt)
            dx = rx*(bx*r+lean*t)
            dy = ry*(by*r+skew*t)
            p = V((x+ca*dx-sa*dy, y+sa*dx+ca*dy,
                   z + min(ry, 16)*r*(slope*bx+.094*sin(3*a+phase)+sculpt*.46)))
            row.append(p)
            if j in (rows-2, rows-3) and (len(row)-1)%3 == 0:
                seats.append((p, V((ca*bx-sa*by, sa*bx+ca*by, 0)).normalized()))
        mesh.ring(row, j>0)
    summit = V((x+ca*rx*lean-sa*ry*skew, y+sa*rx*lean+ca*ry*skew, h))
    mesh.cap(summit, n)
    return seats


def _pine(g, rng, seat, height):
    p, axis = seat
    u = rng.uniform
    up = V((0,0,1))
    side = up.cross(axis)
    p -= up*(.16*height)
    s = height
    def branch(points, radii):
        for j, (centre, r) in enumerate(zip(points, radii)):
            d = (points[min(j+1,len(points)-1)] - points[max(0,j-1)]).normalized()
            a = d.orthogonal().normalized()
            b = d.cross(a)
            g.ring([centre + s*r*(a*cos(t*tau/5) + b*sin(t*tau/5))
                    for t in range(5)], j>0)
    def tuft(c, a, b):
        # The edge is split into dark, overlapping fans rather than a sphere.
        profile = [u(.68,1.23) for _ in range(10)]
        for j,(z,k) in enumerate(((-.083,.13),(-.042,1.),(.028,.87),(.071,.44))):
            g.ring([c+s*(axis*(a*k*r*cos(i*tau/10))+side*(b*k*r*sin(i*tau/10))+
                         up*(z+u(-.021,.021))) for i,r in enumerate(profile)], j>0)
        g.cap(c+up*(s*.097),10)

    trunk = [p+s*(up*h+axis*r+side*d) for h,r,d in
             ((0.,0.,0.),(.39,.14,.05),(.61,.13,.06),(.72,.35,-.04),(.91,.44,.05))]
    branch(trunk,[.066,.042,.033,.022,.008])
    for i in range(5):
        base = trunk[min(i+1,4)]
        tip = base + s*(u(.08,.29)*axis + (-1)**i*u(.095,.28)*side + u(.06,.14)*up)
        branch([base, base.lerp(tip,.63)-up*s*.048, tip],[.022,.013,.004])
        tuft(tip,u(.18,.33),u(.16,.28))
        tuft(tip+axis*s*.19+side*s*u(-.1,.09),.14,.13)


def build_peaks():
    """Create two combined meshes in a new collection and return that collection."""
    col = bpy.data.collections.new('天际线 • 云中山骨')
    bpy.context.scene.collection.children.link(col)
    granite, trees = _Batch(), _Batch()
    for index, (x,y,h,rx,ry,bearing,count) in enumerate(_MASSIFS):
        rng = Random(1991 + 7919*index)
        u = rng.uniform
        ca, sa = cos(bearing), sin(bearing)
        seats = _outcrop(granite,rng,x,y,h,rx,ry,bearing,True)
        shelves = []
        for j in range(6 if h>45 else 4):
            a = j*2.39996 + u(-.4,.4)
            dx, dy = rx*cos(a)*u(.58,1.08), ry*sin(a)*u(.64,1.03)
            px, py = x + ca*dx-sa*dy, y + sa*dx+ca*dy
            hh = h*u(.48,.96) if j != 1 else h*u(.88,1.03)
            r = u(.24,.48)
            pts = _outcrop(granite,rng,px,py,hh,rx*r,ry*u(.36,.69),bearing+u(-.17,.17))
            shelves.extend(pts)
        positions = []
        for j in range(count):
            candidates = seats if j==0 else shelves
            for _ in range(20):
                p, d = rng.choice(candidates)
                if all((p-v).length > 6 for v in positions):
                    break
            positions.append(p.copy())
            _pine(trees,rng,(p.copy(),d),u(4.1,8.6))
    granite.finish('西海 • 崖壁与岩脊',col,_material(False))
    trees.finish('山巅 • 风剪松',col,_material(True))
    return col
