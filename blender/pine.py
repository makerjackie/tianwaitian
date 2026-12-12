"""Wind-trained pine for the cloud terrace. All lengths in local metres.

The drawing is composed broadside from -Y. The two meshes are conventional
opaque geometry and can be instanced, mirrored, or photographed from behind.
"""
from math import cos, sin, tau
from random import Random

import bpy
from mathutils import Vector as V


def _material(title, needles=False):
    existing = bpy.data.materials.get(title)
    if existing:
        return existing
    mat = bpy.data.materials.new(title)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()

    def node(kind, x, y):
        n = tree.nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        return n

    def link(a, out, b, slot):
        tree.links.new(a.outputs[out], b.inputs[slot])

    def ramp(x, y, stops):
        n = node("ValToRGB", x, y)
        cr = n.color_ramp
        cr.elements.remove(cr.elements[1])
        for i, (pos, rgb) in enumerate(stops):
            e = cr.elements.new(pos) if i else cr.elements[0]
            e.position = pos
            e.color = (*rgb, 1.0)
        return n

    out = node("OutputMaterial", 900, 0)
    bsdf = node("BsdfPrincipled", 360, 0)
    bsdf.inputs["Roughness"].default_value = .72 if needles else .87
    bsdf.inputs["Specular IOR Level"].default_value = .21
    attr = node("Attribute", -1150, 100)
    if needles:
        # The gain from base to tip is baked into each spray, including the
        # occluded inner leaves. Backlight only bleeds faintly through the tips.
        attr.attribute_name = "pine_tint"
        attr.location = (20, 40)
        link(attr, "Color", bsdf, "Base Color")
        trans = node("BsdfTranslucent", 370, 215)
        link(attr, "Color", trans, "Color")
        mix = node("MixShader", 690, 100)
        mix.inputs[0].default_value = .14
        link(bsdf, 0, mix, 1)
        link(trans, 0, mix, 2)
        link(mix, 0, out, "Surface")
        mat.diffuse_color = (.023, .059, .039, 1)
        return mat

    # The 3D attribute is a material coordinate along each swept limb, so
    # the fissures bend with the elbow and never meet at a cylindrical seam.
    attr.attribute_name = "pine_fibre"
    noise = node("TexNoise", -930, 365)
    noise.inputs["Scale"].default_value = 4.8
    noise.inputs["Detail"].default_value = 5
    noise.inputs["Roughness"].default_value = .72
    link(attr, "Vector", noise, "Vector")
    warp = node("VectorMath", -720, 0)
    warp.operation = "SCALE"
    warp.inputs["Scale"].default_value = .092
    link(noise, "Color", warp, 0)
    coord = node("VectorMath", -530, 0)
    coord.operation = "ADD"
    link(attr, "Vector", coord, 0)
    link(warp, 0, coord, 1)
    cell = node("TexVoronoi", -335, 0)
    cell.feature = "DISTANCE_TO_EDGE"
    cell.inputs["Scale"].default_value = 6.2
    link(coord, 0, cell, "Vector")
    base = ramp(-450, 380, [
        (.23, (.018, .009, .006)), (.47, (.078, .043, .026)),
        (.59, (.153, .102, .067)), (.666, (.093, .088, .062)),
        (.745, (.245, .232, .170))])
    link(noise, "Fac", base, "Fac")
    edge = ramp(-105, 60, [
        (.007, (.10,) * 3), (.047, (.55,) * 3), (.12, (1,) * 3)])
    link(cell, "Distance", edge, "Fac")
    dye = node("MixRGB", 160, 375)
    dye.blend_type = "MULTIPLY"
    dye.inputs[0].default_value = .95
    link(base, 0, dye, 1)
    link(edge, 0, dye, 2)
    link(dye, 0, bsdf, "Base Color")
    rough = node("TexNoise", -490, -310)
    rough.inputs["Scale"].default_value = 58.
    rough.inputs["Detail"].default_value = 3.
    link(attr, "Vector", rough, "Vector")
    height = node("MixRGB", -50, -250)
    height.inputs[0].default_value = .56
    link(edge, 0, height, 1)
    link(rough, "Fac", height, 2)
    bump = node("Bump", 150, -160)
    bump.inputs["Distance"].default_value = .034
    bump.inputs["Strength"].default_value = .65
    link(height, 0, bump, "Height")
    link(bump, "Normal", bsdf, "Normal")
    link(bsdf, 0, out, "Surface")
    mat.diffuse_color = (.102, .067, .041, 1)
    return mat


class _Mesh:
    def __init__(self):
        self.verts, self.faces, self.attr = [], [], []

    def finish(self, root, label, needles=False):
        data = bpy.data.meshes.new(root.name + label)
        data.from_pydata(self.verts, [], self.faces)
        if needles:
            a = data.color_attributes.new("pine_tint", "FLOAT_COLOR", "POINT")
            a.data.foreach_set("color", self.attr)
        else:
            a = data.attributes.new("pine_fibre", "FLOAT_VECTOR", "POINT")
            a.data.foreach_set("vector", self.attr)
            data.polygons.foreach_set("use_smooth", [True] * len(self.faces))
        data.materials.append(_material("QY.Pine.Needles" if needles else "QY.Pine.Bark", needles))
        data.update()
        ob = bpy.data.objects.new(data.name, data)
        bpy.context.collection.objects.link(ob)
        ob.parent = root

    def limb(self, controls, sides=6, steps=1):
        """Tapered Catmull-Rom sweep with parallel-transported ridged rings."""
        control = [V(c) for c in controls]
        path = []
        for i, b in enumerate(control[:-1]):
            a, c, d = control[max(0, i - 1)], control[i + 1], control[min(i + 2, len(control)-1)]
            for k in range(steps):
                t = k / steps
                path.append(b + .5*t*((c-a) + t*((2*a - 5*b + 4*c - d) + t*(3*(b-c) + d-a))))
        path.append(control[-1])
        pts = [p.xyz for p in path]
        arc = 0.
        n = None
        start = len(self.verts)
        phase = start * .173
        for i, p in enumerate(pts):
            tangent = (pts[min(i+1, len(pts)-1)] - pts[max(0, i-1)]).normalized()
            if not i:
                n = tangent.orthogonal().normalized()
            else:
                arc += (p - pts[i - 1]).length
                n = (n - tangent * tangent.dot(n)).normalized()
                if n.length_squared < .01:
                    n = tangent.orthogonal().normalized()
            v = tangent.cross(n)
            r = max(.002, path[i].w)
            row = len(self.verts)
            for j in range(sides):
                ang = tau*j/sides
                a = ang + .31 * arc + .15*sin(1.3*arc)
                rad = r
                if sides >= 8:
                    rad *= (1 + .082*sin(3*ang+.7*arc+phase)
                            + .07*sin(5*ang-.9*arc) + .044*cos(8*ang+.5*arc+phase))
                if sides >= 20:
                    rad *= (1 + .045*sin(13*ang + 2*arc)
                            + .032*sin(21*ang - arc) + .026*sin(5*arc + 4*ang))
                self.verts.append(p + n*(rad*cos(a)) + v*(rad*sin(a)))
                self.attr.extend((r*cos(ang)+phase, r*sin(ang), .39*arc))
                if i:
                    k = (j+1) % sides
                    self.faces.append((row-sides+j, row-sides+k, row+k, row+j))
        self.faces.append(tuple(reversed(range(start, start+sides))))
        self.faces.append(tuple(range(row, row+sides)))

    def tuft(self, center, angle, scale, gain, rng):
        # Layering broad dark lower sprays under fine projecting needles gives
        # a broken edge and enough occlusion even in a very distant wide shot.
        for i in range(20):
            a = angle + 2.399963*i + rng.uniform(-.27, .27)
            elevation = rng.uniform(-.24, .28) if i < 7 else rng.uniform(.02, 1.19)
            u = V((cos(a), sin(a), 0))
            tip = V((cos(angle)*.058, sin(angle)*.058, .026)) + u*(.19*cos(elevation))
            tip.z += .21*sin(elevation)
            tip *= rng.uniform(.66, 1.26)*scale
            side = V((-u.y, u.x, rng.uniform(-.9, .9)))
            side *= (.036 if i < 7 else .012) * scale * rng.uniform(.65, 1.22)
            b = center + tip*rng.uniform(-.16, .07)
            j = len(self.verts)
            self.verts.extend((b-side, center+tip, b+side))
            self.faces.append((j, j+1, j+2))
            light = gain * (.62 if i < 7 else 1.) * rng.uniform(.68, 1.45)
            base = (.009*light, .024*light, .018*light, 1)
            self.attr.extend(base)
            self.attr.extend((.042*light, .090*light, .050*light, 1))
            self.attr.extend(base)


# Individual tiers undulate and split off from different sides of the elbow.
# Each row lists start, knuckle, fork, foliage centre, crown half-width & depth.
_TIERS = [
    ((.02,0,3.15), (-.76,-.28,3.96), (-.69,-.60,4.78), (-.11,-.53,5.34), 1.9,1.15),
    ((.30,0,3.82), (1.22,-.83,4.01), (2.14,-1.01,4.59), (2.66,-1.13,5.16), 2.4,1.19),
    ((2.14,-1.01,4.59), (3.28,-.83,4.44), (4.28,-.61,4.89), (4.93,-.46,5.21), 1.85,.97),
    ((.37,-.02,4.66), (1.41,.72,5.15), (2.29,1.19,5.55), (2.61,1.24,6.09), 1.88,1.31),
    ((3.37,.18,8.54), (3.05,.68,9.38), (2.04,.92,9.69), (1.71,1.08,10.28), 1.55,1.04),
    ((3.05,.68,9.38), (4.03,1.14,10.14), (4.52,1.33,10.76), (4.94,1.40,11.39), 2.16,1.21),
    ((5.45,.02,8.15), (5.46,-.32,9.19), (4.73,-.95,9.78), (4.63,-1.17,10.31), 2.16,1.30),
    ((5.46,-.32,9.19), (5.66,-.11,10.43), (5.38,-.56,11.25), (5.18,-.64,11.96), 1.93,1.28),
    ((6.81,-.15,7.89), (6.65,.26,9.66), (7.13,.18,11.96), (7.32,.03,12.68), 2.17,1.37),
    ((7.13,.18,11.96), (7.91,.22,11.81), (8.83,.49,11.61), (9.13,.66,12.04), 1.78,1.26),
    ((6.65,.26,9.66), (7.15,-.62,10.19), (7.46,-1.52,10.60), (7.51,-1.58,11.14), 2.31,1.17),
    ((7.57,.09,8.42), (8.55,1.00,9.41), (9.26,1.10,10.30), (9.75,1.21,10.97), 1.83,1.17),
    ((7.57,.09,8.42), (8.57,-.53,8.91), (9.60,-.91,9.06), (9.84,-1.02,9.71), 2.28,1.31),
    ((8.55,1.00,9.41), (9.88,.81,9.20), (11.17,.76,9.37), (11.93,.77,9.94), 1.84,1.04),
    ((9.60,-.91,9.06), (10.77,-.52,8.66), (11.91,-.35,8.30), (12.38,-.12,8.83), 1.66,.91),
]


def build_pine(name, origin, size=1.0, seed=23):
    """Link a pine to the active collection and return its transform parent."""
    rng = Random(seed)
    wood, leaves = _Mesh(), _Mesh()
    U = rng.uniform

    def joint(p, r):
        return (*p, r)

    def jitter(amp):
        return V((U(-amp, amp), U(-amp, amp), U(-amp, amp)))

    wood.limb([
        (0,0,-.43,1.26), (-.15,.06,.39,1.09), (-.26,.24,1.43,.90),
        (-.09,.19,2.32,.88), (.03,0,3.12,.79), (.30,0,3.82,.81),
        (.37,-.02,4.66,.71), (.29,-.11,5.75,.67), (.50,-.18,6.81,.77),
        (1.34,-.04,7.77,.89), (2.32,.08,8.41,.81), (3.37,.18,8.54,.69),
        (4.51,.11,8.31,.58), (5.45,.02,8.15,.54), (6.33,-.12,7.82,.49),
        (6.81,-.15,7.89,.46), (7.57,.09,8.42,.31), (8.29,.03,8.54,.18),
        (8.70,-.23,8.24,.089), (9.1,-.28,8.22,.018)], 48, 5)
    for i in range(9):
        a = tau*i/9 + U(-.2, .2)
        direction = V((cos(a), sin(a), 0))
        pts = [joint(V((-.17,.08,U(.73, 1.78))), U(.32,.49))]
        for dist, z, radius in ((.81,.46,.37),(1.36,.20,.27),(1.85,.11,.17),(2.4,-.11,.04)):
            pts.append(joint(direction*dist + V((0,0,z)) + jitter(.14), radius*U(.82,1.17)))
        wood.limb(pts, 12, 3)

    def spur(p, d, r):
        q = p + d*.54 + jitter(.12)
        end = p + d
        wood.limb([joint(p,r),joint(q,r*.59),joint(end+jitter(.07),r*.22),
                   joint(end+V((0,0,U(.05,.29))),.004)], 5)
        wood.limb([joint(q,r*.36),joint(q+d*.31+jitter(.13),.014),
                   joint(q+d*.46+jitter(.16),.003)], 4)

    # Dead lower spurs keep the arcs visible against the backlight.
    for p, d in [((.39,-.34,5.48),(-1.10,-.25,.52)),
                 ((1.42,-.18,7.55),(.95,-.16,-.48)),
                 ((4.33,.05,8.23),(.90,.45,-.68)),
                 ((7.10,.11,8.03),(.89,.35,-.32))]:
        spur(V(p), V(d), .13)

    for i, (p, knee, fork, centre, rx, ry) in enumerate(_TIERS):
        p, knee, fork, centre = map(V, (p, knee, fork, centre))
        centre += jitter(.095)
        radius = .32 if i in (0,1,4,6,8,11,12) else .178
        wood.limb([joint(p,radius),joint(p.lerp(knee,.5)+jitter(.14),radius*.82),
                   joint(knee,radius*.73),joint(knee.lerp(fork,.54)+jitter(.14),radius*.53),
                   joint(fork,radius*.39),joint(centre,.038)], 12, 3)
        slope = U(-.16,.16)
        phase = U(0,tau)
        for j in range(10):
            a = phase + j*2.399963 + U(-.13,.13)
            t = ((j+.36)/10)**.57
            pad = centre + V((rx*t*cos(a), ry*t*sin(a), .14-.37*t*t+slope*cos(a)*t))
            pad += jitter(.116)
            base = fork.lerp(centre, U(.02,.51))
            elbow = base.lerp(pad,.55) + jitter(.12) - V((0,0,.19))
            pivot = pad - V((0,0,.23))
            wood.limb([joint(base,.058), joint(base.lerp(elbow,.53)+jitter(.073),.043),
                       joint(elbow,.029), joint(pivot,.014)], 5)
            if j in (6, 9):
                spur(elbow, V((.66*cos(a),.48*sin(a),U(-.16,.13))), .023)
            gain = U(.70,1.24)
            for k in range(6):
                b = a + tau*k/5 + U(-.28,.28)
                spread = U(.23,.48) if k else .05
                tip = pad + V((spread*cos(b)*rx*.64, spread*sin(b), .13-.51*spread)) + jitter(.079)
                mid = pivot.lerp(tip,.68) + jitter(.05) - V((0,0,.054))
                wood.limb([joint(pivot,.016), joint(mid,.010), joint(tip,.004)], 4)
                for l in range(5):
                    c = b + l*tau/4 + U(-.48,.48)
                    offset = .16*U(.7,1.45) if l else .033
                    point = tip + V((offset*cos(c),offset*sin(c),U(.036,.129)-.5*offset))
                    # A short triangular spine joins each terminal tuft.
                    delta = V((-.009*sin(c),.009*cos(c),.004))
                    x = len(wood.verts)
                    wood.verts.extend([tip-delta,tip+delta,point])
                    wood.faces.append((x,x+1,x+2))
                    wood.attr.extend((*tip,*tip,*point))
                    leaves.tuft(point,c,U(.72,1.22),gain,rng)

    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = origin
    root.scale = (size, size, size)
    root.empty_display_size = .37
    wood.finish(root, ".Boughs")
    leaves.finish(root, ".Sprays", True)
    return root
