# Interior scene template (last used: 동이초 도서관 v14). Run from the project folder:
#   blender -b -P build_v2.py -- [--final] [--cam=name,name] [--save]
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler

ROOT = os.path.abspath(os.environ.get('PROJ', '.'))   # project folder (set PROJ=... or run from it)
VER = os.environ.get('VER', 'v1')                       # version label -> output/<VER>, work/<VER>
TEX = ROOT + '/tex'
ART = ROOT + '/art'
FONT = os.path.expanduser('~/Library/Fonts/Pretendard-Black.ttf')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FINAL = '--final' in argv
SAVE = '--save' in argv
ONLY = []
for a in argv:
    if a.startswith('--cam='):
        ONLY = a.split('=', 1)[1].split(',')
random.seed(11)
PI = math.pi

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
COLL = scene.collection

# ------------------------------------------------------------------ materials
MEAN = {'coated_pine': .256, 'laminate_floor_02': .523, 'leather_white': .57,
        'oak_veneer_01': .518, 'plastered_wall_04': .544, 'poly_wool_herringbone': .462}


def _img(path, noncolor=False):
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor:
        im.colorspace_settings.name = 'Non-Color'
    return im


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs[0], out.inputs[0])
    return m, nt, b


def noise_rough(nt, b, base, amt=0.08, scale=8.0):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = max(0.0, base - amt)
    mr.inputs['To Max'].default_value = min(1.0, base + amt)
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.04
    bump.inputs['Distance'].default_value = 0.002
    nz2 = nt.nodes.new('ShaderNodeTexNoise')
    nz2.inputs['Scale'].default_value = 180.0
    nt.links.new(tc.outputs['Object'], nz2.inputs['Vector'])
    nt.links.new(nz2.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])


def mat_plain(name, col, rough=0.5, metal=0.0, coat=0.0, namt=0.08):
    m, nt, b = new_mat(name)
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    noise_rough(nt, b, rough, namt)
    return m


def mat_tex(name, key, scale=1.0, tint=None, k=1.0, sat=1.0, val=1.0, rot=(0, 0, 0),
            rough_mul=1.0, rough_add=0.0, nstr=0.6, coat=0.0, sheen=0.0):
    """Box-projected PBR texture in object space (meters). tint mode: color = tint*(1+k*(tex/mean-1))."""
    m, nt, b = new_mat(name)
    L = nt.links
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    mp.inputs['Rotation'].default_value = rot
    L.new(tc.outputs['Object'], mp.inputs['Vector'])

    def tex(suffix, nc):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = _img(f'{TEX}/{key}_{suffix}.jpg', nc)
        t.projection = 'BOX'
        t.projection_blend = 0.3
        L.new(mp.outputs['Vector'], t.inputs['Vector'])
        return t
    tcol, tr, tn = tex('col', False), tex('rough', True), tex('nor', True)
    hs = nt.nodes.new('ShaderNodeHueSaturation')
    hs.inputs['Saturation'].default_value = 0.0 if tint else sat
    hs.inputs['Value'].default_value = 1.0 if tint else val
    L.new(tcol.outputs['Color'], hs.inputs['Color'])
    if tint:
        mean = MEAN.get(key, 0.5)
        v1 = nt.nodes.new('ShaderNodeVectorMath'); v1.operation = 'MULTIPLY_ADD'
        L.new(hs.outputs['Color'], v1.inputs[0])
        v1.inputs[1].default_value = (k / mean,) * 3
        v1.inputs[2].default_value = (1 - k,) * 3
        v2 = nt.nodes.new('ShaderNodeVectorMath'); v2.operation = 'MULTIPLY'
        L.new(v1.outputs[0], v2.inputs[0])
        v2.inputs[1].default_value = tint
        L.new(v2.outputs[0], b.inputs['Base Color'])
    else:
        L.new(hs.outputs['Color'], b.inputs['Base Color'])
    ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'
    ma.use_clamp = True
    L.new(tr.outputs['Color'], ma.inputs[0])
    ma.inputs[1].default_value = rough_mul
    ma.inputs[2].default_value = rough_add
    L.new(ma.outputs[0], b.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = nstr
    L.new(tn.outputs['Color'], nm.inputs['Color'])
    L.new(nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Sheen Weight'].default_value = sheen
    return m


def mat_image(name, path, rough=0.55, emission=0.0):
    m, nt, b = new_mat(name)
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = _img(path)
    t.extension = 'EXTEND'
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    noise_rough(nt, b, rough, 0.06)
    if emission:
        nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emission
    return m


def mat_attr(name, rough=0.45, sheen=0.0):
    """Color from corner color attribute 'bcol' (books, mixed props)."""
    m, nt, b = new_mat(name)
    a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'bcol'
    # subtle print/wear variation
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 0.12
    ins = {s.identifier: s for s in mix.inputs}
    outs = {s.identifier: s for s in mix.outputs}
    nt.links.new(a.outputs['Color'], ins['A_Color'])
    nt.links.new(nz.outputs['Color'], ins['B_Color'])
    nt.links.new(outs['Result_Color'], b.inputs['Base Color'])
    noise_rough(nt, b, rough, 0.12, 30)
    b.inputs['Sheen Weight'].default_value = sheen
    return m


def mat_glass(name, rough=0.01, tint=(1, 1, 1)):
    m, nt, b = new_mat(name)
    b.inputs['Base Color'].default_value = (*tint, 1)
    b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['Roughness'].default_value = rough
    b.inputs['IOR'].default_value = 1.45
    return m


def mat_emit(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*col, 1); e.inputs['Strength'].default_value = strength
    nt.links.new(e.outputs[0], nt.nodes['Material Output'].inputs[0])
    return m


def mat_blind(name, col):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    d = nt.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs['Color'].default_value = (*col, 1)
    t = nt.nodes.new('ShaderNodeBsdfTranslucent'); t.inputs['Color'].default_value = (*col, 1)
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.45
    nt.links.new(d.outputs[0], mx.inputs[1]); nt.links.new(t.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes['Material Output'].inputs[0])
    return m


M = {}
M['floor'] = mat_tex('floor', 'laminate_floor_02', 0.85, tint=(0.17, 0.10, 0.062), k=1.0, rough_mul=0.5, rough_add=0.34, nstr=0.45, coat=0.0)
M['pine'] = mat_tex('pine', 'coated_pine', 1.6, sat=1.08, val=1.6, rot=(0, PI / 2, 0), rough_mul=0.8, rough_add=0.15, nstr=0.5)
M['pine_h'] = mat_tex('pine_h', 'coated_pine', 1.6, sat=1.08, val=1.6, rough_mul=0.8, rough_add=0.15, nstr=0.5)
M['wall'] = mat_tex('wall', 'plastered_wall_04', 0.45, tint=(0.83, 0.83, 0.80), k=0.18, rough_mul=0.4, rough_add=0.55, nstr=0.15)
M['lime'] = mat_tex('lime', 'plastered_wall_04', 0.45, tint=(0.50, 0.68, 0.10), k=0.2, rough_mul=0.4, rough_add=0.55, nstr=0.15)
M['ceil'] = mat_plain('ceil', (0.80, 0.80, 0.78), 0.8, namt=0.05)
M['tbar'] = mat_plain('tbar', (0.72, 0.72, 0.70), 0.4)
M['white'] = mat_plain('melamine', (0.80, 0.80, 0.77), 0.32)
M['oak'] = mat_tex('oak', 'oak_veneer_01', 1.0, sat=0.85, val=1.05, rough_mul=0.5, rough_add=0.25, nstr=0.3)
M['yellow'] = mat_tex('leather_yellow', 'leather_white', 2.0, tint=(0.80, 0.56, 0.05), k=0.35, rough_mul=0.6, rough_add=0.15, nstr=0.5, coat=0.1)
M['lav'] = mat_tex('leather_lav', 'leather_white', 2.0, tint=(0.50, 0.40, 0.66), k=0.35, rough_mul=0.6, rough_add=0.15, nstr=0.5, coat=0.1)
M['cream'] = mat_tex('leather_cream', 'leather_white', 2.0, tint=(0.82, 0.78, 0.62), k=0.35, rough_mul=0.6, rough_add=0.15, nstr=0.5, coat=0.1)
M['sage'] = mat_tex('wool_sage', 'poly_wool_herringbone', 2.5, tint=(0.25, 0.36, 0.30), k=0.8, rough_mul=0.3, rough_add=0.7, nstr=0.8, sheen=0.6)
M['oat'] = mat_tex('wool_oat', 'poly_wool_herringbone', 3.0, tint=(0.62, 0.57, 0.48), k=0.9, rough_mul=0.3, rough_add=0.7, nstr=0.9, sheen=0.5)
M['felt'] = mat_tex('felt', 'poly_wool_herringbone', 4.0, tint=(0.30, 0.40, 0.36), k=0.5, rough_mul=0.2, rough_add=0.8, nstr=0.6, sheen=0.4)
M['black'] = mat_plain('black_plastic', (0.025, 0.025, 0.027), 0.45)
M['mesh'] = mat_plain('black_mesh', (0.010, 0.010, 0.012), 0.6)
M['steel'] = mat_plain('steel', (0.62, 0.62, 0.62), 0.32, metal=1.0)
M['chrome'] = mat_plain('chrome', (0.85, 0.85, 0.85), 0.12, metal=1.0)
M['alu'] = mat_plain('alu_frame', (0.86, 0.86, 0.85), 0.35, metal=0.3)
M['darkframe'] = mat_plain('dark_frame', (0.05, 0.05, 0.055), 0.35, metal=0.6)
M['tabletop'] = mat_plain('table_top', (0.84, 0.84, 0.82), 0.25, coat=0.1)
M['screen'] = mat_plain('tv_screen', (0.01, 0.01, 0.012), 0.08, coat=0.6)
M['glass'] = mat_glass('glass')
M['frost'] = mat_glass('frost', rough=0.35)
M['blind'] = mat_blind('blind', (0.86, 0.83, 0.76))
M['led'] = mat_emit('led', (1.0, 0.97, 0.92), 14.0)
M['exit'] = mat_emit('exit', (0.1, 0.9, 0.35), 6.0)
M['books'] = mat_attr('books', 0.42, sheen=0.1)
M['paper'] = mat_plain('paper_edge', (0.80, 0.77, 0.68), 0.7)
M['leaf'] = mat_plain('leaf', (0.08, 0.22, 0.06), 0.45)
M['soil'] = mat_plain('soil', (0.06, 0.045, 0.03), 0.95)
M['pot'] = mat_plain('pot', (0.78, 0.74, 0.68), 0.5)
M['switch'] = mat_plain('switch', (0.86, 0.86, 0.84), 0.3)
M['cover_atlas'] = mat_image('covers', ART + '/picture_books.jpg', 0.45)
M['map'] = mat_image('map', ART + '/entrance_atlas.jpg', 0.6)
M['audio_sign'] = mat_image('audio_sign', ART + '/audio_label.jpg', 0.5)
M['books_sign'] = mat_image('books_sign', ART + '/books_label.jpg', 0.5)
# leaf: add subsurface for translucency
M['leaf'].node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = 0.2
M['leaf'].node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 0.1


# ------------------------------------------------------------------ geometry helpers
def link(ob):
    COLL.objects.link(ob)
    return ob


def bevel(ob, w=0.004, seg=2, angle=40):
    md = ob.modifiers.new('bevel', 'BEVEL')
    md.width = w; md.segments = seg; md.limit_method = 'ANGLE'
    md.angle_limit = math.radians(angle); md.harden_normals = True
    for p in ob.data.polygons:
        p.use_smooth = True
    try:
        ob.data.set_sharp_from_angle(angle=math.radians(35))
    except Exception:
        pass
    return ob


class MB:
    """Accumulate many boxes/spheres into one mesh with per-corner color and material slots."""

    def __init__(self, name, mats):
        self.name = name; self.mats = mats
        self.bm = bmesh.new()
        self.cl = self.bm.loops.layers.color.new('bcol')

    def _paint(self, faces, mi, col):
        for f in faces:
            f.material_index = mi
            for l in f.loops:
                l[self.cl] = (*col, 1.0) if len(col) == 3 else col

    def box(self, c, size, mi=0, col=(1, 1, 1), rot=(0, 0, 0)):
        Mx = Matrix.Translation(Vector(c)) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1))
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=Mx)
        fs = list({f for v in r['verts'] for f in v.link_faces})
        self._paint(fs, mi, col)
        return fs

    def boxmm(self, mn, mx, mi=0, col=(1, 1, 1)):
        c = [(a + b) / 2 for a, b in zip(mn, mx)]
        s = [abs(b - a) for a, b in zip(mn, mx)]
        return self.box(c, s, mi, col)

    def sphere(self, c, size, mi=0, col=(1, 1, 1), rot=(0, 0, 0), seg=(10, 7)):
        Mx = Matrix.Translation(Vector(c)) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1))
        r = bmesh.ops.create_uvsphere(self.bm, u_segments=seg[0], v_segments=seg[1], radius=1.0, matrix=Mx)
        fs = list({f for v in r['verts'] for f in v.link_faces})
        self._paint(fs, mi, col)
        for f in fs:
            f.smooth = True
        return fs

    def cyl(self, c, r, h, mi=0, col=(1, 1, 1), seg=24, rot=(0, 0, 0), r2=None):
        Mx = Matrix.Translation(Vector(c)) @ Euler(rot).to_matrix().to_4x4()
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=r,
                                    radius2=r if r2 is None else r2, depth=h, matrix=Mx)
        fs = list({f for v in res['verts'] for f in v.link_faces})
        self._paint(fs, mi, col)
        for f in fs:
            if len(f.verts) == 4:
                f.smooth = True
        return fs

    def done(self, bev=0.0, seg=2, loc=(0, 0, 0), rot=(0, 0, 0)):
        me = bpy.data.meshes.new(self.name)
        self.bm.normal_update()
        self.bm.to_mesh(me); self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        ob = link(bpy.data.objects.new(self.name, me))
        ob.location = loc; ob.rotation_euler = rot
        if bev:
            md = ob.modifiers.new('bevel', 'BEVEL')
            md.width = bev; md.segments = seg; md.limit_method = 'ANGLE'
            md.angle_limit = math.radians(40); md.harden_normals = True
            md.use_clamp_overlap = True
            for p in me.polygons:
                if len(p.vertices) == 4 and not p.use_smooth:
                    p.use_smooth = True
            try:
                me.set_sharp_from_angle(angle=math.radians(35))
            except Exception:
                pass
        return ob


def box(name, mn, mx, mat, bev=0.004, seg=2):
    mb = MB(name, [mat]); mb.boxmm(mn, mx)
    return mb.done(bev, seg)


def img_plane(name, c, w, h, rz, mat, uv=(0, 0, 1, 1), rx=0.0, bend=0.0):
    """Vertical plane facing -Y locally, rotated by rz around Z (rz=0 faces -Y, PI faces +Y, PI/2 faces +X)."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    nx, nz = 6, 6
    verts = []
    for j in range(nz + 1):
        row = []
        for i in range(nx + 1):
            u, v = i / nx, j / nz
            x = (u - 0.5) * w; z = (v - 0.5) * h
            y = -bend * (1 - (2 * u - 1) ** 2)
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
            f.smooth = True
            for l in f.loops:
                vx = l.vert.co.x / w + 0.5; vz = l.vert.co.z / h + 0.5
                l[uvl].uv = (uv[0] + vx * (uv[2] - uv[0]), uv[1] + vz * (uv[3] - uv[1]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    ob = link(bpy.data.objects.new(name, me))
    ob.location = c; ob.rotation_euler = (rx, 0, rz)
    return ob


def camera_only(ob):
    ob.visible_diffuse = False; ob.visible_glossy = False
    ob.visible_transmission = False; ob.visible_volume_scatter = False; ob.visible_shadow = False


# ------------------------------------------------------------------ room shell
H = 2.7
HX0, HX1, HY0, HY1 = 0.0, 11.7, 0.0, 4.5      # hall (v9: 22 bookcases long, half-classroom deep)
L, D = HX1, HY1
CX0, CX1, CY0, CY1 = 0.0, 9.0, -2.4, 0.0      # entrance corridor
T = 0.2

box('floor', (-0.3, -2.7, -0.05), (14.3, 6.3, 0.0), M['floor'], 0)
box('ceiling', (-0.3, -2.7, H), (14.3, 6.3, H + 0.05), M['ceil'], 0)


def wall(name, axis, a0, a1, c, s, openings, mat=None, t=T):
    """Wall along axis ('x' or 'y') from a0..a1, interior face at c, thickness toward sign s.
    openings: list of (a, b, zb, zt)."""
    mat = mat or M['wall']
    mb = MB(name, [mat])
    def add(a, b, z0, z1):
        if b - a < 1e-4 or z1 - z0 < 1e-4:
            return
        lo, hi = (c, c + s * t) if s > 0 else (c + s * t, c)
        if axis == 'x':
            mb.boxmm((a, lo, z0), (b, hi, z1))
        else:
            mb.boxmm((lo, a, z0), (hi, b, z1))
    cur = a0
    for (a, b, zb, zt) in sorted(openings):
        add(cur, a, 0, H)
        add(a, b, 0, zb)
        add(a, b, zt, H)
        cur = b
    add(cur, a1, 0, H)
    return mb.done(0)


def window(name, axis, a, b, c, s, zb, zt, bays, blinds=True, frame=M['alu']):
    """Frame, mullions, glass and roller blinds in opening (a..b) on wall face c (outward sign s)."""
    mb = MB(name + '_frame', [frame])
    gm = MB(name + '_glass', [M['glass']])
    fw = 0.06; depth = 0.12
    mid = c + s * 0.10
    def bx(a0, a1, z0, z1, d0, d1, tgt=mb):
        if axis == 'x':
            tgt.boxmm((a0, min(d0, d1), z0), (a1, max(d0, d1), z1))
        else:
            tgt.boxmm((min(d0, d1), a0, z0), (max(d0, d1), a1, z1))
    d0, d1 = mid - depth / 2, mid + depth / 2
    bx(a, b, zb, zb + fw, d0, d1); bx(a, b, zt - fw, zt, d0, d1)
    bx(a, a + fw, zb, zt, d0, d1); bx(b - fw, b, zb, zt, d0, d1)
    w = (b - a) / bays
    for i in range(1, bays):
        x = a + i * w
        bx(x - fw / 2, x + fw / 2, zb, zt, d0, d1)
    # transom bar
    zt2 = zt - 0.45
    bx(a, b, zt2 - 0.03, zt2 + 0.03, d0, d1)
    bx(a, b, zb, zt, mid - 0.004, mid + 0.004, gm)
    # sill
    sill = MB(name + '_sill', [M['white']])
    if axis == 'x':
        sill.boxmm((a - 0.03, min(c - s * 0.04, c + s * 0.05), zb - 0.02), (b + 0.03, max(c - s * 0.04, c + s * 0.05), zb))
    else:
        sill.boxmm((min(c - s * 0.04, c + s * 0.05), a - 0.03, zb - 0.02), (max(c - s * 0.04, c + s * 0.05), b + 0.03, zb))
    sill.done(0.004)
    fo = mb.done(0.003)
    go = gm.done(0)
    go.visible_shadow = False
    if blinds:
        bl = MB(name + '_blind', [M['blind'], M['white']])
        for i in range(bays):
            x0 = a + i * w + 0.04; x1 = a + (i + 1) * w - 0.04
            drop = random.choice([0.25, 0.32, 0.4, 0.55, 0.3])
            zbot = zt - (zt - zb) * drop
            dd = c - s * 0.05
            if axis == 'x':
                bl.boxmm((x0, dd - 0.003, zbot), (x1, dd + 0.003, zt - 0.06), 0)
                bl.boxmm((x0, dd - 0.02, zbot - 0.025), (x1, dd + 0.02, zbot), 1)
                bl.boxmm((x0 - 0.01, dd - 0.05, zt - 0.08), (x1 + 0.01, dd + 0.05, zt), 1)
            else:
                bl.boxmm((dd - 0.003, x0, zbot), (dd + 0.003, x1, zt - 0.06), 0)
                bl.boxmm((dd - 0.02, x0, zbot - 0.025), (dd + 0.02, x1, zbot), 1)
                bl.boxmm((dd - 0.05, x0 - 0.01, zt - 0.08), (dd + 0.05, x1 + 0.01, zt), 1)
        bl.done(0.002)
    return fo


# ---- v3 shell: one room (x 0..14, y 0..6). West strip = 문 -> 비상문 (현재모습3), south = folding door.
M['fold'] = mat_plain('fold_panel', (0.80, 0.79, 0.75), 0.38, namt=0.05)
wall('wall_N_white', 'x', -0.2, 2.45, D, +1, [(0.35, 2.35, 0.0, 2.5)], M['wall'])
wall('wall_hall_N', 'x', 2.45, L + 0.2, D, +1, [], M['lime'])
wall('wall_hall_E', 'y', -0.2, D + 0.2, L, +1, [(0.35, D - 0.45, 0.9, 2.45)])
window('win_E', 'y', 0.35, D - 0.45, L, +1, 0.9, 2.45, 3)
wall('wall_hall_W', 'y', -0.2, D + 0.2, HX0, -1, [(0.5, D - 0.4, 1.5, 2.55)])
window('win_W', 'y', 0.5, D - 0.4, HX0, -1, 1.5, 2.55, 3)
# short wall with the 문 opening, then the folding door to the east wall
wall('partition', 'x', 0.0, 1.6, 0.12, -1, [(0.25, 1.45, 0.0, 2.15)], M['wall'], t=0.12)
wall('fold_header', 'x', 1.6, L, 0.12, -1, [(1.6, L, 0.0, 2.40)], M['wall'], t=0.12)
# folding door = glass panels in slim dark frames (transparent)
fd = MB('folding_door', [M['darkframe'], M['chrome']])
fg = MB('folding_glass', [M['glass']])
fd.boxmm((1.6, 0.0, 2.36), (L, 0.12, 2.40), 0)
fd.boxmm((1.6, 0.03, 0.0), (L, 0.09, 0.012), 0)
n = 16; pw = (L - 1.6) / n; fw = 0.035
for i in range(n):
    x0 = 1.6 + i * pw; x1 = x0 + pw
    for (a0, a1, z0, z1) in [(x0, x0 + fw, 0.015, 2.355), (x1 - fw, x1, 0.015, 2.355),
                             (x0, x1, 0.015, 0.11), (x0, x1, 2.30, 2.355)]:
        fd.boxmm((a0, 0.04, z0), (a1, 0.08, z1), 0)
    fg.boxmm((x0 + fw, 0.057, 0.11), (x1 - fw, 0.063, 2.30))
    if i % 2 == 1:
        fd.boxmm((x0 + 0.05, 0.08, 0.95), (x0 + 0.065, 0.10, 1.25), 1)
fd.done(0.002)
fgo = fg.done(0); fgo.visible_shadow = False
# outside corridor (not redesigned): plain walls, ceiling lights only
wall('cor_S', 'x', -0.2, L + 0.2, -2.4, -1, [])
wall('cor_W', 'y', -2.6, 0.0, 0.0, -1, [])
wall('cor_E', 'y', -2.6, 0.0, L, +1, [])
cdoor = MB('cor_doors', [M['darkframe'], M['oak']])
for dx in [6.2, 10.6]:
    cdoor.boxmm((dx - 0.05, -2.40, 0.0), (dx + 0.95, -2.36, 2.15), 0)
    cdoor.boxmm((dx, -2.36, 0.0), (dx + 0.9, -2.35, 2.10), 1)
cdoor.done(0.003)
for cx in [2.5, 6.5, 10.5]:
    Lt = bpy.data.lights.new(f'cor_led_{cx}', 'AREA'); Lt.shape = 'RECTANGLE'; Lt.size = 1.2; Lt.size_y = 0.14
    Lt.energy = 45; Lt.color = (1.0, 0.94, 0.86)
    link(bpy.data.objects.new(Lt.name, Lt)).location = (cx, -1.2, H - 0.035)
    led_c = MB(f'cor_ledf_{cx}', [M['led']]); led_c.boxmm((cx - 0.6, -1.27, H - 0.03), (cx + 0.6, -1.13, H - 0.024)); camera_only(led_c.done(0))

# 문 (closed, frosted) at x 0.25..1.45
df = MB('door_frames', [M['darkframe']])
for (mn, mx) in [((0.20, -0.02, 0), (0.27, 0.14, 2.17)), ((1.43, -0.02, 0), (1.50, 0.14, 2.17)),
                 ((0.20, -0.02, 2.12), (1.50, 0.14, 2.19))]:
    df.boxmm(mn, mx)
for (mn, mx) in [((0.27, 0.03, 0.0), (1.43, 0.08, 0.08)), ((0.27, 0.03, 2.04), (1.43, 0.08, 2.12)),
                 ((0.27, 0.03, 0.0), (0.34, 0.08, 2.12)), ((1.36, 0.03, 0.0), (1.43, 0.08, 2.12))]:
    df.boxmm(mn, mx)
df.boxmm((1.25, 0.08, 0.85), (1.28, 0.13, 1.15))
df.done(0.003)
dg = MB('door_glass', [M['frost']]); dg.boxmm((0.34, 0.05, 0.08), (1.36, 0.06, 2.04)); dgo = dg.done(0); dgo.visible_shadow = False

# 비상문 (kept) on north wall x 0.35..2.35 — curtain removed, glass gets clean sheet film:
# world-map print band at eye level, plain frosted film below and in the transom
ed = MB('exit_door_frame', [M['darkframe'], M['chrome']])
for (mn, mx) in [((0.35, D, 0), (0.42, D + 0.1, 2.5)), ((2.28, D, 0), (2.35, D + 0.1, 2.5)),
                 ((0.35, D, 2.43), (2.35, D + 0.1, 2.5)), ((0.42, D, 2.08), (2.28, D + 0.1, 2.14)),
                 ((1.33, D, 0.0), (1.37, D + 0.1, 2.08)), ((0.42, D, 0.0), (2.28, D + 0.1, 0.05))]:
    ed.boxmm(mn, mx, 0)
for xa in (0.55, 1.47):
    ed.cyl((xa + 0.35, D - 0.025, 1.02), 0.016, 0.66, 1, seg=12, rot=(0, PI / 2, 0))
    for xs in (xa + 0.04, xa + 0.66):
        ed.boxmm((xs - 0.015, D - 0.025, 1.0), (xs + 0.015, D, 1.04), 1)
ed.done(0.003)
eg = MB('exit_door_glass', [M['glass']]); eg.boxmm((0.42, D + 0.06, 0.05), (2.28, D + 0.07, 2.43)); ego = eg.done(0); ego.visible_shadow = False
FILMK = next((a.split('=', 1)[1] for a in argv if a.startswith('--film=')), 'A')
M['doorfilm'] = mat_image('doorfilm', ROOT + f'/film/door_{FILMK}.jpg', 0.5)
img_plane('door_film', (1.35, D + 0.032, 1.24), 1.86, 2.38, 0, M['doorfilm'])

# ceiling grid, LED fixtures, AC cassettes, sprinklers
cg = MB('ceiling_grid', [M['tbar']])
x = 0.0
while x <= L:
    cg.boxmm((x - 0.012, 0.0, H - 0.012), (x + 0.012, D, H)); x += 0.6
y = 0.0
while y <= D:
    cg.boxmm((0, y - 0.012, H - 0.012), (L, y + 0.012, H)); y += 0.6
cg.done(0)
LEDS = []
for xi in [0.6, 3.0, 5.4, 7.8, 9.9]:
    for yi in [1.2, 2.4, 3.6]:
        LEDS.append((xi + 0.6, yi, 1.2, 0.14, 'x'))
led_body = MB('led_housings', [M['alu']])
led_face = MB('led_faces', [M['led']])
for (cx, cy, lx, ly, ax) in LEDS:
    led_body.boxmm((cx - lx / 2 - 0.02, cy - ly / 2 - 0.02, H - 0.025), (cx + lx / 2 + 0.02, cy + ly / 2 + 0.02, H - 0.005))
    led_face.boxmm((cx - lx / 2, cy - ly / 2, H - 0.03), (cx + lx / 2, cy + ly / 2, H - 0.024))
    Lt = bpy.data.lights.new(f'led_{cx}_{cy}', 'AREA')
    Lt.shape = 'RECTANGLE'; Lt.size = lx; Lt.size_y = ly
    Lt.energy = 55; Lt.color = (1.0, 0.94, 0.86)
    lo_ = link(bpy.data.objects.new(Lt.name, Lt)); lo_.location = (cx, cy, H - 0.035)
led_body.done(0.003)
camera_only(led_face.done(0))
ac = MB('ac_cassettes', [M['white'], M['tbar']])
for (cx, cy) in [(5.4, 2.4), (8.9, 2.4)]:
    ac.boxmm((cx - 0.42, cy - 0.42, H - 0.045), (cx + 0.42, cy + 0.42, H), 0)
    for k in range(4):
        r = Euler((0, 0, k * PI / 2)).to_matrix()
        off = r @ Vector((0, 0.33, 0)); sz = r @ Vector((0.6, 0.06, 0.006))
        ac.box((cx + off.x, cy + off.y, H - 0.047), (abs(sz.x), abs(sz.y), 0.006), 1)
    ac.boxmm((cx - 0.22, cy - 0.22, H - 0.05), (cx + 0.22, cy + 0.22, H - 0.045), 1)
ac.done(0.006)
spr = MB('sprinklers', [M['chrome']])
for sx in [1.2, 3.0, 5.4, 7.8, 10.2]:
    for sy in [0.9, 3.3]:
        spr.cyl((sx, sy, H - 0.02), 0.025, 0.04, seg=12)
spr.done(0)

# exit sign above 비상문
ex = MB('exit_sign', [M['white'], M['exit']])
ex.boxmm((1.12, D - 0.05, 2.53), (1.58, D, 2.67), 0)
ex.boxmm((1.14, D - 0.055, 2.55), (1.56, D - 0.05, 2.65), 1)
ex.done(0.003)

# skirting
sk = MB('skirting', [M['white']])
for (mn, mx) in [((0, 0.12, 0), (0.25, 0.14, 0.08)), ((L - 0.02, 0.0, 0), (L, D, 0.08)),
                 ((0.0, 0.12, 0), (0.02, 0.45, 0.08)), ((2.35, D - 0.02, 0), (2.45, D, 0.08)), ((0.0, D - 0.02, 0), (0.35, D, 0.08))]:
    sk.boxmm(mn, mx)
sk.done(0.002)
# ------------------------------------------------------------------ books
BOOK_COLS = [(0.55, 0.10, 0.08), (0.12, 0.22, 0.42), (0.85, 0.75, 0.55), (0.10, 0.32, 0.25),
             (0.80, 0.45, 0.10), (0.92, 0.90, 0.84), (0.25, 0.25, 0.28), (0.45, 0.62, 0.78),
             (0.72, 0.20, 0.30), (0.95, 0.80, 0.20), (0.35, 0.50, 0.20), (0.60, 0.55, 0.70),
             (0.88, 0.60, 0.55), (0.18, 0.16, 0.14), (0.70, 0.82, 0.86), (0.96, 0.94, 0.90)]
PAGE = (0.86, 0.82, 0.72)


def srgb(c):
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)


def fill_books(mb, a0, a1, front, back, z0, hmax, axis='x', fill=0.85, lean_ok=True):
    """Books standing on shelf from a0..a1 along axis; spines toward 'front' coordinate."""
    s = 1 if front > back else -1
    depth_max = abs(front - back)
    a = a0 + random.uniform(0.0, 0.02)
    end = a0 + (a1 - a0) * fill
    while a < end:
        th = random.choice([0.012, 0.016, 0.02, 0.024, 0.03, 0.038, 0.045])
        h = min(hmax - 0.01, random.uniform(0.17, 0.30))
        d = min(depth_max - 0.01, random.uniform(0.13, 0.22))
        if a + th > a1:
            break
        col = srgb(random.choice(BOOK_COLS))
        col = tuple(max(0, min(1, v * random.uniform(0.8, 1.1))) for v in col)
        fr = front - s * (0.005 + random.uniform(0, 0.02))
        cd = fr - s * d / 2
        if axis == 'x':
            c = (a + th / 2, cd, z0 + h / 2); size = (th, d, h)
        else:
            c = (cd, a + th / 2, z0 + h / 2); size = (d, th, h)
        fs = mb.box(c, size, 0, col)
        for f in fs:
            f.normal_update()
            n = f.normal
            sp = n.y * s if axis == 'x' else n.x * s
            if abs(n.z) > 0.7 or sp < -0.7:
                mb._paint([f], 0, PAGE)
        if random.random() < 0.55:   # spine label band
            zb = z0 + h * random.uniform(0.55, 0.8)
            lab = srgb(random.choice([(0.95, 0.93, 0.88), (0.15, 0.15, 0.15), (0.9, 0.75, 0.3)]))
            if axis == 'x':
                mb.box((a + th / 2, fr + s * 0.0006, zb), (th * 0.8, 0.002, 0.03), 0, lab)
            else:
                mb.box((fr + s * 0.0006, a + th / 2, zb), (0.002, th * 0.8, 0.03), 0, lab)
        a += th + (0.0 if random.random() > 0.15 else random.uniform(0.002, 0.01))
    # leaning book at the end
    if lean_ok and a1 - a > 0.08 and random.random() < 0.6:
        th, h = 0.02, min(hmax - 0.03, 0.24)
        ang = random.uniform(0.25, 0.45)
        col = srgb(random.choice(BOOK_COLS))
        if axis == 'x':
            mb.box((a + 0.02 + h / 2 * math.sin(ang), front - s * 0.1, z0 + h / 2 * math.cos(ang)), (th, 0.17, h), 0, col, rot=(0, ang, 0))
        else:
            mb.box((front - s * 0.1, a + 0.02 + h / 2 * math.sin(ang), z0 + h / 2 * math.cos(ang)), (0.17, th, h), 0, col, rot=(-ang, 0, 0))


BOOKS = MB('books', [M['books']])


def shelf_unit(name, x0, x1, yb, yf, z0, rows, cols, mat=M['white'], back_mat=None, books=0.8,
               axis='x', top=True, empty_p=0.15, back=True):
    """Open cube shelving. axis='x': runs along x, back at yb, front at yf."""
    mb = MB(name, [mat] + ([back_mat] if back_mat else []))
    t = 0.018
    W = x1 - x0; cw = W / cols
    rh = rows
    zt = z0 + sum(rh)
    lo, hi = min(yb, yf), max(yb, yf)
    def B(a0, a1, b0, b1, c0, c1, mi=0):
        if axis == 'x':
            mb.boxmm((a0, b0, c0), (a1, b1, c1), mi)
        else:
            mb.boxmm((b0, a0, c0), (b1, a1, c1), mi)
    # verticals
    for i in range(cols + 1):
        a = x0 + i * cw
        B(a - t / 2, a + t / 2, lo, hi, z0, zt)
    # horizontals
    z = z0
    levels = [z0]
    for r in rh:
        z += r; levels.append(z)
    for z in levels:
        if z == zt and not top:
            continue
        B(x0 - t / 2, x1 + t / 2, lo, hi, z - t / 2, z + t / 2)
    # back panel
    sb = 1 if yb > yf else -1
    if back:
        B(x0, x1, yb - sb * 0.006 if sb > 0 else yb, yb if sb > 0 else yb + 0.006, z0, zt, 1 if back_mat else 0)
    ob = mb.done(0.002)
    if books:
        for i in range(cols):
            for j, r in enumerate(rh):
                if random.random() < empty_p:
                    continue
                zz = levels[j] + t / 2
                fill_books(BOOKS, x0 + i * cw + t / 2 + 0.005, x0 + (i + 1) * cw - t / 2 - 0.005,
                           yf - (0.004 if yf > yb else -0.004), yb, zz, r - t, axis,
                           fill=random.uniform(0.35, 0.95) * books)
    return ob


# ------------------------------------------------------------------ v10 north wall: original pine kept, reused bookcases stacked 4 rows and painted beige, English title on the lime band
M['beige'] = mat_plain('beige_paint', (0.70, 0.60, 0.45), 0.42, namt=0.05)
PX0, PX1 = 2.45, 2.9                        # original pine pilaster (kept), right next to the exit door
box('pilaster', (PX0, D - 0.28, 0.0), (PX1, D, H), M['pine'], 0.004)
sw = MB('switches', [M['switch']])
sw.boxmm((2.60, D - 0.29, 1.20), (2.68, D - 0.28, 1.32)); sw.boxmm((2.60, D - 0.29, 0.25), (2.68, D - 0.28, 0.33))
sw.done(0.002)
NCOL = 22; CW = (L - PX1) / NCOL
BX0 = PX1; BX1 = BX0 + 15 * CW; RX0, RX1 = BX1, L
SB, SF = D - 0.005, D - 0.33
# original bench (pine base, pine back cabinet, ledge) - left 3 sections, untouched
box('bench_cabinet', (BX0, D - 0.38, 0.0), (BX1, D, 0.92), M['pine'], 0.004)
box('bench_ledge', (BX0, D - 0.40, 0.92), (BX1, D, 0.95), M['pine_h'], 0.003)
base = MB('bench_base', [M['pine']])
x = BX0
while x < BX1:
    w = min(0.14, BX1 - x)
    base.boxmm((x + 0.003, D - 0.96, 0.0), (x + w - 0.003, D - 0.38, 0.36))
    x += w
base.done(0.004)
box('bench_plinth_shadow', (BX0, D - 0.90, 0.0), (BX1, D - 0.38, 0.02), M['black'], 0)
tot = BX1 - BX0 - 0.04
x = BX0 + 0.02
for w, mk in [(2.25, 'yellow'), (1.75, 'lav'), (2.2, 'yellow')]:
    x1 = x + tot * w / 6.2
    sc = MB('seat_' + mk, [M[mk]]); sc.boxmm((x + 0.004, D - 0.98, 0.36), (x1 - 0.004, D - 0.40, 0.47)); sc.done(0.035, 4)
    bc = MB('back_' + mk, [M['cream']])
    bc.box(((x + x1) / 2, D - 0.46, 0.70), (x1 - x - 0.008, 0.11, 0.42), rot=(math.radians(-8), 0, 0))
    bc.done(0.035, 4)
    x = x1
arm = MB('bench_arm', [M['yellow']]); arm.boxmm((BX0, D - 1.0, 0.36), (BX0 + 0.14, D - 0.38, 0.62)); arm.done(0.04, 4)
# reused cube bookcases, now 4 rows, painted beige
ROWS = [0.37, 0.37, 0.37, 0.37]
ZT = 0.95 + sum(ROWS)
shelf_unit('wall_shelves', BX0 + 0.02, BX1, SB, SF, 0.95, ROWS, 15, M['beige'], None, books=0.85, empty_p=0.10)
# right part: reused low window bookcases (2 rows) under 4 rows of cubes, same top line
shelf_unit('right_shelves', RX0, RX1 - 0.01, SB, SF, 0.0, [0.475, 0.475] + ROWS, 7, M['beige'], None, books=0.85, empty_p=0.10)
box('top_trim', (BX0, SF - 0.01, ZT), (L, D, ZT + 0.03), M['pine_h'], 0.003)
# English title on the remaining lime band, in the original sign style (white outline + colour), with tree cut-outs
box('title_fascia', (BX0, SF - 0.02, ZT + 0.03), (L, SF, H), M['lime'], 0.003)
FY = SF - 0.02
fontT = bpy.data.fonts.load(FONT)
TZ = (ZT + 0.03 + H) / 2 - 0.075


def title(txt, x, col, alx, name, size=0.17):
    for k, (off, extr, dy) in enumerate([(0.014, 0.005, FY - 0.001), (0.0, 0.012, FY - 0.013)]):
        cu = bpy.data.curves.new(f'{name}_{k}', 'FONT'); cu.body = txt; cu.font = fontT; cu.size = size
        cu.align_x = alx; cu.extrude = extr; cu.offset = off; cu.space_character = 1.08
        ob = link(bpy.data.objects.new(f'{name}_{k}', cu)); ob.location = (x, dy, TZ); ob.rotation_euler = (PI / 2, 0, 0)
        cu.materials.append(mat_plain(f'{name}_m{k}', (0.92, 0.92, 0.9) if k == 0 else col, 0.35))


XC = (BX0 + L) / 2
title('DONGI', XC - 0.09, srgb((0.10, 0.42, 0.78)), 'RIGHT', 'title_a')
title('LIBRARY', XC + 0.09, srgb((0.86, 0.18, 0.45)), 'LEFT', 'title_b')
tr = MB('title_trees', [M['white'], mat_plain('tree_green', srgb((0.30, 0.55, 0.22)), 0.5), mat_plain('tree_trunk', srgb((0.47, 0.32, 0.19)), 0.6)])
for (tx, s) in [(XC - 1.75, 1.0), (XC - 1.47, 0.8), (XC + 1.75, 1.0), (XC + 2.03, 0.8)]:
    cz = TZ + 0.08 * s
    tr.cyl((tx, FY - 0.003, cz), 0.095 * s, 0.006, 0, seg=32, rot=(PI / 2, 0, 0))
    tr.cyl((tx, FY - 0.009, cz), 0.08 * s, 0.006, 1, seg=32, rot=(PI / 2, 0, 0))
    tr.boxmm((tx - 0.012 * s, FY - 0.009, TZ - 0.04), (tx + 0.012 * s, FY - 0.003, cz - 0.05 * s), 2)
for (tx, tz, r, c) in [(XC - 2.2, TZ + 0.12, 0.035, (0.92, 0.50, 0.27)), (XC - 2.1, TZ + 0.06, 0.025, (0.39, 0.63, 0.86)), (XC + 2.35, TZ + 0.1, 0.03, (0.39, 0.63, 0.86))]:
    tr.cyl((tx, FY - 0.005, tz), r, 0.006, 1, seg=24, rot=(PI / 2, 0, 0))
tr.done(0.001)

M['letter'] = mat_plain('letter_green', (0.07, 0.17, 0.13), 0.35)


def wall_text(txt, loc, rot, size, name):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = txt; cu.font = fontT; cu.size = size
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = 0.004; cu.space_character = 1.12
    ob = link(bpy.data.objects.new(name, cu)); ob.location = loc; ob.rotation_euler = rot
    cu.materials.append(M['letter'])

# ------------------------------------------------------------------ hall: study zone kept (white tables, black chairs, TV)
def table(name, cx, cy, rz=0.0, w=1.6, d=0.8):
    t = MB(name, [M['tabletop'], M['steel'], M['black']])
    t.box((0, 0, 0.72), (w, d, 0.028), 0)
    t.box((0, 0, 0.700), (w - 0.04, d - 0.04, 0.012), 1)
    for sx in (-1, 1):
        px = sx * (w / 2 - 0.12)
        t.box((px, 0, 0.36), (0.05, 0.05, 0.68), 1)
        t.box((px, 0, 0.035), (0.06, d - 0.08, 0.03), 1)
        for sy in (-1, 1):
            t.box((px, sy * (d / 2 - 0.06), 0.012), (0.04, 0.05, 0.024), 2)
    t.box((0, 0, 0.62), (w - 0.24, 0.03, 0.04), 1)
    return t.done(0.004, 3, loc=(cx, cy, 0), rot=(0, 0, rz))


def task_chair(name, cx, cy, rz):
    c = MB(name, [M['mesh'], M['black'], M['chrome']])
    c.box((0, 0, 0.47), (0.48, 0.46, 0.07), 0)
    c.box((0, 0.25, 0.80), (0.44, 0.045, 0.46), 0, rot=(math.radians(10), 0, 0))
    c.box((0, 0.27, 0.56), (0.06, 0.03, 0.2), 1)
    c.box((0, 0.10, 0.43), (0.06, 0.32, 0.03), 1)
    c.cyl((0, 0, 0.27), 0.025, 0.34, 2, seg=16)
    for k in range(5):
        a = k * 2 * PI / 5 + 0.3
        c.box((0.15 * math.cos(a), 0.15 * math.sin(a), 0.085), (0.30, 0.04, 0.03), 1, rot=(0, 0, a))
        c.sphere((0.30 * math.cos(a), 0.30 * math.sin(a), 0.03), (0.028, 0.028, 0.028), 1, seg=(10, 6))
    for sx in (-1, 1):
        c.box((sx * 0.26, 0.05, 0.57), (0.025, 0.025, 0.18), 1)
        c.box((sx * 0.26, 0.02, 0.665), (0.055, 0.24, 0.025), 1)
    return c.done(0.006, 2, loc=(cx, cy, 0), rot=(0, 0, rz))


for i, x in enumerate([4.3, 5.9, 7.5]):
    for j, y in enumerate([1.6, 2.4]):
        table(f'table_{i}{j}', x + 0.8, y)
chair_spots = [(5.0, 0.75, 0.05), (6.6, 0.8, -0.08), (8.2, 0.72, 0.1),
               (4.9, 3.25, PI - 0.05), (6.7, 3.32, PI + 0.12), (8.3, 3.2, PI),
               (9.65, 2.0, PI / 2 + 0.2)]
for k, (x, y, r) in enumerate(chair_spots):
    task_chair(f'chair_{k}', x, y, r)
tv = MB('tv', [M['black'], M['screen'], M['steel']])
tv.box((0, 0, 1.30), (0.05, 1.46, 0.84), 0)
tv.box((-0.026, 0, 1.30), (0.002, 1.43, 0.81), 1)
tv.box((0.05, 0, 0.75), (0.07, 0.10, 1.5), 2)
tv.box((0.05, 0, 0.03), (0.6, 0.75, 0.04), 2)
for sy in (-1, 1):
    for sx in (-1, 1):
        tv.sphere((0.05 + sx * 0.25, sy * 0.33, 0.025), (0.025, 0.025, 0.025), 0)
tv.done(0.004, loc=(4.0, 0.45, 0), rot=(0, 0, -PI / 2))   # mobile screen parked by the folding door (window end now has the listening desk)
# ------------------------------------------------------------------ big-book tower (replaces 현재모습3 right-front bookcase): double-sided, 24 faces
COVERS = []


def cover(name, cx, cy, cz, rz, lean, cell, w=0.36, h=0.45):
    col, row = cell % 4, cell // 4
    u0, u1 = col / 4, (col + 1) / 4
    v1 = 1 - row / 3; v0 = v1 - 1 / 3
    b = MB(name + '_body', [M['paper'], M['books']])
    b.box((0, 0.006, 0), (w, 0.012, h), 0)
    ob = b.done(0.002, loc=(cx, cy, cz), rot=(-lean, 0, rz))
    off = Euler((-lean, 0, rz)).to_matrix() @ Vector((0, -0.0005, 0))
    img_plane(name, (cx + off.x, cy + off.y, cz + off.z), w, h, rz, M['cover_atlas'],
              (u0 + 0.003, v0 + 0.003, u1 - 0.003, v1 - 0.003), rx=-lean, bend=0.003)
    COVERS.append(name)


# ------------------------------------------------------------------ open bookcase: the existing entrance bookcase (현재모습3 right front) put back, back panel removed, beige
# existing entrance bookcase converted to a double-sided face-out display (covers showing), painted beige
TX, TYA, TYB = 2.70, 0.95, 2.15
tw = MB('faceout_display', [M['beige']])
tw.boxmm((TX - 0.30, TYA, 0.0), (TX + 0.30, TYB, 0.08))
tw.boxmm((TX - 0.015, TYA, 0.08), (TX + 0.015, TYB, 1.60))
for ye in (TYA, TYB):
    tw.boxmm((TX - 0.30, ye - 0.018, 0.0), (TX + 0.30, ye + 0.018, 1.63))
tw.boxmm((TX - 0.30, TYA - 0.018, 1.60), (TX + 0.30, TYB + 0.018, 1.63))
for sd in (-1, 1):
    for zt in [0.10, 0.62, 1.14]:
        a0, b0 = sorted((TX + sd * 0.015, TX + sd * 0.26)); tw.boxmm((a0, TYA, zt), (b0, TYB, zt + 0.02))
        a0, b0 = sorted((TX + sd * 0.25, TX + sd * 0.27)); tw.boxmm((a0, TYA, zt), (b0, TYB, zt + 0.07))
        tw.box((TX + sd * 0.09, (TYA + TYB) / 2, zt + 0.26), (0.018, TYB - TYA - 0.04, 0.46), 0, rot=(0, -sd * math.radians(12), 0))
tw.done(0.004)
kk = 0
for sd in (-1, 1):
    for t, zt in enumerate([0.10, 0.62, 1.14]):
        for i in range(3):
            cover(f'fo_{sd}_{t}_{i}', TX + sd * 0.23, TYA + 0.2 + i * 0.4, zt + 0.24, PI / 2 if sd > 0 else -PI / 2, math.radians(12), kk % 12, 0.30, 0.40)
            kk += 5
# ------------------------------------------------------------------ west strip: pine cabinet + open cubes under the windows (kept)
box('west_cabinet', (0.0, 0.5, 0.0), (0.42, D - 0.45, 0.85), M['pine'], 0.004)
box('west_cab_top', (0.0, 0.5, 0.85), (0.44, D - 0.45, 0.88), M['pine_h'], 0.003)

# plants
pm = MB('plants_pots', [M['pot'], M['soil']])
lm = MB('plants_leaves', [M['leaf']])


def plant(x, y, z, s=1.0, n=26):
    pm.cyl((x, y, z + 0.07 * s), 0.07 * s, 0.14 * s, 0, seg=24, r2=0.085 * s)
    pm.cyl((x, y, z + 0.135 * s), 0.078 * s, 0.01, 1, seg=24)
    for i in range(n):
        a = random.uniform(0, 2 * PI); el = random.uniform(0.3, 1.2)
        L_ = random.uniform(0.08, 0.15) * s
        cx = x + math.cos(a) * math.cos(el) * L_ * 0.8
        cy = y + math.sin(a) * math.cos(el) * L_ * 0.8
        cz = z + 0.14 * s + math.sin(el) * L_ * 0.9 + 0.03 * s
        lm.sphere((cx, cy, cz), (0.045 * s, 0.012 * s, 0.022 * s), 0, rot=(random.uniform(-0.5, 0.5), el - 0.6, a), seg=(8, 5))


for (x, y, z, s) in []:   # plants removed
    plant(x, y, z, s, 30 if s < 2 else 60)
pm.done(0.003); lm.done(0)

# ------------------------------------------------------------------ listening desk along the side (east) window: 5 seats, depth 0.5
CX0 = L - 0.50; DY0, DY1 = 0.30, D - 0.40; NS = 5; SW = (DY1 - DY0) / NS; DZ = 0.73
dk = MB('listen_desk', [M['pine_h'], M['beige']])
dk.boxmm((CX0, DY0, DZ - 0.03), (L - 0.005, DY1, DZ), 0)                      # top
dk.boxmm((L - 0.07, DY0, DZ), (L - 0.005, DY1, DZ + 0.08), 1)               # back upstand (cable channel)
dk.boxmm((CX0 + 0.05, DY0, DZ - 0.13), (L - 0.07, DY1, DZ - 0.03), 1)       # under-desk cable tray / apron
for k in range(NS + 1):
    y = DY0 + k * SW
    a, b = max(DY0, y - 0.02), min(DY1, y + 0.02)
    dk.boxmm((CX0 + 0.03, a, 0.0), (CX0 + 0.07, b, DZ - 0.03), 1)            # slim front legs
dk.done(0.004)
fn = MB('desk_dividers', [M['oat']])
for k in range(NS + 1):
    y = DY0 + k * SW
    a, b = max(DY0, y - 0.012), min(DY1, y + 0.012)
    fn.boxmm((CX0 + 0.06, a, DZ), (L - 0.07, b, DZ + 0.40))
fn.done(0.01, 3)
og = MB('desk_outlets', [M['white'], M['black']])
hk = MB('desk_hooks', [M['chrome']])
gear = MB('desk_gear', [M['black'], M['chrome'], M['oak'], M['screen'], M['white']])
for k in range(NS):
    yc = DY0 + (k + 0.5) * SW
    # power + USB module on the upstand
    og.boxmm((L - 0.074, yc - 0.10, DZ + 0.02), (L - 0.07, yc + 0.10, DZ + 0.065), 0)
    for dy in (-0.05, 0.0):
        og.cyl((L - 0.075, yc + dy, DZ + 0.042), 0.014, 0.003, 1, seg=16, rot=(0, PI / 2, 0))
    og.boxmm((L - 0.076, yc + 0.04, DZ + 0.035), (L - 0.074, yc + 0.075, DZ + 0.042), 1)
    og.boxmm((L - 0.076, yc + 0.04, DZ + 0.048), (L - 0.074, yc + 0.075, DZ + 0.055), 1)
    # headset hook under the front edge + headset
    hk.cyl((CX0 - 0.015, yc - 0.24, DZ - 0.045), 0.007, 0.04, seg=10, rot=(0, PI / 2, 0))
    hp = MB(f'desk_hp_{k}', [M['black'], M['oat']])
    for i in range(14):
        a_ = PI * i / 13
        hp.box((0.085 * math.cos(a_), 0, 0.085 * math.sin(a_) + 0.05), (0.014, 0.03, 0.022), 0, rot=(0, -a_ + PI / 2, 0))
    for sx in (-1, 1):
        hp.cyl((sx * 0.085, 0, 0.03), 0.045, 0.035, 0, seg=20, rot=(0, PI / 2, 0))
        hp.cyl((sx * 0.065, 0, 0.03), 0.038, 0.012, 1, seg=20, rot=(0, PI / 2, 0))
    hp.done(0.003, loc=(CX0 - 0.035, yc - 0.24, DZ - 0.045 - 0.135), rot=(0, 0, PI / 2))
    # audiobook / pen-book stand with a picture book
    gear.boxmm((L - 0.24, yc + 0.06, DZ), (L - 0.09, yc + 0.30, DZ + 0.02), 2)
    cover(f'desk_book_{k}', L - 0.15, yc + 0.18, DZ + 0.16, -PI / 2, math.radians(18), (k * 3 + 1) % 12, 0.22, 0.27)
    if k == 2:
        # laptop
        gear.boxmm((CX0 + 0.10, yc - 0.17, DZ), (CX0 + 0.33, yc + 0.17, DZ + 0.016), 4)
        gear.box((CX0 + 0.345, yc, DZ + 0.12), (0.008, 0.34, 0.22), 4, rot=(0, math.radians(14), 0))
        gear.box((CX0 + 0.339, yc, DZ + 0.12), (0.002, 0.31, 0.19), 3, rot=(0, math.radians(14), 0))
    else:
        # talking pen + small audio player
        gear.cyl((CX0 + 0.17, yc - 0.05, DZ + 0.011), 0.011, 0.15, 0, seg=12, rot=(PI / 2, 0, 0))
        gear.cyl((CX0 + 0.17, yc - 0.13, DZ + 0.011), 0.011, 0.02, 4, seg=12, rot=(PI / 2, 0, 0))
        gear.boxmm((CX0 + 0.24, yc - 0.15, DZ), (CX0 + 0.33, yc - 0.06, DZ + 0.025), 0)
og.done(0.002); hk.done(0); gear.done(0.002)


def kid_chair(name, cx, cy):
    ch = MB(name, [M['oak'], M['sage']])
    ch.boxmm((cx - 0.19, cy - 0.20, 0.42), (cx + 0.19, cy + 0.20, 0.45), 0)
    ch.boxmm((cx - 0.17, cy - 0.18, 0.45), (cx + 0.17, cy + 0.18, 0.48), 1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            ch.box((cx + sx * 0.16, cy + sy * 0.17, 0.21), (0.03, 0.03, 0.42), 0, rot=(sy * 0.05, -sx * 0.05, 0))
    ch.box((cx - 0.2, cy, 0.68), (0.025, 0.36, 0.16), 0, rot=(0, math.radians(-8), 0))
    for sy in (-1, 1):
        ch.boxmm((cx - 0.215, cy + sy * 0.15 - 0.015, 0.45), (cx - 0.19, cy + sy * 0.15 + 0.015, 0.62), 0)
    ch.done(0.006, 2)


for k in range(NS):
    kid_chair(f'desk_chair_{k}', CX0 - 0.36 + (0.04 if k % 2 else 0.0), DY0 + (k + 0.5) * SW + (0.03 if k == 1 else 0.0))
wall_text('LISTENING  DESK', (L - 0.012, (DY0 + DY1) / 2, 2.575), (PI / 2, 0, -PI / 2), 0.11, 'desk_text')

BOOKS.done(0.0015)
# ------------------------------------------------------------------ world, sun
world = bpy.data.worlds.new('world'); scene.world = world
world.use_nodes = True
wn = world.node_tree
bg = wn.nodes['Background']
env = wn.nodes.new('ShaderNodeTexEnvironment')
env.image = bpy.data.images.load(TEX + '/green_point_park_2k.hdr')
tc = wn.nodes.new('ShaderNodeTexCoord'); mp = wn.nodes.new('ShaderNodeMapping')
mp.inputs['Rotation'].default_value = (0, 0, math.radians(130))
wn.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
wn.links.new(mp.outputs['Vector'], env.inputs['Vector'])
wn.links.new(env.outputs['Color'], bg.inputs['Color'])
bg.inputs['Strength'].default_value = 1.6
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2; sun.angle = math.radians(1.5)
sun.color = (1.0, 0.93, 0.82)
so = link(bpy.data.objects.new('sun', sun))
so.rotation_euler = Euler((math.radians(55), 0, math.radians(-25)))   # light travels toward +y/-x and down

# ------------------------------------------------------------------ cameras
CAMS = {
    'current1': ((2.25, 3.3, 1.40), (11.2, 2.3), 16, 1440, 1920, -0.04),
    'current2': ((3.1, 0.9, 1.40), (8.7, 4.9), 14, 1920, 1440, 0.0),
    'current3': ((0.85, 0.22, 1.42), (1.25, D), 14, 1920, 1440, 0.0),
    'desk': ((9.6, 0.45, 1.40), (L, 2.6), 18, 1920, 1280, -0.04),
    'deskdetail': ((10.65, 1.15, 1.30), (L, 2.15), 24, 1920, 1280, -0.22),
    'exitdoor': ((1.75, 1.75, 1.45), (1.35, D), 18, 1920, 1280, 0.0),
    'title': ((7.3, 1.0, 1.55), (7.3, D), 18, 1920, 1280, 0.12),
    'hall': ((10.25, 0.3, 1.60), (2.0, 3.7), 16, 1920, 1280, -0.02),
}
for name, (loc, tgt, lens, rx, ry, sy) in CAMS.items():
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.sensor_fit = 'AUTO'
    cd.shift_y = sy; cd.clip_start = 0.05
    co = link(bpy.data.objects.new(name, cd)); co.location = loc
    d = Vector((tgt[0] - loc[0], tgt[1] - loc[1], 0.0))
    co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    co['res'] = (rx, ry)

PANOS = {
    'pano_entry': ((1.1, 1.1, 1.5), 0.0),
    'pano_center': ((5.8, 3.0, 1.5), 0.0),
    'pano_desk': ((10.2, 1.25, 1.45), 0.0),
}
PANO = '--pano' in argv
for name, (loc, yaw) in PANOS.items():
    cd = bpy.data.cameras.new(name); cd.type = 'PANO'
    try:
        cd.panorama_type = 'EQUIRECTANGULAR'
    except Exception:
        cd.cycles.panorama_type = 'EQUIRECTANGULAR'
    cd.clip_start = 0.05
    co = link(bpy.data.objects.new(name, cd)); co.location = loc
    co.rotation_euler = (PI / 2, 0, yaw - PI / 2)   # image center looks along +x rotated by yaw
    co['res'] = (3072, 1536)

# ------------------------------------------------------------------ render settings
scene.render.engine = 'CYCLES'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = 'GPU'
except Exception as e:
    print('GPU setup failed', e)
cy = scene.cycles
cy.samples = 64 if FINAL else 48
cy.adaptive_threshold = 0.04 if FINAL else 0.05
cy.use_denoising = True
try:
    cy.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transmission_bounces = 4
cy.caustics_reflective = False; cy.caustics_refractive = False
cy.sample_clamp_indirect = 8.0
cy.blur_glossy = 1.0
scene.view_settings.view_transform = 'AgX'
for look in ['AgX - Medium High Contrast', 'Medium High Contrast']:
    try:
        scene.view_settings.look = look; break
    except Exception:
        pass
scene.view_settings.exposure = -0.1
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_depth = '8'
scene.render.film_transparent = False

outdir = ROOT + ('/output/' + VER + '/renders' if FINAL else '/work/' + VER + '/previews')
os.makedirs(outdir, exist_ok=True)
if SAVE:
    bpy.ops.file.pack_all()
    os.makedirs(ROOT + '/output/' + VER + '', exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=ROOT + '/output/' + VER + '/scene.blend', compress=True)
pct = 100 if PANO else (100 if FINAL else 35)
if PANO:
    cy.samples = 48 if FINAL else 16; outdir = ROOT + ('/output/' + VER + '/pano' if FINAL else '/work/' + VER + '/previews'); os.makedirs(outdir, exist_ok=True)
    pct = 100 if FINAL else 25
for name in (PANOS if PANO else CAMS):
    if ONLY and name not in ONLY:
        continue
    co = bpy.data.objects[name]
    scene.camera = co
    scene.render.resolution_x, scene.render.resolution_y = co['res']
    scene.render.resolution_percentage = pct
    scene.render.filepath = f'{outdir}/{name}' + ('_' + FILMK if '--suffix' in argv else '') + '.png'
    bpy.ops.render.render(write_still=True)
    print('RENDERED', name)

