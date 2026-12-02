# KeyBlink の立体の絵を Blender で描き出す。共通の部品は同じフォルダの blendkit.py。
# 使い方: blender --background --factory-startup --python tools/art/render.py -- <出力フォルダ> [game|promo|all|<名前>]
# このあと python tools/art/pack.py <出力フォルダ> が assets/art/ に置く。
# 色は ui/kit.gd の定数をそのまま読む。1 単位 = 画面の 10 px。絵は画面の 2 倍の大きさ(遊ぶ場所の背景だけ等倍)。
#   ship.png         自機(上向きの三角の機体、幅 28 px)。Rect2(-18, -20, 36, 32)(真ん中が当たりの点)
#   small / fan / pillar / waller.png  敵 4 種(形はコードの形と同じ大きさ。体力の縁・白い光はコードが重ねる)
#   wall.png         壁の敵が落とす壁の 1 区切り(横 32 px × 高さ 16 px)。横に繰り返す
#   deep.png         遊ぶ場所の奥の基板(1032×720、等倍)。縦に繰り返して、ゆっくり下へ流す
#   promo-hero.png / promo-icon.png  README の見出しとアイコンの題材(背景は透明)
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import bpy  # noqa: E402
import blendkit as K  # noqa: E402

OUT = K.ARGS[0] if K.ARGS else "."
WHAT = K.ARGS[1] if len(K.ARGS) > 1 else "all"
os.makedirs(OUT, exist_ok=True)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_kit = open(os.path.join(ROOT, "ui", "kit.gd"), encoding="utf-8").read()
C = {m.group(1): "#" + m.group(2) for m in re.finditer(r'^const (C_\w+) := Color\("([0-9A-Fa-f]{6})"\)', _kit, re.M)}
PX = 0.1
SCALE = 2

RECTS = {  # 画面の px。真ん中が原点(ui/field.gd の形の中心)
    "ship": (-18, -20, 36, 32), "small": (-20, -20, 40, 40), "fan": (-28, -28, 56, 56), "pillar": (-26, -18, 52, 44),
    "waller": (-36, -18, 72, 36), "wall": (0, 0, 32, 16),
}


def P(x, y):
    return (x * PX, -y * PX)


def cam_rect(sc, rect, scale=SCALE, tilt=0.0):
    x, y, w, h = rect
    return K.ortho_cam(sc, w * PX, (int(round(w * scale)), int(round(h * scale))), (P(x + w / 2, 0)[0], P(0, y + h / 2)[1]), tilt)


def link(o):
    bpy.context.collection.objects.link(o)
    return o


def prism(name, pts, y0, y1, mat, bevel=0.06, angle=35):
    """画面の px の多角形(正面の形)を、奥行き y0〜y1(単位)へ押し出した板。"""
    bm = bmesh.new()
    vs = [bm.verts.new((P(x, y)[0], y0, P(x, y)[1])) for x, y in pts]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, y1 - y0, 0), verts=[e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new(name, me))
    o.data.materials.append(mat)
    if bevel:
        K.soften(o, bevel, 3, angle)
    return o


def stage(samples=64):
    sc = K.reset(samples)
    K.world(sc, "#3a3570", "#070614", 0.8)
    K.studio(0.9, 1.0, C["C_CYAN"])
    return sc


def glossy(name, hexcol, emit=0.0):
    return K.material(name, hexcol, rough=0.2, coat=0.8, emit=emit)


# ---- 自機: 上向きの三角の機体(ガラスの操縦席と、後ろの噴射口)。正面から見て三角に見える ----
def ship():
    w = 28.0
    h = w * 0.9
    tri = [(0, -h * 0.66), (w / 2, h * 0.34), (-w / 2, h * 0.34)]
    prism("hull", tri, -0.45, 0.45, glossy("hull", C["C_SHIP"]), bevel=0.12, angle=30)
    K.ball("canopy", 0.42, (0, -0.5, 0.1), (0.7, 0.55, 1.1), glossy("canopy", "#1a2a55"))
    K.rbox("stripe", 1.6, 0.18, 0.2, 0.06, (0, -0.42, P(0, h * 0.2)[1]), K.material("stripe", C["C_SHOT"], emit=1.5), seg=2)


# ---- 敵 4 種(色は kit.gd の ENEMY_COLORS、形はコードの形と同じ大きさ) ----
def small():
    m = glossy("gem", C["C_SMALL"])
    prism("gem", [(0, -16), (16, 0), (0, 16), (-16, 0)], -0.5, 0.5, m, bevel=0.35, angle=30)  # コードのひし形と同じ大きさ
    K.ball("core", 0.45, (0, -0.9, 0), (1, 0.4, 1), K.material("core", C["C_WHITE"], emit=1.5), seg=16)


def fan():
    m = glossy("fan", C["C_FAN"])
    K.torus("ring", 2.05, 0.32, (0, 0, 0), (90, 0, 0), m)
    K.cyl("disc", 1.75, 0.5, (0, 0.1, 0), (90, 0, 0), K.material("disc", "#3a2a10", rough=0.4, metallic=0.5), bevel=0.05)
    for k in range(5):  # 下向きの 5 つの砲口(コードの 5 本の線の向き)
        a = math.radians(-90 + (k - 2) * 30)
        K.cyl(f"gun{k}", 0.16, 0.6, (math.cos(a) * 1.25, -0.25, math.sin(a) * 1.25), (90, 0, 0), m, verts=16)
    K.ball("eye", 0.55, (0, -0.2, 0), (1, 0.6, 1), K.material("eye", C["C_FAN"], emit=2.0), seg=24)


def pillar():
    m = glossy("pillar", C["C_PILLAR"])
    prism("body", [(-22, -14), (22, -14), (0, 22)], -0.7, 0.7, m, bevel=0.16, angle=30)
    K.ball("lens", 0.5, (0, -0.75, P(0, 2)[1]), (1, 0.5, 1), K.material("lens", C["C_LASER"], emit=3.0), seg=24)


def waller():
    m = glossy("waller", C["C_WALLER"])
    K.rbox("body", 6.4, 2.8, 1.6, 0.35, (0, 0, 0), m)
    dark = K.material("slot", "#0d2a26", rough=0.5)
    for k in range(4):
        K.rbox(f"slot{k}", 0.9, 0.35, 0.2, 0.1, (-2.1 + k * 1.4, -0.82, -0.6), dark, seg=2)


def wall():
    sc = K.reset(64)
    K.world(sc, "#3a3570", "#070614", 0.6)
    K.sun_light(2.8)
    m = glossy("wall", C["C_WALLER"])
    K.rbox("bar", 30.0, 1.6, 1.0, 0.3, (1.6, 0, -0.8), m)  # 絵の外まで伸ばす(横に並べて継ぎ目が出ない)
    dark = K.material("seam", "#0d2a26", rough=0.6)
    K.rbox("seam", 0.25, 1.7, 1.1, 0.05, (0.12, -0.05, -0.8), dark, seg=2)
    cam_rect(sc, RECTS["wall"])
    return sc


# ---- 遊ぶ場所の奥の基板(1032×720 の等倍。縦に繰り返すので上下の端がつながる) ----
def deep():
    import random
    rnd = random.Random(5)
    sc = K.reset(48)
    sc.render.film_transparent = False
    K.world(sc, "#4a45a0", "#100c30", 0.9)
    K.sun_light(3.2, (30, 0, -20), "#d8d0ff")
    w, h = 103.2, 72.0
    K.rbox("board", w + 4, h + 4, 0.4, 0.0, (w / 2, 0.4, -h / 2), K.material("board", "#2a2560", rough=0.8))
    trace = K.material("trace", "#6a63c0", rough=0.4, metallic=0.3)
    pad = K.material("pad", "#a49fe0", rough=0.3, metallic=0.5)
    chip = K.material("chip", "#1a1640", rough=0.35, coat=0.4)
    glow_c = K.material("glowc", C["C_CYAN"], emit=2.5)
    glow_p = K.material("glowp", C["C_PINK"], emit=2.5)
    # 縦の配線(上下の端を越えて伸ばす)と、横に折れる配線
    for i in range(26):
        x = 2.0 + i * 4.0 + rnd.uniform(-0.6, 0.6)
        K.rbox(f"v{i}", 0.25, h + 8, 0.1, 0.0, (x, 0.15, -h / 2), trace, seg=1)
        for k in range(2):
            z = -rnd.uniform(4, h - 4)
            ln = rnd.choice((4.0, 8.0))
            K.rbox(f"hz{i}_{k}", ln, 0.25, 0.1, 0.0, (x + ln / 2 * rnd.choice((-1, 1)), 0.15, z), trace, seg=1)
            K.cyl(f"via{i}_{k}", 0.45, 0.2, (x, 0.05, z), (90, 0, 0), pad, verts=16)
    # 部品(上下の端に掛からない所に)
    for i in range(14):
        cx, cz = rnd.uniform(5, w - 5), -rnd.uniform(6, h - 6)
        cw, ch = rnd.choice(((6, 6), (8, 4), (4, 8), (10, 6)))
        K.rbox(f"chip{i}", cw, ch, 1.0, 0.25, (cx, -0.3, cz), chip)
        for k in range(int(cw / 1.2)):
            for s in (-1, 1):
                K.rbox(f"pin{i}_{k}_{s}", 0.35, 0.6, 0.15, 0.03, (cx - cw / 2 + 0.6 + k * 1.2, 0.0, cz + s * (ch / 2 + 0.3)), pad, seg=1)
        K.ball(f"led{i}", 0.3, (cx + cw / 2 - 0.7, -0.85, cz + ch / 2 - 0.7), (1, 0.5, 1), glow_c if i % 2 else glow_p, seg=12)
    K.ortho_cam(sc, w, (1032, 720), (w / 2, -h / 2))
    return sc


def promo():
    for kind in ("hero", "icon"):
        sc = K.hero_scene(kind, accent=C["C_CYAN"])
        root = link(bpy.data.objects.new("root", None))
        pre = set(bpy.data.objects)
        # キーボードの 3 段(キーの台)と、その上に浮かぶ自機・敵
        cap = K.material("cap", C["C_KEY"], rough=0.45, coat=0.3)
        edge = K.material("edge", C["C_CYAN"], emit=2.0)
        cols = 4
        for r in range(3):
            for c in range(cols):
                x = (c - cols / 2 + 0.5) * 1.0 + r * 0.25
                y = r * 1.0
                K.rbox(f"k{r}{c}", 0.86, 0.86, 0.35, 0.12, (x, y, 0.18), cap)
                if (r, c) == (1, cols // 2):
                    K.rbox(f"ke{r}{c}", 0.9, 0.9, 0.05, 0.12, (x, y, 0.37), edge)
        shipo = link(bpy.data.objects.new("ship_root", None))
        sp = set(bpy.data.objects)
        ship()
        for o in set(bpy.data.objects) - sp - {shipo}:
            if o.parent is None:
                o.parent = shipo
        shipo.rotation_euler = (math.radians(-60), 0, 0)
        shipo.location = (0.5, 1.0, 1.05)
        shipo.scale = (0.32, 0.32, 0.32)
        for name, fn, at in ((("small", small, (-0.9, 1.6, 2.2)), ("pillar", pillar, (0.7, 2.2, 2.6)), ("fan", fan, (1.7, 1.2, 1.7)))
                             if kind == "hero" else (("small", small, (-0.8, 1.6, 2.0)), ("pillar", pillar, (0.9, 1.8, 2.2)))):
            piv = link(bpy.data.objects.new(f"piv_{name}", None))
            ep = set(bpy.data.objects)
            fn()
            for o in set(bpy.data.objects) - ep - {piv}:
                if o.parent is None:
                    o.parent = piv
            piv.location = at
            piv.scale = (0.22, 0.22, 0.22)
        for o in set(bpy.data.objects) - pre:
            if o.parent is None and o is not root:
                o.parent = root
        root.rotation_euler = (0, 0, math.radians(-12))
        root.location = (0.5 if kind == "hero" else 0.0, -0.6, 0)
        if kind == "hero":  # 字の右(origin の左 1.4 単位〜右 2.8 単位)に収める
            root.scale = (0.8, 0.8, 0.8)
        K.render(sc, f"{OUT}/promo-{kind}.png")


OBJECTS = {"ship": ship, "small": small, "fan": fan, "pillar": pillar, "waller": waller}
if WHAT in ("game", "all"):
    for n, fn in OBJECTS.items():
        sc = stage()
        fn()
        cam_rect(sc, RECTS[n])
        K.render(sc, f"{OUT}/{n}.png")
    K.render(wall(), f"{OUT}/wall.png")
    K.render(deep(), f"{OUT}/deep.png")
if WHAT in ("promo", "all"):
    promo()
if WHAT in OBJECTS:
    sc = stage()
    OBJECTS[WHAT]()
    cam_rect(sc, RECTS[WHAT])
    K.render(sc, f"{OUT}/{WHAT}.png")
if WHAT in ("wall", "deep"):
    K.render({"wall": wall, "deep": deep}[WHAT](), f"{OUT}/{WHAT}.png")
