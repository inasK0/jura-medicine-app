"""Models the pill box and the pills, and renders the pictures the screens use.
Run: blender -b -P art/pillbox.py -- week today cover ...   (add --draft for a quick look)"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
DRAFT = '--draft' in args
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'renders')
CELL, HIGH = 1.0, 0.56


def srgb(code):
    v = [int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v] + [1]


def material(name, colour, rough=.35, transmission=0, ior=1.45, coat=0, subsurface=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF'].inputs
    p['Base Color'].default_value = srgb(colour)
    p['Roughness'].default_value = rough
    p['Transmission Weight'].default_value = transmission
    p['IOR'].default_value = ior
    p['Coat Weight'].default_value = coat
    p['Coat Roughness'].default_value = .06
    p['Subsurface Weight'].default_value = subsurface
    p['Subsurface Radius'].default_value = (.12, .06, .04)
    return m


def clear_plastic(name, tint, frost, rough):
    """Thin clear plastic. Light passes straight through, so what is inside stays bright."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    n.clear()
    clear, gloss, milk, glow = n.new('ShaderNodeBsdfTransparent'), n.new('ShaderNodeBsdfGlossy'), n.new('ShaderNodeBsdfDiffuse'), n.new('ShaderNodeEmission')
    foggy, cloud, body = (n.new('ShaderNodeMixShader') for _ in range(3))
    fresnel, side, front, out = n.new('ShaderNodeFresnel'), n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeMath'), n.new('ShaderNodeOutputMaterial')
    clear.inputs[0].default_value = srgb(tint)
    milk.inputs[0].default_value = glow.inputs[0].default_value = srgb('#F4FBFF')
    glow.inputs[1].default_value = 1.02
    gloss.inputs['Roughness'].default_value = rough
    fresnel.inputs[0].default_value = 1.45
    # Reflections only on the outside of a surface; the inside would turn black.
    front.operation = 'MULTIPLY_ADD'
    front.inputs[2].default_value = 0
    less = n.new('ShaderNodeMath'); less.operation = 'SUBTRACT'; less.inputs[0].default_value = 1
    link(side.outputs['Backfacing'], less.inputs[1]); link(fresnel.outputs[0], front.inputs[0]); link(less.outputs[0], front.inputs[1])
    cloud.inputs[0].default_value, foggy.inputs[0].default_value = .6, frost
    link(milk.outputs[0], cloud.inputs[1]); link(glow.outputs[0], cloud.inputs[2])
    link(clear.outputs[0], foggy.inputs[1]); link(cloud.outputs[0], foggy.inputs[2])
    link(front.outputs[0], body.inputs[0]); link(foggy.outputs[0], body.inputs[1]); link(gloss.outputs[0], body.inputs[2])
    link(body.outputs[0], out.inputs[0])
    return m


def add(mesh, mat, at=(0, 0, 0), turn=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.collection.objects.link(o)
    if mat and not mesh.materials:
        mesh.materials.append(mat)
    o.location, o.rotation_euler, o.parent = at, turn, parent
    return o


def smooth(mesh):
    for f in mesh.polygons:
        f.use_smooth = True
    return mesh


def block(name, w, d, h, corner, edge):
    """A box with round vertical corners and softened edges, standing on z = 0."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    up = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > h / 2]
    bmesh.ops.bevel(bm, geom=up, offset=corner, segments=12, profile=.5, affect='EDGES')
    flat = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-5 and len(e.link_faces) == 2
            and abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < .3]
    bmesh.ops.bevel(bm, geom=flat, offset=edge, segments=5, profile=.5, affect='EDGES')
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return smooth(mesh)


def cut(mesh, tool, at):
    """Takes one shape out of another and returns the result as a mesh."""
    a, b = add(mesh, None), add(tool, None, at)
    mod = a.modifiers.new('cut', 'BOOLEAN')
    mod.object, mod.operation, mod.solver = b, 'DIFFERENCE', 'EXACT'
    bpy.context.view_layer.update()
    done = bpy.data.meshes.new_from_object(a.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(a)
    bpy.data.objects.remove(b)
    done.name = mesh.name
    return smooth(done)


def ball(name, scale, stretch=0, half=None):
    """A sphere, squashed or pulled into a capsule. half keeps only one end."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=1)
    for v in bm.verts:
        x = v.co.z
        v.co = Vector((x * scale[0] + math.copysign(stretch, x) * (abs(x) > 1e-4), v.co.y * scale[1], v.co.x * scale[2]))
    if half:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(-half, 0, 0), clear_outer=True)
        edges = [e for e in bm.edges if len(e.link_faces) == 1]
        bmesh.ops.contextual_create(bm, geom=edges)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return smooth(mesh)


def disc(name, r, h, edge):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=r, radius2=r, depth=h)
    rim = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-5 and len(e.link_faces) == 2]
    bmesh.ops.bevel(bm, geom=rim, offset=edge, segments=8, profile=.5, affect='EDGES')
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return smooth(mesh)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
PLASTIC = clear_plastic('plastic', '#F8FCFF', .2, .1)
LID = clear_plastic('lid', '#FCFEFF', .09, .04)
RED = material('red', '#E5361F', rough=.42, coat=.25, subsurface=.15)
NAVY = material('navy', '#1B3FA8', rough=.12, coat=1)
WHITE = material('white', '#FFFFFF', rough=.12, coat=1, subsurface=.2)
MINT = material('mint', '#3DB88B', rough=.4, coat=.3, subsurface=.15)
AMBER = material('amber', '#F79400', rough=.08, coat=1, subsurface=.12)
LILAC = material('lilac', '#8E6BD8', rough=.4, coat=.3, subsurface=.15)

cup = cut(block('cup', CELL, CELL, HIGH, .2, .03), block('well', CELL - .13, CELL - .13, HIGH, .15, .05), (0, 0, .07))
cup.materials.clear(); cup.materials.append(PLASTIC)
lid = block('lid', CELL - .02, CELL - .02, .055, .19, .02)
tablet = cut(disc('tablet', .25, .15, .05), block('score', .7, .035, .2, .01, .004), (0, 0, .045))
tablet.materials.clear(); tablet.materials.append(RED)
oval = cut(ball('oval', (.31, .18, .105)), block('score2', .035, .6, .2, .01, .004), (0, 0, .07))
oval.materials.clear(); oval.materials.append(MINT)
gel = ball('gel', (.27, .165, .15))
small = ball('small', (.19, .19, .115))
cap_a, cap_b = ball('cap_a', (.135, .135, .135), .15, half=1), ball('cap_b', (.126, .126, .126), .16, half=-1)

PILLS = {
    'pressure': (.08, lambda at, turn: add(tablet, RED, at, turn)),
    'sugar': (.135, lambda at, turn: [add(cap_a, NAVY, at, turn), add(cap_b, WHITE, at, turn)]),
    'stomach': (.105, lambda at, turn: add(oval, MINT, at, turn)),
    'vitamin': (.15, lambda at, turn: add(gel, AMBER, at, turn)),
    'cholesterol': (.115, lambda at, turn: add(small, LILAC, at, turn)),
}
DOSES = [['pressure', 'sugar', 'stomach'], ['vitamin'], ['sugar'], ['cholesterol']]


def drop(name, x, y, floor, spin=0, tilt=(0, 0)):
    PILLS[name][1]((x, y, floor + PILLS[name][0]), (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(spin)))


def cell(x, y, pills=(), open_to=0, seed=0):
    """One compartment. open_to is how far the lid is turned back, in degrees."""
    add(cup, PLASTIC, (x, y, 0))
    a = -math.radians(open_to)
    back = CELL / 2 - .01
    hinge = bpy.data.objects.new('hinge', None)
    bpy.context.collection.objects.link(hinge)
    hinge.location, hinge.rotation_euler = (x, y + back, HIGH + .004), (a, 0, 0)
    add(lid, LID, (0, -back, 0), parent=hinge)
    spots = {1: [(0, 0)], 3: [(.2, .17), (-.13, .2), (.03, -.2)]}[len(pills)] if pills else []
    for i, (name, (dx, dy)) in enumerate(zip(pills, spots)):
        drop(name, x + dx, y + dy, .075, spin=(-18, 38, 8)[i] + seed * 37 % 50 - 20)


def light(kind, at, size, power, colour='#FFFFFF', to=(0, 0, 0), mirrored=True):
    d = bpy.data.lights.new(kind, 'AREA')
    d.shape, d.size, d.energy, d.color = 'DISK', size, power, srgb(colour)[:3]
    o = bpy.data.objects.new(kind, d)
    bpy.context.collection.objects.link(o)
    o.location, o.visible_glossy = at, mirrored
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()


def camera(at, to, lens=None, ortho=None):
    d = bpy.data.cameras.new('camera')
    o = bpy.data.objects.new('camera', d)
    bpy.context.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    if ortho:
        d.type, d.ortho_scale = 'ORTHO', ortho
    else:
        d.lens = lens
    scene.camera = o
    return d


def stage(colour, glow=.62):
    floor = material('floor', colour, rough=.8)
    bpy.ops.mesh.primitive_plane_add(size=200)
    bpy.context.object.data.materials.append(floor)
    world = bpy.data.worlds.new('world')
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = srgb('#FFF4F0')
    world.node_tree.nodes['Background'].inputs[1].default_value = glow


def reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)


def render(name, w, h, samples=110, clear=False):
    r, c = scene.render, scene.cycles
    r.engine = 'CYCLES'
    c.device, c.samples, c.use_denoising, c.denoiser = 'CPU', 14 if DRAFT else samples, True, 'OPENIMAGEDENOISE'
    c.use_adaptive_sampling, c.adaptive_threshold = True, .03
    c.max_bounces, c.transmission_bounces, c.transparent_max_bounces = 10, 10, 24
    c.caustics_reflective = c.caustics_refractive = False
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 40 if DRAFT else 100
    r.film_transparent = clear
    scene.view_settings.view_transform = 'Standard'
    r.image_settings.file_format = 'PNG' if clear else 'JPEG'
    r.image_settings.color_mode = 'RGBA' if clear else 'RGB'
    r.image_settings.quality = 90
    r.filepath = os.path.join(OUT, ('draft-' if DRAFT else '') + name + ('.png' if clear else '.jpg'))
    bpy.ops.render.render(write_still=True)
    print('SAVED', name, flush=True)


PINK = '#EE8F84'


def week():
    """Seen from above at a slight angle. 1 point on the 390 x 844 screen is U units."""
    U, tilt = 1.08 / 67, math.radians(16)
    stage(PINK)
    for row in range(7):
        for col in range(4):
            px, py = 258.5 - col * 67, 263.5 + row * 67
            x, y = (px - 195) * U, -(py - 422) * U / math.cos(tilt)
            now, missed = (row, col) == (3, 0), (row, col) == (1, 1)
            taken = row < 3 and not missed
            cell(x, y, () if taken else DOSES[col], 112 if now else 0, row * 4 + col)
    light('key', (-7, 7, 11), 5, 1150, to=(0, 0, 0))
    light('fill', (9, -6, 9), 8, 420, '#FFE1DA')
    d = 30
    camera((0, -math.sin(tilt) * d, math.cos(tilt) * d), (0, 0, 0), ortho=844 * U)
    render('week', 780, 1688)


def today():
    stage(PINK)
    for col in range(4):
        cell(-col * 1.1, 0, DOSES[col], 112 if col == 0 else 0, col)
    light('key', (-4, 2.5, 6), 2.2, 420)
    light('fill', (5, -4, 5), 5, 140, '#FFE1DA')
    light('rim', (3, 6, 3), 3, 200)
    camera((.5, -4.6, 5.6), (-.3, .1, .3), lens=58)
    render('today', 780, 1688)


def medicine():
    """Four tablets left, so there are four in the picture."""
    stage(PINK)
    for i, (dx, dy, spin) in enumerate([(0, 0, 12), (.02, -.015, 70), (-.015, .02, -30)]):
        drop('pressure', dx, dy, i * .152, spin=spin)
    PILLS['pressure'][1]((-.37, -.17, .235), (math.radians(68), 0, math.radians(-52)))
    light('key', (-3, 2.2, 4), 1.1, 260)
    light('fill', (4, -3, 3), 4, 60, '#FFE1DA')
    light('rim', (2.5, 4, 2), 2, 90)
    camera((.9, -3.1, 1.75), (-.13, 0, .3), lens=88)
    render('medicine', 780, 960)


def missed():
    stage('#6E2436', glow=.16)
    cell(0, 0, ['vitamin'], 0, 3)
    light('key', (-5, 1.2, 2.1), .7, 900, '#FFB37A')
    light('fill', (3, -5, 5), 5, 90, '#FF9FB0')
    camera((.55, -4.4, 4.2), (0, .05, .22), lens=74)
    render('missed', 780, 960)


def day():
    stage(PINK)
    tilt = math.radians(16)
    for col in range(4):
        cell(1.62 - col * 1.08, 0, () if col == 0 else DOSES[col], 0, col + 12)
    light('key', (-7, 7, 11), 5, 1150)
    light('fill', (9, -6, 9), 8, 420, '#FFE1DA')
    camera((0, -math.sin(tilt) * 30, math.cos(tilt) * 30), (0, 0, .2), ortho=5.1)
    render('day', 1170, 480)


def cover():
    stage(PINK)
    opened = {(3, 0): 112, (4, 2): 104, (2, 3): 118}
    for row in range(7):
        for col in range(4):
            missing = row < 3 and (row, col) != (1, 1)
            cell(1.62 - col * 1.08, 3.24 - row * 1.08, () if missing else DOSES[col], opened.get((row, col), 0), row * 4 + col)
    for name, x, y, spin in [('sugar', 3.35, -1.5, 25), ('pressure', 3.75, -2.6, 10), ('vitamin', 2.95, -3.2, -30), ('cholesterol', 3.05, -.35, 0), ('stomach', 4.2, -1.5, 60)]:
        drop(name, x, y, 0, spin=spin)
    light('key', (-6, 6, 8), 3, 1300, mirrored=False)
    light('fill', (9, -7, 8), 8, 330, '#FFE1DA')
    light('rim', (4, 9, 4), 4, 420, mirrored=False)
    camera((4.1, -10.6, 8.6), (1.62, -.35, 0), lens=50)
    render('cover', 2400, 1350, samples=80)


def pills():
    for name in PILLS:
        reset()
        world = scene.world or bpy.data.worlds.new('world')
        scene.world = world
        world.use_nodes = True
        world.node_tree.nodes['Background'].inputs[0].default_value = srgb('#FFF4F0')
        world.node_tree.nodes['Background'].inputs[1].default_value = .7
        PILLS[name][1]((0, 0, 0), (math.radians(28), 0, math.radians(-22)))
        light('key', (-3, 2.5, 4), 1.4, 200)
        light('fill', (4, -3, 3), 4, 60, '#FFE1DA')
        camera((0, 0, 10), (0, 0, 0), ortho=.72)
        render('pill-' + name, 420, 420, samples=64, clear=True)


SHOTS = {f.__name__: f for f in (week, today, medicine, missed, day, cover, pills)}
for shot in [a for a in args if not a.startswith('--')]:
    reset()
    SHOTS[shot]()
