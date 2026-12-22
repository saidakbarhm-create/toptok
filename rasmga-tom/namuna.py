"""Sinov uchun tomsiz g'ishtli uy rasmi: blender-python namuna.py CHIQISH.png
Devor 12 x 8 x 3.3 m. Burchaklarning rasmdagi o'rnini ham chiqaradi (yechimni tekshirish uchun)."""
import math
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

W, D, H = 12, 8, 3.3
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mat(n, rgb, brick=False, noise=0):
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = .85
    b.inputs["Base Color"].default_value = (*rgb, 1)
    if brick or noise:
        t = N.new("ShaderNodeTexBrick" if brick else "ShaderNodeTexNoise")
        c = N.new("ShaderNodeTexCoord")
        if brick:
            t.inputs["Color1"].default_value, t.inputs["Color2"].default_value = (.62, .40, .20, 1), (.45, .25, .12, 1)
            t.inputs["Mortar"].default_value = (.42, .39, .34, 1)
            for k, v in (("Scale", 1), ("Brick Width", .26), ("Row Height", .08), ("Mortar Size", .006)):
                t.inputs[k].default_value = v
            L.new(c.outputs["UV"], t.inputs["Vector"])
            L.new(t.outputs["Color"], b.inputs["Base Color"])
        else:
            t.inputs["Scale"].default_value, t.inputs["Detail"].default_value = noise, 10
            r = N.new("ShaderNodeValToRGB")
            r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .3, .7
            r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = [(*[x * k for x in rgb], 1) for k in (.6, 1.25)]
            L.new(c.outputs["Object"], t.inputs["Vector"])
            L.new(t.outputs["Fac"], r.inputs["Fac"])
            L.new(r.outputs["Color"], b.inputs["Base Color"])
    return m


G, B, Y, Q = mat("gisht", (.5, .3, .15), True), mat("beton", (.36, .35, .33), noise=3), mat("yer", (.26, .24, .15), noise=7), mat("qora", (.015, .015, .018))
O = mat("barg", (.06, .11, .03), noise=4)


def box(x0, x1, y0, y1, z0, z1, m):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new("b")
    me.from_pydata(v, [], f)
    uv = me.uv_layers.new()
    for p in me.polygons:
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (c.x + c.y, c.z)
    me.materials.append(m)
    me.update()
    o = bpy.data.objects.new("b", me)
    sc.collection.objects.link(o)


def wall(n, ops, put):
    """n uzunlikdagi devor, ops = [(boshi, oxiri, past, tepa)]."""
    e = 0
    for a, b, lo, hi in ops + [(n, n, 0, 0)]:
        put(e, a, 0, H - .25, G)
        if b > a:
            put(a, b, 0, lo, G) if lo else None
            put(a, b, hi, H - .25, G)
            put(a - .15, b + .15, hi, hi + .18, B)
        e = b
    put(0, n, H - .25, H, B)
    put(0, n, -.02, .45, B)


T = .35
wall(W, [(1.3, 3.1, .95, 2.5), (4.6, 5.9, .45, 2.6), (7.3, 8.9, .95, 2.5), (9.9, 11.2, .95, 2.5)], lambda a, b, z0, z1, m: box(a - (.01 if m == B and not a else 0), b, 0 - (.01 if m == B else 0), T, z0, z1, m))
wall(D, [(1.6, 3.2, .95, 2.5), (5, 6.6, .95, 2.5)], lambda a, b, z0, z1, m: box(0 - (.01 if m == B else 0), T, max(a, T), b, z0, z1, m))
box(W - T, W, T, D, 0, H, G)
box(T, W, D - T, D, 0, H, G)
box(T, W - T, T, D - T, H - .2, H - .02, B)
box(1, W - 1, 3.6, 3.7, 0, H - .3, Q)
box(3, 3.1, 1, D - 1, 0, H - .3, Q)
box(-60, 80, -40, 90, -.3, 0, Y)
box(-14, 40, 17, 17.3, 0, 2, B)
random.seed(4)
for x, y, s in ((-1, 27, 3), (-5, 26, 2.4), (30, 13, 2.8), (35, 11, 2.3), (27, 16, 2.2)):
    for i in range(9):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=s * random.uniform(.3, .55), location=(x + random.uniform(-1, 1) * s * .7, y, 2 + s * random.uniform(.0, 1.1)))
        bpy.context.object.data.materials.append(O)
        tx = bpy.data.textures.new("t", "CLOUDS")
        tx.noise_scale = .35
        d = bpy.context.object.modifiers.new("d", "DISPLACE")
        d.texture, d.strength = tx, .9
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
N, L = w.node_tree.nodes, w.node_tree.links
c, s, r = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB")
L.new(c.outputs["Generated"], s.inputs[0]); L.new(s.outputs["Z"], r.inputs[0]); L.new(r.outputs[0], N["Background"].inputs[0])
r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (.62, .74, .86, 1), (.13, .29, .62, 1)
r.color_ramp.elements[1].position = .7
N["Background"].inputs[1].default_value = .9
sun = bpy.data.lights.new("q", "SUN")
sun.energy, sun.angle = 3.6, .01
so = bpy.data.objects.new("q", sun)
so.rotation_euler = (math.radians(48), 0, math.radians(25))
sc.collection.objects.link(so)
cam = bpy.data.cameras.new("k")
cam.lens, cam.sensor_width = 26, 36
co = bpy.data.objects.new("k", cam)
co.location = (-5.2, -9.6, 1.65)
co.rotation_euler = (Vector((4.2, 1, 2.35)) - co.location).to_track_quat("-Z", "Y").to_euler()
sc.collection.objects.link(co)
sc.camera = co
sc.render.engine, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", 48, True
sc.render.resolution_x, sc.render.resolution_y, sc.render.threads_mode = 1400, 1050, "AUTO"
sc.view_settings.view_transform = "Standard"
sc.render.filepath = sys.argv[1]
bpy.context.view_layer.update()
for n, p in dict(A=(0, 0, H), B=(0, D, H), C=(W, 0, H), A0=(0, 0, 0), B0=(0, D, 0), C0=(W, 0, 0)).items():
    v = world_to_camera_view(sc, co, Vector(p))
    print("NUQTA", n, round(v.x, 4), round(1 - v.y, 4))
bpy.ops.render.render(write_still=True)
