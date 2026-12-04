# Blender script: builds 4 stylized travelers and renders lip-sync / blink frames.
# Run: Blender -b -P characters.py -- <outdir>
import bpy, sys, os, math

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/out"
os.makedirs(OUT, exist_ok=True)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, color, rough=0.6, emit=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    return m

def obj(kind, loc, scale=(1, 1, 1), color=(1, 1, 1), name=None, rot=(0, 0, 0), rough=0.6, **kw):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=loc, **kw)
    elif kind == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, location=loc, **kw)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=32, location=loc, **kw)
    elif kind == "cube":
        bpy.ops.mesh.primitive_cube_add(location=loc, **kw)
    elif kind == "torus":
        bpy.ops.mesh.primitive_torus_add(location=loc, **kw)
    o = bpy.context.active_object
    o.scale = scale
    o.rotation_euler = rot
    if name:
        o.name = name
    key = "m_%s_%.2f_%.2f_%.2f_%.2f" % ((name or kind),) + tuple(color) if False else "m_%.3f_%.3f_%.3f_%.2f" % (*color, rough)
    o.data.materials.append(mat(key, color, rough))
    if kind in ("sphere", "torus", "cyl", "cone"):
        bpy.ops.object.shade_smooth()
    return o

SKIN = (0.93, 0.72, 0.58)
SKIN_TAN = (0.80, 0.56, 0.40)
SKIN_OLD = (0.88, 0.68, 0.56)

def build(c):
    skin = c["skin"]
    # torso + shoulders
    obj("sphere", (0, 0.1, -0.5), (1.55, 0.85, 1.05), c["coat"], "torso")
    # collar / shirt V
    obj("cone", (0, -0.6, 0.25), (0.38, 0.12, 0.5), c.get("shirt", (0.92, 0.92, 0.9)), "shirt", rot=(math.pi, 0, 0))
    if c.get("tie"):
        obj("cube", (0, -0.76, -0.05), (0.07, 0.03, 0.35), c["tie"], "tie")
    obj("cyl", (0, 0, 0.6), (0.36, 0.36, 0.4), skin, "neck")
    # head
    obj("sphere", (0, 0, 1.6), (0.8, 0.85, 1.0), skin, "head")
    for s in (-1, 1):
        obj("sphere", (s * 0.79, 0.05, 1.58), (0.12, 0.08, 0.2), skin, "ear")
    # eyes
    for s in (-1, 1):
        obj("sphere", (s * 0.3, -0.72, 1.75), (0.16, 0.13, 0.14), (0.97, 0.97, 0.95), "eyewhite", rough=0.3)
        obj("sphere", (s * 0.3, -0.835, 1.75), (0.085, 0.04, 0.085), c["eyes"], "pupil", rough=0.2)
        lid = obj("sphere", (s * 0.3, -0.735, 1.75), (0.175, 0.14, 0.155), skin, "lid")
        lid["lid"] = True
        # brows
        obj("cube", (s * 0.3, -0.83, 1.95), (0.16, 0.03, 0.03), c["brow"], "brow",
            rot=(0, s * c.get("brow_tilt", 0.08), 0))
    # nose
    obj("sphere", (0, -0.9, 1.5), (0.11, 0.11, 0.13), [x * 0.95 for x in skin], "nose")
    # mouth (scaled per frame)
    m = obj("sphere", (0, -0.775, 1.2), (0.2, 0.06, 0.025), c.get("lip", (0.3, 0.05, 0.05)), "mouth", rough=0.4)
    m["mouth"] = True
    # cheeks blush for woman
    if c.get("blush"):
        for s in (-1, 1):
            obj("sphere", (s * 0.45, -0.66, 1.42), (0.13, 0.05, 0.08), (0.95, 0.55, 0.55), "blush")
    # ---- hair styles ----
    h = c["hair"]
    style = c["style"]
    if style == "quiff":
        obj("sphere", (0, 0.08, 2.3), (0.86, 0.9, 0.5), h, "hair")
        obj("sphere", (0.15, -0.5, 2.6), (0.5, 0.35, 0.25), h, "quiff", rot=(0.3, 0, 0.2))
        for s in (-1, 1):
            obj("sphere", (s * 0.72, 0.0, 1.95), (0.15, 0.4, 0.3), h, "side")
    elif style == "messy":
        obj("sphere", (0, 0.08, 2.28), (0.88, 0.92, 0.52), h, "hair")
        import random
        random.seed(4)
        for i in range(14):
            ang = -1.3 + i * 0.2
            obj("sphere", (math.sin(ang) * 0.62, -0.35 + abs(math.sin(ang)) * 0.3, 2.42 + random.uniform(-0.08, 0.12)),
                (0.26, 0.22, 0.2), h, "curl", rot=(random.uniform(-.5, .5), 0, random.uniform(-.6, .6)))
        for s2 in (-1, 1):
            obj("sphere", (s2 * 0.74, 0.0, 1.98), (0.16, 0.42, 0.34), h, "side")
        obj("sphere", (0.18, -0.68, 2.2), (0.32, 0.16, 0.14), h, "fringe", rot=(0.4, 0, 0.5))
        obj("sphere", (-0.22, -0.7, 2.18), (0.28, 0.15, 0.13), h, "fringe", rot=(0.4, 0, -0.4))
    elif style == "slick":
        obj("sphere", (0, 0.1, 2.28), (0.85, 0.9, 0.5), h, "hair")
        for s in (-1, 1):
            obj("sphere", (s * 0.74, 0.05, 1.9), (0.13, 0.45, 0.35), h, "side")
        # mustache
        for s in (-1, 1):
            obj("sphere", (s * 0.14, -0.86, 1.33), (0.17, 0.06, 0.05), h, "stache", rot=(0, s * -0.3, 0))
        # goatee
        obj("cone", (0, -0.6, 0.78), (0.14, 0.08, 0.2), h, "goatee", rot=(math.pi + 0.35, 0, 0))
        obj("sphere", (0, -0.75, 1.02), (0.1, 0.05, 0.08), h, "soulpatch")
    elif style == "long":
        obj("sphere", (0, 0.08, 2.28), (0.9, 0.93, 0.52), h, "hair")
        obj("sphere", (0, 0.35, 1.25), (1.0, 0.55, 1.25), h, "back")
        for s in (-1, 1):
            obj("sphere", (s * 0.72, -0.25, 1.35), (0.2, 0.3, 0.75), h, "lock")
        obj("sphere", (-0.25, -0.62, 2.38), (0.55, 0.25, 0.22), h, "bangs", rot=(0.5, 0, -0.35))
        for s in (-1, 1):
            obj("sphere", (s * 0.82, -0.05, 1.35), (0.05, 0.05, 0.05), (0.95, 0.8, 0.3), "earring", rough=0.2)
    elif style == "hat":
        for s in (-1, 1):
            obj("sphere", (s * 0.72, 0.05, 1.75), (0.15, 0.4, 0.35), h, "side")
        obj("cyl", (0, 0, 2.5), (0.85, 0.9, 0.35), c["hat"], "hatcrown")
        obj("cyl", (0, 0, 2.2), (1.3, 1.3, 0.035), c["hat"], "hatbrim")
        obj("cyl", (0, 0, 2.27), (0.87, 0.92, 0.07), (0.15, 0.1, 0.08), "hatband")
        # big grey mustache
        obj("sphere", (0, -0.86, 1.33), (0.33, 0.08, 0.07), h, "stache")
        # glasses
        for s in (-1, 1):
            obj("torus", (s * 0.3, -0.9, 1.75), (1, 1, 1), (0.1, 0.1, 0.1), "glass",
                rot=(math.pi / 2, 0, 0), major_radius=0.17, minor_radius=0.018)
        obj("cube", (0, -0.92, 1.77), (0.07, 0.015, 0.015), (0.1, 0.1, 0.1), "bridge")

def setup_scene():
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except Exception:
            pass
    sc.render.resolution_x = 640
    sc.render.resolution_y = 640
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    try:
        sc.view_settings.view_transform = "Standard"
    except Exception:
        pass
    # freestyle outline for a graphic-novel look
    try:
        sc.render.use_freestyle = False
        sc.render.line_thickness_mode = "ABSOLUTE"
        sc.render.line_thickness = 1.6
        ls = sc.view_layers[0].freestyle_settings.linesets[0]
        ls.linestyle.color = (0.08, 0.06, 0.05)
    except Exception as e:
        print("freestyle off:", e)
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.22, 0.2, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    bpy.ops.object.camera_add(location=(0, -8, 0.85), rotation=(math.pi / 2, 0, 0))
    cam = bpy.context.active_object
    cam.data.lens = 50
    sc.camera = cam
    def light(loc, energy, size, color=(1, 1, 1)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.active_object
        l.data.energy = energy
        l.data.size = size
        l.data.color = color
        d = [0 - loc[0], 0 - loc[1], 1.3 - loc[2]]
        l.rotation_euler = (0, 0, 0)
        # point at head
        import mathutils
        l.rotation_euler = mathutils.Vector(d).to_track_quat("-Z", "Y").to_euler()
    light((-3, -4, 3.5), 220, 3, (1.0, 0.92, 0.8))
    light((3.5, -3, 1.5), 70, 4, (0.7, 0.8, 1.0))
    light((0, 3, 3), 180, 2, (1.0, 0.85, 0.6))

def set_frame(mouth_open, blink):
    for o in bpy.data.objects:
        if o.get("mouth"):
            o.scale = (0.2 - 0.05 * mouth_open, 0.06, 0.025 + 0.1 * mouth_open)
        if o.get("lid"):
            o.hide_render = not blink

CHARS = {
    "stefan": dict(skin=(0.95, 0.78, 0.66), coat=(0.07, 0.07, 0.08), hair=(0.6, 0.47, 0.27), brow=(0.42, 0.32, 0.18),
                   eyes=(0.45, 0.6, 0.62), style="messy", shirt=(0.05, 0.05, 0.06), pants=(0.2, 0.27, 0.42)),
    "rares": dict(skin=(0.9, 0.7, 0.56), coat=(0.12, 0.17, 0.3), hair=(0.13, 0.08, 0.05), brow=(0.1, 0.06, 0.03),
                  eyes=(0.3, 0.18, 0.08), style="slick", shirt=(0.92, 0.92, 0.92), pants=(0.12, 0.14, 0.2), brow_tilt=0.0),
    "erik": dict(skin=SKIN, coat=(0.12, 0.25, 0.55), hair=(0.95, 0.8, 0.35), brow=(0.75, 0.6, 0.25),
                 eyes=(0.2, 0.45, 0.8), style="quiff", shirt=(0.95, 0.95, 0.95)),
    "dario": dict(skin=SKIN_TAN, coat=(0.32, 0.18, 0.1), hair=(0.12, 0.07, 0.04), brow=(0.1, 0.06, 0.03),
                  eyes=(0.25, 0.15, 0.08), style="slick", shirt=(0.2, 0.2, 0.22), brow_tilt=-0.15),
    "anya": dict(skin=(0.95, 0.76, 0.66), coat=(0.6, 0.1, 0.12), hair=(0.55, 0.2, 0.08), brow=(0.4, 0.15, 0.06),
                 eyes=(0.25, 0.5, 0.3), style="long", lip=(0.7, 0.1, 0.15), blush=True, shirt=(0.9, 0.85, 0.75), pants=(0.25, 0.12, 0.12)),
    "viktor": dict(skin=SKIN_OLD, coat=(0.35, 0.35, 0.36), hair=(0.72, 0.72, 0.72), brow=(0.6, 0.6, 0.6),
                   eyes=(0.3, 0.3, 0.35), style="hat", hat=(0.18, 0.2, 0.17), tie=(0.45, 0.08, 0.1),
                   shirt=(0.9, 0.9, 0.88)),
}

FRAMES = {"closed": (0.0, False), "mid": (0.5, False), "open": (1.0, False), "blink": (0.0, True)}

def empty(name, loc):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    e = bpy.context.active_object; e.name = name; return e

def parent(child, p):
    bpy.context.view_layer.update()
    child.parent = p
    child.matrix_parent_inverse = p.matrix_world.inverted()

BODY_PREFIX = ("torso", "shirt", "tie", "neck")

def full_body(c):
    """Adds lower body, legs, arms + pivots (Head, ArmL/R, LegL/R) for real-time animation."""
    heads = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(BODY_PREFIX)]
    pants = c.get("pants", (0.15, 0.15, 0.18))
    obj("cyl", (0, 0.1, -2.0), (1.1, 0.7, 0.75), c["coat"], "coatlow")
    root = empty("Root", (0, 0, 0))
    head = empty("Head", (0, 0, 0.6))
    for o in heads:
        parent(o, head)
    for side, s in (("L", 1), ("R", -1)):
        leg = empty("Leg" + side, (s * 0.45, 0.1, -2.6))
        parent(obj("cyl", (s * 0.45, 0.1, -3.9), (0.3, 0.3, 1.35), pants, "legmesh"), leg)
        parent(obj("sphere", (s * 0.45, -0.15, -5.3), (0.36, 0.55, 0.22), (0.12, 0.08, 0.06), "shoe", rough=0.3), leg)
        arm = empty("Arm" + side, (s * 1.3, 0.1, -0.05))
        parent(obj("cyl", (s * 1.5, 0.1, -1.15), (0.26, 0.26, 1.1), c["coat"], "armmesh", rot=(0, s * 0.18, 0)), arm)
        parent(obj("sphere", (s * 1.72, 0.05, -2.3), (0.26, 0.26, 0.28), c["skin"], "hand"), arm)
        parent(leg, root); parent(arm, root)
    parent(head, root)
    for o in bpy.data.objects:
        if o.parent is None and o is not root:
            parent(o, root)
    # stand on the ground: feet at z = 0
    root.location.z += 5.52

mode = sys.argv[sys.argv.index("--") + 2] if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 2 else ""
if mode == "glb":
    pick = sys.argv[sys.argv.index("--") + 3:]
    for name, c in CHARS.items():
        if pick and name not in pick:
            continue
        reset()
        build(c)
        set_frame(0.0, True)
        full_body(c)
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, f"{name}.glb"), export_format="GLB")
        print("EXPORTED", name)
    sys.exit(0)

only = sys.argv[sys.argv.index("--") + 2:] if "--" in sys.argv else []
for name, c in CHARS.items():
    if only and name not in only:
        continue
    reset()
    setup_scene()
    build(c)
    for fname, (mo, bl) in FRAMES.items():
        set_frame(mo, bl)
        bpy.context.scene.render.filepath = os.path.join(OUT, f"{name}_{fname}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", name, fname)
