"""Paired repoussé dragons. Blender 5, Cycles. All coordinates are procedural.

The blank is drawn on an unrolled cylinder: (azimuth, elevation, relief).
Its radius is one and its decorated height is 4.5. All columns share one mesh.
"""
import math
import bpy


PI = math.pi
sin, cos = math.sin, math.cos
KEY = "QY · 双龙戏珠 04"
BRONZE, GOLD, LIGHT, DARK, JADE = range(5)


def _metal(label, color, roughness, metal):
    name = KEY + " · " + label
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    bs = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = roughness
    coord = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 41
    noise.inputs["Detail"].default_value = 3
    noise.inputs["Roughness"].default_value = .62
    link(coord.outputs["Generated"], noise.inputs["Vector"])
    colors = nodes.new("ShaderNodeValToRGB")
    a, b = colors.color_ramp.elements
    a.position, a.color = .235, (color[0] * .44, color[1] * .34, color[2] * .29, 1)
    b.position, b.color = .68, (*color, 1)
    link(noise.outputs["Fac"], colors.inputs["Fac"])
    link(colors.outputs["Color"], bs.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .14
    bump.inputs["Distance"].default_value = .006
    link(noise.outputs["Fac"], bump.inputs["Height"])
    link(bump.outputs["Normal"], bs.inputs["Normal"])
    coord.location = (-900, 180)
    noise.location = (-680, 180)
    colors.location, bump.location = (-420, 260), (-390, -40)
    return mat


def _spline(points, subdivisions):
    """A non-repeating open Catmull-Rom stroke, including width and relief."""
    result = []
    p = [points[0], *points, points[-1]]
    for i in range(1, len(p) - 2):
        coeffs = list(zip(*p[i-1:i+3]))
        for j in range(subdivisions):
            t = j / subdivisions
            result.append(tuple(
                b + .5*t*((c-a) + t*((2*a-5*b+4*c-d) + t*(3*b-3*c+d-a)))
                for a, b, c, d in coeffs))
    return result + [points[-1]]


def _basis(path, i):
    a, b = path[max(0, i-1)], path[min(len(path)-1, i+1)]
    x, y = b[0]-a[0], b[1]-a[1]
    size = max(math.hypot(x, y), 1e-9)
    return x/size, y/size


class _Relief:
    def __init__(self):
        self.verts, self.faces, self.slots = [], [], []

    def point(self, x, y, z):
        self.verts.append(((1+z)*sin(x), -(1+z)*cos(x), y))
        return len(self.verts)-1

    def face(self, mat, *indices):
        self.faces.append(indices)
        self.slots.append(mat)

    def bridge(self, start, count, mat):
        for j in range(count):
            i, k = start+j, start+(j+1) % count
            self.face(mat, i, k, k+count, i+count)

    def tube(self, points, mat=GOLD, *, n=7, steps=3, flat=.77):
        # Stroke coordinates: azimuth, elevation, radius, centre relief.
        path = _spline(points, steps)
        first = len(self.verts)
        for i, (x, y, r, d) in enumerate(path):
            u, v = _basis(path, i)
            r = max(.001, r)
            for j in range(n):
                a = 2*PI*j/n
                self.point(x-v*r*cos(a), y+u*r*cos(a), d+flat*r*sin(a))
            if i:
                self.bridge(first+(i-1)*n, n, mat)
        self.face(mat, *reversed(range(first, first+n)))
        self.face(mat, *range(len(self.verts)-n, len(self.verts)))
        return path

    def bead(self, x, y, d, w, h, depth, mat=GOLD, angle=0, n=12):
        u, v = cos(angle), sin(angle)
        bottom = self.point(x, y, d-depth)
        k = n//2
        for i in range(1, k):
            b = PI*(i/k - .5)
            start = len(self.verts)
            for j in range(n):
                a = 2*PI*j/n
                p, q = w*cos(a)*cos(b), h*sin(a)*cos(b)
                self.point(x+u*p-v*q, y+v*p+u*q, d+depth*sin(b))
            if i == 1:
                for j in range(n):
                    self.face(mat, bottom, start+(j+1)%n, start+j)
            else:
                self.bridge(start-n, n, mat)
        tip = self.point(x, y, d+depth)
        for j in range(n):
            self.face(mat, start+j, start+(j+1)%n, tip)

    def scales(self, path):
        """Overlapping scalloped sheets follow the backbone and its cross section."""
        s = 0
        row = 0
        for i in range(1, len(path)-2):
            x, y, r, d = path[i]
            s += math.hypot(x-path[i-1][0], y-path[i-1][1])
            if s < max(.069, .48*r) or r < .067:
                continue
            s = 0
            row += 1
            u, v = _basis(path, i)
            for j in range(-2, 3):
                angle = (j + (.22 if row%2 else -.22)) * .51
                def local(along, across, raised):
                    a = angle + across
                    q = (r+raised)*sin(a)
                    return self.point(x+u*along-v*q, y+v*along+u*q,
                                      d+(.66*r+raised)*cos(a))
                mid = local(-.10*r, 0, .034)
                ring = []
                for k in range(9):
                    a = 2*PI*k/9
                    ring.append(local(.41*r*cos(a), .32*sin(a)*(1+.22*cos(a)),
                                      .006 - .009*cos(a)))
                mat = LIGHT if (row+3*j)%7 == 0 else GOLD
                for k in range(9):
                    self.face(mat, mid, ring[k], ring[(k+1)%9])
            # Backward-swept short serrations on the far side of the back.
            if i < len(path)-10 and row%2 == 0:
                base = (x-v*r*.82, y+u*r*.82)
                self.tube([(base[0], base[1], .052, d),
                           (x-v*r*1.26-u*.045, y+u*r*1.26-v*.045, .041, d+.02),
                           (x-v*r*1.39-u*.15, y+u*r*1.39-v*.15, .003, d+.046)],
                          LIGHT, n=6, steps=2)

    def cloud(self, x, y, size, sign):
        # Ruyi heads carved into a darker ground, with a raised returning fillet.
        def stroke(points, d, mat, flat=.68):
            self.tube([(x+a*sign*size, y+b*size, w*size, d*size)
                       for a, b, w in points], mat, flat=flat)
        stem = [(-.72,-.25,.006),(-.43,-.16,.057),(-.24,.02,.093),
                (-.17,.20,.109),(.01,.31,.128),(.18,.26,.118),(.26,.12,.10),
                (.21,-.005,.082),(.08,-.036,.063),(.01,.051,.047),(.082,.127,.009)]
        stroke(stem, .018, BRONZE)
        stroke([(a,b,.46*w) for a,b,w in stem], .073, GOLD)
        stroke([(-.30,.055,.038),(-.48,.12,.076),(-.61,.08,.061),
                (-.68,-.015,.042),(-.81,-.068,.002)], .022, GOLD)
        stroke([(.19,.22,.036),(.37,.19,.088),(.48,.05,.071),
                (.41,-.07,.048),(.34,-.04,.006)], .026, GOLD)
        stroke([(.10,-.06,.008),(.015,-.13,.046),(-.17,-.10,.04),
                (-.38,-.19,.004)], .028, LIGHT)

    def claws(self, x, y, sign, size):
        self.bead(x,y,.123,.112*size,.098*size,.096*size,GOLD)
        for k in range(4):
            a = -.94 + .59*k
            u, v = sign*cos(a)*size, sin(a)*size
            x1, y1 = x+.20*u, y+.21*v
            self.tube([(x+.03*u,y+.03*v,.037*size,.135),
                       (x+.113*u,y+.144*v,.041*size,.162),
                       (x1,y1,.026*size,.14)], GOLD, n=6, steps=2)
            self.tube([(x1,y1,.030*size,.145),
                       (x1+.06*u,y1+.045*v-.018,.021*size,.151),
                       (x1+.069*u,y1+.039*v-.102*size,.002,.126)], LIGHT, n=6, steps=2)

    def face_and_mane(self):
        t, b = self.tube, self.bead
        # Twin branching antlers emerge behind the mane.
        for k in range(2):
            x, y = .26*k, .15*k
            t([(x-.16,3.57,.078,.13),(x-.35,3.81,.059,.14),
               (x-.63,3.88+y,.045,.114),(x-.86,4.08+y,.036,.101),
               (x-.84,4.32+y*.6,.003,.091)], LIGHT, n=9)
            t([(x-.56,3.87+y,.043,.112),(x-.61,4.08+y,.029,.109),
               (x-.52,4.26+y,.003,.095)], GOLD)
            t([(x-.80,4.04+y,.034,.105),(x-1.02,4.085+y,.022,.095),
               (x-1.12,4.18+y,.002,.083)], GOLD)
        for i in range(6):
            y = 3.64 - .105*i
            x = -.12-.022*i
            tip = -.93-.21*sin(i*.81)
            line = [(x,y,.085,.196),(x-.257,y+.05,.109,.175),
                    (-.61,y+.146-.043*i,.085,.139),
                    (tip+.123,y+.13-.063*i,.059,.085),
                    (tip,y+.272-.095*i,.003,.065)]
            t(line, BRONZE if i%2 else GOLD)
            t([(a,c+.018,r*.26,h+.057*r/.085) for a,c,r,h in line], LIGHT, n=6)
        # Head profile, horned brow, lower jaw, negative space and teeth.
        b(.015,3.46,.140,.332,.279,.181,GOLD,.09,20)
        b(-.079,3.32,.157,.223,.167,.139,BRONZE,-.41,14)
        t([(.028,3.31,.131,.152),(.247,3.19,.093,.128),
           (.448,3.155,.065,.128),(.607,3.206,.054,.135),(.688,3.306,.01,.149)],GOLD,n=10)
        t([(.085,3.367,.084,.198),(.292,3.32,.068,.17),
           (.532,3.341,.008,.133)],DARK,n=9)
        t([(.104,3.502,.142,.181),(.35,3.472,.119,.176),
           (.567,3.526,.106,.167),(.65,3.595,.066,.138)], GOLD,n=12)
        b(.574,3.57,.203,.129,.107,.116,LIGHT,.28,14)
        b(.59,3.595,.303,.052,.029,.019,DARK,.28)
        t([(.222,3.386,.028,.273),(.396,3.388,.028,.258),
           (.569,3.426,.019,.25),(.69,3.5,.004,.18)], LIGHT)
        for x, y, length in [(.55,3.43,.143),(.449,3.406,.067),(.348,3.394,.074)]:
            t([(x,y,.038,.225),(x-.008,y-.58*length,.021,.233),
               (x-.045,y-length,.002,.22)], LIGHT,n=7,steps=2)
        b(.119,3.559,.304,.117,.085,.037,DARK,-.21,14)
        b(.147,3.55,.333,.065,.061,.039,LIGHT)
        b(.167,3.552,.361,.03,.043,.019,JADE)
        b(.179,3.576,.379,.011,.012,.006,LIGHT,n=8)
        t([(.27,3.534,.017,.302),(.162,3.643,.052,.312),
           (.019,3.727,.064,.265),(-.147,3.762,.043,.216),
           (-.273,3.907,.005,.154)],LIGHT,n=9)
        t([(.176,3.454,.018,.302),(.036,3.457,.044,.311),
           (-.113,3.381,.039,.281),(-.265,3.434,.003,.25)], LIGHT)
        # Long moustaches of different radii, and a short curled beard.
        t([(.562,3.518,.033,.283),(.769,3.604,.026,.253),
           (.912,3.858,.026,.18),(.846,4.077,.025,.111),
           (.651,4.104,.021,.084),(.575,3.986,.013,.065),
           (.661,3.92,.002,.053)],LIGHT,n=7,steps=5)
        t([(.578,3.508,.028,.248),(.79,3.488,.025,.207),
           (.988,3.229,.024,.164),(.964,2.974,.022,.127),
           (.835,2.905,.016,.097),(.78,3.008,.004,.103)],GOLD,steps=5)
        for i in range(3):
            x = .36-.103*i
            t([(x,3.163+.04*i,.051,.169),(x-.077,3.04,.042,.14),
               (x+.012,2.94,.027,.119),(x+.015,2.806+.049*i,.003,.093)],GOLD)

    def sculpt(self):
        for cloud in [(-.675,.206,.70,1),(.988,.241,.75,1),
                      (-1.24,1.282,.73,-1),(.68,1.097,.67,-1),
                      (-.41,1.899,.69,1),(1.26,2.082,.71,1),
                      (-1.186,2.624,.69,-1),(1.342,3.431,.59,1),
                      (.572,4.05,.67,-1)]:
            self.cloud(*cloud)
        t = self.tube
        # Far limbs sit under the body.
        t([(-.38,2.772,.126,.025),(-.79,2.568,.091,.053),
           (-1.057,2.299,.091,.069),(-.909,2.131,.063,.091)],BRONZE,n=9)
        self.claws(-.92,2.139,1,.81)
        t([(.015,1.531,.124,.069),(.285,1.268,.104,.039),
           (.218,.926,.076,.073),(.407,.801,.052,.086)],BRONZE,n=9)
        self.claws(.408,.801,1,.83)
        path = t([(.638,.833,.009,.056),(.717,.535,.077,.045),
                  (.449,.293,.094,.038),(-.027,.248,.109,.038),
                  (-.455,.377,.132,.041),(-.699,.717,.146,.052),
                  (-.552,1.135,.154,.05),(-.143,1.422,.168,.063),
                  (.358,1.663,.179,.066),(.542,1.977,.184,.069),
                  (.342,2.311,.191,.073),(-.122,2.516,.196,.067),
                  (-.48,2.805,.212,.08),(-.469,3.114,.215,.076),
                  (-.241,3.358,.209,.075),(.001,3.417,.184,.091)],
                 BRONZE,n=14,steps=9,flat=.66)
        self.scales(path)
        # Forearms and claws reach across the scales towards a flaming pearl.
        t([(-.38,2.753,.132,.145),(-.145,2.762,.117,.138),
           (.117,2.573,.085,.135),(.294,2.595,.066,.105),
           (.424,2.74,.067,.135)],GOLD,n=10)
        self.claws(.439,2.741,1,.91)
        t([(.257,1.625,.153,.131),(-.052,1.637,.115,.151),
           (-.343,1.507,.077,.132),(-.395,1.233,.07,.087),
           (-.231,1.01,.059,.096)],GOLD,n=10)
        self.claws(-.226,.995,1,.88)
        self.bead(.903,2.617,.105,.151,.151,.147,LIGHT,n=16)
        for i in range(3):
            x, y = .84+.101*i, 2.503+.012*i
            t([(x,y,.032,.091),(x+.17,y-.048,.039,.097),
               (x+.271,y+.058,.027,.083),(x+.29,y+.221+.052*i,.002,.079)],GOLD)
        self.face_and_mane()


def _mesh():
    mesh = bpy.data.meshes.get(KEY)
    if mesh is not None:
        return mesh
    relief = _Relief()
    relief.sculpt()
    n = len(relief.verts)
    # The second animal is the same carving rotated a half turn around the shaft.
    verts = relief.verts + [(-x,-y,z) for x,y,z in relief.verts]
    faces = relief.faces + [tuple(j+n for j in f) for f in relief.faces]
    mats = [_metal(*spec) for spec in [
        ("沉金", (.485,.214,.067), .388,.81),
        ("赤金", (.903,.504,.176), .311,.82),
        ("磨亮金边", (1,.728,.333), .248,.82),
        ("阴刻", (.119,.046,.024), .46,.58),
        ("墨玉", (.021,.042,.032), .187,.19)]]
    mesh = bpy.data.meshes.new(KEY)
    mesh.from_pydata(verts, [], faces)
    for m in mats:
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index", relief.slots*2)
    mesh.polygons.foreach_set("use_smooth", [True]*len(faces))
    mesh.update()
    return mesh


def build_dragon(name, origin, radius, height, yaw=0):
    """Return a single linked mesh object. Front is -Y when yaw is zero."""
    obj = bpy.data.objects.new(name, _mesh())
    bpy.context.collection.objects.link(obj)
    obj.location = origin
    obj.rotation_euler.z = yaw
    obj.scale = (radius, radius, height/4.5)
    return obj
