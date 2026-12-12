"""Material-only pass for the cloud terraces, called from stage.assemble().
All maps are native EEVEE shader nodes. Coordinates for rain, mineral grain
and hammering are in metres. The column and dragon wear masks are local to
the timber frame and relief respectively, so they survive changes of scale.
"""
import bpy


class _Finish:
    """Small graph builder. Each material has just one Principled closure."""
    def __init__(self, mat):
        self.mat = mat
        mat.use_nodes = True
        self.tree = mat.node_tree
        self.tree.nodes.clear()
        geo = self.node('NewGeometry')
        self.xyz, self.normal = geo.outputs['Position'], geo.outputs['Normal']
        self.coords = self.node('TexCoord')

    def node(self, kind, title='', **attrs):
        n = self.tree.nodes.new('ShaderNode' + kind)
        n.label = title
        for k, v in attrs.items():
            setattr(n, k, v)
        return n

    def put(self, n, slot, value):
        socket = n.inputs[slot]
        if hasattr(value, 'is_output'):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def operation(self, mode, a, b, vector=False):
        n = self.node('VectorMath' if vector else 'Math', operation=mode)
        self.put(n, 0, a)
        self.put(n, 1, b)
        return n.outputs['Value'] if mode == 'DOT_PRODUCT' else n.outputs[0]

    def mul(self, a, b):
        return self.operation('MULTIPLY', a, b)

    def add(self, a, b):
        return self.operation('ADD', a, b)

    def grade(self, f, lo, hi, a=0., b=1., title='', soft=True):
        n = self.node('MapRange', title, clamp=True,
                      interpolation_type='SMOOTHSTEP' if soft else 'LINEAR')
        for i, value in enumerate((f, lo, hi, a, b)):
            self.put(n, i, value)
        return n.outputs[0]

    def blend(self, f, a, b, multiply=False):
        n = self.node('MixRGB', blend_type='MULTIPLY' if multiply else 'MIX')
        for k, v in enumerate((f, a, b)):
            self.put(n, k, (*v, 1.) if isinstance(v, tuple) else v)
        return n.outputs[0]

    def noise(self, title, scale, detail, stretch=None):
        p = self.xyz if stretch is None else self.operation('MULTIPLY', self.xyz, stretch, True)
        n = self.node('TexNoise', title)
        self.put(n, 'Vector', p)
        self.put(n, 'Scale', scale)
        self.put(n, 'Detail', detail)
        self.put(n, 'Roughness', .535)
        return n.outputs['Fac']

    def z(self, vector):
        n = self.node('SeparateXYZ')
        self.put(n, 0, vector)
        return n.outputs['Z']

    def finish(self, rgb, rough, metal, specular, grain, depth, bump_weight=.23):
        # Fade micro-normal contrast before the detail becomes subpixel.
        distance = self.node('CameraData').outputs['View Distance']
        strength = self.grade(distance, 6., 39., 1., .055, '远景微纹衰减')
        bump = self.node('Bump', '细部起伏 · m')
        self.put(bump, 'Height', grain)
        self.put(bump, 'Strength', self.mul(strength, bump_weight))
        self.put(bump, 'Distance', depth)
        bs = self.node('BsdfPrincipled')
        for key, value in [('Base Color', rgb), ('Roughness', rough), ('Metallic', metal),
                           ('Specular IOR Level', specular), ('Normal', bump.outputs['Normal'])]:
            self.put(bs, key, value)
        out = self.node('OutputMaterial')
        self.put(out, 'Surface', bs.outputs[0])
        # Lay out the editable graph by dependency depth, removing unused inputs.
        levels = {}
        def walk(n, depth):
            if levels.get(n, -1) >= depth:
                return
            levels[n] = depth
            for socket in n.inputs:
                for link in socket.links:
                    walk(link.from_node, depth + 1)
        walk(out, 0)
        ys = {}
        for n in list(self.tree.nodes):
            if n not in levels:
                self.tree.nodes.remove(n)
                continue
            d = levels[n]
            n.location = (540 - 253*d, ys.get(d, 260))
            ys[d] = n.location.y - (552 if n.type == 'TEX_NOISE' else 380)


def _lacquer(mat, pigment):
    g = _Finish(mat)
    z = g.z(g.coords.outputs['Generated'])
    wash = g.noise('长年风雨', .36, 3., (1., 1., .39))
    brush = g.noise('顺纹髹漆', 3.8, 2., (1., 1., .065))
    pores = g.noise('漆下木理', 19., 1.5, (1., 1., .147))
    # Frame-local height puts the damp band just above the bronze ferrule.
    # Break the upper edge with the same vertical runs visible in the finish.
    waterline = g.add(z, g.grade(brush, .22, .78, -.029, .032))
    rain = g.grade(waterline, .075, .174, 1., 0., '柱脚受潮')
    eave = g.grade(z, .67, .91, title='斗拱下收暗')
    east = g.operation('DOT_PRODUCT', g.normal, (.934, .346, .126), True)
    bleach = g.mul(g.grade(east, -.32, .94), g.grade(wash, .26, .73, .04, .44))
    tone = g.add(g.mul(wash, .68), g.mul(brush, .32))
    body = g.blend(g.grade(tone, .29, .71),
                   tuple(c*.56 for c in pigment), tuple(c*1.19 for c in pigment))
    body = g.blend(bleach, body, (.239, .053, .026))
    body = g.blend(rain, body, (.64, .76, .83), True)
    body = g.blend(eave, body, (.63, .68, .72), True)
    rough = g.add(g.grade(tone, .32, .67, .58, .414), g.mul(bleach, .15))
    rough = g.add(rough, g.mul(rain, -.061))
    g.finish(body, rough, 0., .31, pores, .0036, .155)


def _gilt(mat, pigment, rough, metal, relief=False):
    g = _Finish(mat)
    tarnish = g.noise('氧化包浆', 1.21, 2.8)
    pits = g.noise('锤揲痕迹', 17.5, 1.65)
    burnish = g.grade(g.add(tarnish, g.mul(pits, .21)), .43, .78)
    if relief:
        # dragon._Relief wraps the carving round a unit cylinder. Its radial
        # projection identifies actual raised scales vs shaded incisions.
        xy = g.operation('MULTIPLY', g.coords.outputs['Object'], (1., 1., 0.), True)
        r2 = g.operation('DOT_PRODUCT', xy, xy, True)
        high = g.grade(r2, 1.026, 1.336, title='浮雕凸起磨亮')
        burnish = g.add(g.mul(burnish, .44), g.mul(high, .56))
    else:
        down = g.grade(g.z(g.normal), -.85, .24, .52, 1., '背面余锈')
        burnish = g.mul(burnish, down)
    shadow = tuple(x*y for x,y in zip(pigment, (.41, .36, .29)))
    color = g.blend(burnish, shadow, pigment)
    texture = g.grade(burnish, 0., 1., rough + .108, rough - .067, soft=False)
    g.finish(color, texture, metal, .46, pits, .0038, .19)


def _masonry(mat, ivory):
    g = _Finish(mat)
    stone = g.noise('层理', .29, 3.2, (1., 1., 2.7))
    streak = g.noise('立面雨痕', 1.97, 2.5, (1., 1., .13))
    grain = g.noise('锤凿石面', 11.7, 1.55)
    upward = g.grade(g.z(g.normal), -.25, .85, title='受光面')
    foot = g.grade(g.z(g.coords.outputs['Generated']), .01, .24, 1., 0., '台基洇水')
    water = g.mul(g.grade(streak, .38, .695), g.grade(upward, 0., 1., .66, .05))
    wet = g.add(g.mul(water, .83), g.mul(foot, .42))
    palette = ((.256,.248,.224), (.472,.433,.367)) if ivory else (
               (.085,.089,.091), (.181,.172,.149))
    color = g.blend(g.grade(stone, .266, .749), *palette)
    color = g.blend(wet, color, (.61,.68,.69), True)
    color = g.blend(upward, color, (1.065,1.047,1.02), True)
    rough = g.add(g.grade(grain, .28, .74, .558, .688), g.mul(wet, -.151))
    g.finish(color, rough, 0., .37, grain, .013 if ivory else .019, .23)


def _paving(mat):
    g = _Finish(mat)
    # Broken pools over dark basalt. Reflections survive around low points,
    # while exposed stone retains its grain rather than acting as a mirror.
    pools = g.noise('雨水聚散', .465, 3.4, (.75, 1., 1.))
    stone = g.noise('玄武岩矿物', 2.93, 2.6, (.76, 1.41, 1.))
    grain = g.noise('打磨细孔', 15., 1.55)
    top = g.grade(g.z(g.normal), .48, .95)
    low = g.add(pools, g.mul(stone, .21))
    wet = g.mul(top, g.grade(low, .61, .79, title='石隙薄水'))
    body = g.blend(g.grade(stone, .22, .78), (.038,.041,.046), (.073,.071,.067))
    body = g.blend(wet, body, (.53,.57,.62), True)
    rough = g.add(g.grade(stone, .26, .72, .45, .565), g.mul(wet, -.205))
    bump = g.grade(wet, 0., 1., .244, .042)
    g.finish(body, rough, 0., .458, grain, .006, bump)


def build(st):
    """Rebuild only architectural finishes after all stage meshes exist."""
    for mat, color in [(st.red, (.185,.024,.014)), (st.red2, (.15,.024,.014)),
                       (st.red3, (.211,.028,.015)),
                       (bpy.data.materials.get('回廊 • 枣红髹漆'), (.151,.022,.012))]:
        if mat is not None:
            _lacquer(mat, color)
    _gilt(st.gold, (.753,.434,.157), .359, .92)
    _gilt(st.bronze, (.077,.109,.081), .487, .675)
    import dragon
    for key, color, rough, metal in [
            ('沉金', (.405,.199,.073), .444,.865),
            ('赤金', (.788,.439,.151), .363,.93),
            ('磨亮金边', (.935,.651,.304), .311,.942),
            ('阴刻', (.118,.046,.024), .493,.69)]:
        mat = bpy.data.materials.get(dragon.KEY + ' · ' + key)
        if mat is not None:
            _gilt(mat, color, rough, metal, relief=True)
    _masonry(st.stone, True)
    _masonry(st.grey, False)
    _paving(st.slate)
