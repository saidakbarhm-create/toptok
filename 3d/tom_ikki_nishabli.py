"""Ikki nishabli tom: stropila tizimi, hisob-kitob va yig'ilish animatsiyasi.

Ishga tushirish:
  blender-python tom_ikki_nishabli.py CHIQISH_PAPKA [--still]
O'lchamlar metrda. Parametrlarni pastdagi P lug'atida o'zgartiring.
"""
import math
import sys

import bpy

P = {
    "uzunlik": 10.0,     # uy uzunligi (X)
    "eni": 8.0,          # uy eni (Y)
    "devor": 3.0,        # devor balandligi
    "qiyalik": 30.0,     # tom qiyaligi, gradus
    "qadam": 0.6,        # stropilalar orasidagi masofa
    "chiqish": 0.5,      # tomning devordan chiqib turishi (svess)
    "stropila": (0.05, 0.15),  # stropila kesimi: eni x balandligi
}

out = sys.argv[1]
still = "--still" in sys.argv

L, W, H = P["uzunlik"], P["eni"], P["devor"]
a = math.radians(P["qiyalik"])
ov = P["chiqish"]
b, h = P["stropila"]
rise = (W / 2) * math.tan(a)
raf_len = (W / 2 + ov) / math.cos(a)
n = int(L // P["qadam"]) + 1
step = L / (n - 1)

# Stropilaning pastki qirrasi mauerlat ustiga tegib turishi uchun tom tekisligini ko'taramiz.
y_m = W / 2 - 0.15
bottom = H + rise - y_m * math.tan(a) - h / 2 - h / (2 * math.cos(a))
Hr = H + (H + 0.15 - bottom)  # tom tekisligi uchun hisoblangan "devor" balandligi

# ---------- Hisob-kitob ----------
ridge_len = L + 2 * ov
area = 2 * ridge_len * raf_len
wood = 2 * n * raf_len * b * h + ridge_len * 0.1 * 0.2 + 2 * L * 0.15 * 0.15
print("=== HISOB ===")
print(f"Tom qiyaligi: {P['qiyalik']:.0f} gradus, konyok balandligi devordan: {rise:.2f} m")
print(f"Stropila uzunligi: {raf_len:.2f} m, soni: {2 * n} ta (har tomonda {n} ta, qadam {step:.2f} m)")
print(f"Tom yuzasi: {area:.1f} m2, qoplama (+10% chiqindi): {area * 1.1:.1f} m2")
print(f"Yog'och hajmi (stropila + konyok + mauerlat): {wood:.2f} m3")

# ---------- Sahna ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def material(name, rgba, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return m


WOOD = material("Yogoch", (0.62, 0.42, 0.22, 1))
WALL = material("Devor", (0.86, 0.84, 0.80, 1))
ROOF = material("Metallocherepitsa", (0.45, 0.08, 0.06, 1), rough=0.35, metal=0.6)
GROUND = material("Yer", (0.35, 0.45, 0.30, 1))


def box(name, loc, size, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = size
    o.data.materials.append(mat)
    return o


def appear(obj, frame):
    """Ob'ektni berilgan kadrdan boshlab ko'rsatadi."""
    if still:
        return
    obj.hide_render = True
    obj.keyframe_insert("hide_render", frame=1)
    obj.hide_render = False
    obj.keyframe_insert("hide_render", frame=frame)


box("Yer", (L / 2, 0, -0.05), (40, 40, 0.1), GROUND)

# Devorlar (30 sm)
t = 0.3
box("Devor_old", (L / 2, -W / 2 + t / 2, H / 2), (L, t, H), WALL)
box("Devor_orqa", (L / 2, W / 2 - t / 2, H / 2), (L, t, H), WALL)
box("Devor_chap", (t / 2, 0, H / 2), (t, W, H), WALL)
box("Devor_ong", (L - t / 2, 0, H / 2), (t, W, H), WALL)

# Mauerlat: devor ustidagi tayanch to'sin
for i, y in enumerate((-W / 2 + 0.15, W / 2 - 0.15)):
    appear(box(f"Mauerlat_{i}", (L / 2, y, H + 0.075), (L, 0.15, 0.15), WOOD), 8)

# Konyok to'sini
appear(box("Konyok", (L / 2, 0, Hr + rise - 0.1), (ridge_len, 0.1, 0.2), WOOD), 14)

# Stropilalar: o'rtasi chiqish chetidan konyokgacha bo'lgan kesmaning o'rtasida
mid_y = (W / 2 + ov) / 2
mid_z = Hr + rise - (W / 2 + ov) / 2 * math.tan(a) - h / 2
for i in range(n):
    x = i * step
    f = 18 + int(30 * i / max(n - 1, 1))
    appear(box(f"Stropila_L{i}", (x, -mid_y, mid_z), (b, raf_len, h), WOOD, (a, 0, 0)), f)
    appear(box(f"Stropila_R{i}", (x, mid_y, mid_z), (b, raf_len, h), WOOD, (-a, 0, 0)), f)
    # Har ikkinchi juftga rigel (ustki bog‘lovchi) yarim balandlikda
    if i % 2 == 0:
        zc = Hr + rise * 0.5
        span = W * 0.5
        appear(box(f"Rigel_{i}", (x + b, 0, zc), (b, span, 0.1), WOOD), f + 2)

# Qoplama: faqat bir tomonida, ichki tuzilma ko'rinib turishi uchun
cover = box("Qoplama", (L / 2, mid_y, mid_z + h / 2 + 0.02 / math.cos(a)),
            (ridge_len, raf_len, 0.02), ROOF, (-a, 0, 0))
appear(cover, 58)

# Kamera aylanib turadi
bpy.ops.object.empty_add(location=(L / 2, 0, H))
pivot = bpy.context.object
bpy.ops.object.camera_add(location=(L / 2 + 13, -13, H + 7))
cam = bpy.context.object
cam.parent = pivot
c = cam.constraints.new("TRACK_TO")
c.target = pivot
sc.camera = cam
if not still:
    pivot.rotation_euler[2] = 0
    pivot.keyframe_insert("rotation_euler", frame=1)
    pivot.rotation_euler[2] = math.radians(70)
    pivot.keyframe_insert("rotation_euler", frame=72)

bpy.ops.object.light_add(type="SUN", location=(0, 0, 20), rotation=(0.7, 0.3, 0.8))
bpy.context.object.data.energy = 3.5
world = bpy.data.worlds.new("Osmon")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.88, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.8

sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 24
sc.render.resolution_x, sc.render.resolution_y = 960, 540
sc.frame_start, sc.frame_end = 1, 72
if still:
    sc.frame_set(1)
    sc.render.filepath = out + "/tom_tuzilma.png"
    bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = out + "/f_"
    bpy.ops.render.render(animation=True)
