"""Dirt-bike wheel for the HQ pull-to-refresh, modelled procedurally (16 Dec).
Side view, transparent background. run(out=..., frames=N, deg=10, blur=False, size=256)
36 knobs and 36 spokes -> the wheel repeats every 10 degrees, so a short frame loop covers any spin."""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix

R_TYRE = 0.30          # outer radius of the tyre carcass (m)
TW = 0.11              # tread width
R_RIM = 0.215          # rim outer radius
N = 36

def clear():
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.curves):
        for d in list(coll): coll.remove(d)

def mat(name, base, metal=0.0, rough=0.5, coat=0.0, spec=0.5):
    m = bpy.data.materials.new(name)
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if coat: b.inputs["Coat Weight"].default_value = coat
    b.inputs["Specular IOR Level"].default_value = spec
    return m

def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent: ob.parent = parent
    return ob

def lathe(name, profile, segs=96, m=None, parent=None):
    """profile: list of (radius, y) points; revolved around the Y axis (the axle)."""
    bm = bmesh.new()
    rings = []
    for k in range(segs):
        a = 2 * math.pi * k / segs
        rings.append([bm.verts.new((r * math.cos(a), y, r * math.sin(a))) for r, y in profile])
    for k in range(segs):
        A, B = rings[k], rings[(k + 1) % segs]
        for i in range(len(profile) - 1):
            bm.faces.new((A[i], A[i + 1], B[i + 1], B[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = link(bpy.data.objects.new(name, me), parent)
    if m: me.materials.append(m)
    return ob

def box(name, size, m, parent, taper=0.72):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        if v.co.z > 0: v.co.x *= taper; v.co.y *= taper
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(name, me), parent); me.materials.append(m)
    bev = ob.modifiers.new("bev", "BEVEL"); bev.width = min(size) * 0.22; bev.segments = 3
    return ob

def cyl(name, p1, p2, r, m, parent, verts=8):
    d = Vector(p2) - Vector(p1); L = d.length
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=L)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = link(bpy.data.objects.new(name, me), parent); me.materials.append(m)
    ob.matrix_world = Matrix.Translation((Vector(p1) + Vector(p2)) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    return ob

def build():
    clear()
    rubber = mat("rubber", (0.006, 0.006, 0.007), 0, 0.55, spec=0.18)
    rubber_lit = mat("knob", (0.009, 0.009, 0.01), 0, 0.5, spec=0.25)
    gold = mat("gold", (0.93, 0.62, 0.17), 1.0, 0.27)
    chrome = mat("chrome", (0.92, 0.92, 0.93), 1.0, 0.06)
    alu = mat("alu", (0.75, 0.75, 0.77), 1.0, 0.28)
    dark = mat("dark", (0.03, 0.03, 0.035), 0.6, 0.4)
    steel = mat("steel", (0.8, 0.8, 0.82), 1.0, 0.2)
    gold_satin = mat("gold_satin", (0.9, 0.58, 0.15), 1.0, 0.42)
    disc_m = mat("disc", (0.42, 0.42, 0.44), 1.0, 0.3)

    root = link(bpy.data.objects.new("Wheel", None))   # empty; spin = rotation about Y
    # tyre carcass: rounded cross-section from rim bead to crown
    prof = []
    for i in range(17):
        t = -math.pi / 2 + math.pi * i / 16
        prof.append((R_RIM + 0.012 + (R_TYRE - R_RIM - 0.012) * max(math.cos(t), 0) ** 0.55, TW / 2 * math.sin(t)))
    lathe("tyre", prof, 144, rubber, root)
    # knobs: centre row + staggered shoulder pairs
    for k in range(N):
        a = 2 * math.pi * k / N
        for (rr, y, sz) in [(R_TYRE + 0.014, 0.0, (0.042, 0.05, 0.03))] + [(R_TYRE + 0.004, s * 0.042, (0.032, 0.026, 0.026)) for s in (-1, 1)]:
            if y and k % 2: continue
            ob = box(f"knob{k}_{y}", sz, rubber_lit, root)
            ob.location = (rr * math.cos(a), y, rr * math.sin(a))
            ob.rotation_euler = (0, -a + math.pi / 2, 0)
        a2 = 2 * math.pi * (k + .5) / N
        for s in (-1, 1):
            ob = box(f"sh{k}_{s}", (0.03, 0.022, 0.022), rubber_lit, root)
            ob.location = ((R_TYRE - 0.004) * math.cos(a2), s * 0.05, (R_TYRE - 0.004) * math.sin(a2))
            ob.rotation_euler = (0, -a2 + math.pi / 2, 0)
    # rim: a channel (U section), gold
    rim = [(R_RIM + 0.006, -0.034), (R_RIM - 0.012, -0.033), (R_RIM - 0.024, -0.016), (R_RIM - 0.027, 0.0), (R_RIM - 0.024, 0.016), (R_RIM - 0.012, 0.033), (R_RIM + 0.006, 0.034)]
    lathe("rim", rim, 144, gold, root)
    # hub: chrome barrel with two flanges, a bolt ring and an end cap
    lathe("hub", [(0.0, -0.06), (0.04, -0.06), (0.045, -0.045), (0.045, 0.045), (0.04, 0.06), (0.0, 0.06)], 64, alu, root)
    for y in (-0.03, 0.03):
        lathe(f"flange{y}", [(0.03, y - 0.005), (0.07, y - 0.004), (0.073, y), (0.07, y + 0.004), (0.03, y + 0.005)], 64, chrome, root)
    # bare axle end: hex nut, washer, hollow axle (no hub cap)
    lathe("washer", [(0.012, -0.061), (0.021, -0.061), (0.022, -0.0595), (0.021, -0.058), (0.012, -0.058)], 48, steel, root)
    cyl("nut", (0, -0.0605, 0), (0, -0.0715, 0), 0.0165, steel, root, 6)
    bpy.data.objects["nut"].modifiers.new("b", "BEVEL").width = 0.0012
    cyl("axle", (0, -0.07, 0), (0, -0.077, 0), 0.0095, alu, root, 24)
    cyl("bore", (0, -0.0765, 0), (0, -0.0775, 0), 0.0058, dark, root, 24)
    for k in range(20):   # dome bolts on the face of the hub
        a = 2 * math.pi * k / 20
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.0045)
        me = bpy.data.meshes.new("bolt"); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        ob = link(bpy.data.objects.new(f"bolt{k}", me), root); me.materials.append(chrome)
        ob.location = (0.06 * math.cos(a), -0.036, 0.06 * math.sin(a))
    # spokes: 36, alternate flanges, laced tangentially (cross pattern)
    for k in range(N):
        a = 2 * math.pi * k / N
        y = -0.03 if k % 2 else 0.03
        tw = math.radians(48) * (1 if (k // 2) % 2 else -1)
        p1 = (0.066 * math.cos(a), y, 0.066 * math.sin(a))
        p2 = ((R_RIM - 0.026) * math.cos(a + tw), y * 0.25, (R_RIM - 0.026) * math.sin(a + tw))
        cyl(f"spoke{k}", p1, p2, 0.0019, steel, root)
        cyl(f"nip{k}", p2, tuple(Vector(p2) * 0.97), 0.0042, chrome, root, 6)
    # wave (petal) brake disc on the camera side, outboard of the spokes
    bm = bmesh.new(); outer = []; inner = []; M = 180
    for i in range(M):
        t = 2 * math.pi * i / M
        ro = 0.104 + 0.0055 * math.cos(12 * t)
        outer.append((ro * math.cos(t), ro * math.sin(t))); inner.append((0.043 * math.cos(t), 0.043 * math.sin(t)))
    yd = -0.052
    vo = [bm.verts.new((x, yd, z)) for x, z in outer]; vi = [bm.verts.new((x, yd, z)) for x, z in inner]
    for i in range(M):
        j = (i + 1) % M; bm.faces.new((vo[i], vo[j], vi[j], vi[i]))
    me = bpy.data.meshes.new("disc"); bm.to_mesh(me); bm.free()
    dob = link(bpy.data.objects.new("disc", me), root); me.materials.append(disc_m)
    sol = dob.modifiers.new("t", "SOLIDIFY"); sol.thickness = 0.005
    for k in range(24):   # drilled holes (dark insets)
        a = 2 * math.pi * k / 24; r = 0.092 if k % 2 else 0.084
        cyl(f"hole{k}", (r * math.cos(a), yd - 0.0035, r * math.sin(a)), (r * math.cos(a), yd - 0.0025, r * math.sin(a)), 0.0036, dark, root, 12)
    # disc bolted straight to the hub: six hex bolts on its inner ring
    for k in range(6):
        a = 2 * math.pi * k / 6 + math.pi / 6
        cyl(f"dbolt{k}", (0.052 * math.cos(a), yd - 0.0025, 0.052 * math.sin(a)), (0.052 * math.cos(a), yd - 0.0075, 0.052 * math.sin(a)), 0.0058, steel, root, 6)
    lathe("dring", [(0.043, yd - 0.0026), (0.062, yd - 0.0026)], 96, dark, root)
    # valve stem poking out of the rim
    av = math.radians(200)
    cyl("valve", ((R_RIM - 0.026) * math.cos(av), -0.01, (R_RIM - 0.026) * math.sin(av)), ((R_RIM - 0.052) * math.cos(av), -0.01, (R_RIM - 0.052) * math.sin(av)), 0.0035, chrome, root, 10)
    # raised rib around the sidewall near the bead
    lathe("rib", [(R_RIM + 0.024, -0.05), (R_RIM + 0.028, -0.051), (R_RIM + 0.032, -0.05)], 144, rubber_lit, root)
    return root

def stage(size):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    sc.render.resolution_x = sc.render.resolution_y = size; sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "AgX"
    try: sc.view_settings.look = "AgX - Punchy"
    except TypeError as e: print("look:", e)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); link(cam)
    cam.data.type = "ORTHO"; cam.data.ortho_scale = 0.68
    cam.location = (0, -2, 0); cam.rotation_euler = (math.radians(90), 0, 0)
    # tiny yaw so the hub and knobs show some depth
    cam.location = Matrix.Rotation(math.radians(-14), 4, "Z") @ cam.location
    cam.rotation_euler.z = math.radians(-14)
    sc.camera = cam
    w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World"); sc.world = w
    # studio world seen only by reflections: bright soft top, dark floor; diffuse/camera rays see near-black
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB"); lp = nt.nodes.new("ShaderNodeLightPath"); mix = nt.nodes.new("ShaderNodeMixShader")
    dark_bg = nt.nodes.new("ShaderNodeBackground"); studio = nt.nodes.new("ShaderNodeBackground")
    dark_bg.inputs["Color"].default_value = (0.02, 0.018, 0.02, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    e = ramp.color_ramp.elements; e[0].position = 0.42; e[0].color = (0.015, 0.015, 0.017, 1); e[1].position = 0.78; e[1].color = (0.85, 0.85, 0.88, 1)
    mid = e.new(0.55); mid.color = (0.12, 0.12, 0.13, 1)
    nt.links.new(ramp.outputs["Color"], studio.inputs["Color"]); studio.inputs["Strength"].default_value = 1.2
    nt.links.new(lp.outputs["Is Glossy Ray"], mix.inputs["Fac"]); nt.links.new(dark_bg.outputs[0], mix.inputs[1]); nt.links.new(studio.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    def area(name, loc, power, size, color=(1, 1, 1)):
        L = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA")); link(L)
        L.data.energy = power; L.data.size = size; L.data.color = color; L.location = loc
        L.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    area("key", (-1.2, -1.6, 1.4), 130, 1.2)                    # top-left soft key
    area("rim", (1.4, 1.0, 0.6), 140, 0.6, (1, .92, .85))      # warm edge light from behind right
    area("fill", (0.8, -1.8, -0.6), 12, 2.0, (.85, .9, 1))     # cool low fill
    area("strip", (0, -1.2, 1.6), 70, 0.3)                    # thin top strip for chrome glints
    # big softbox behind the camera, seen only in reflections (the disc, gold and chrome face the camera)
    L = bpy.data.objects.new("softbox", bpy.data.lights.new("softbox", "AREA")); link(L)
    L.data.energy = 140; L.data.shape = "RECTANGLE"; L.data.size = 2.4; L.data.size_y = 0.9
    L.location = Matrix.Rotation(math.radians(-14), 4, "Z") @ Vector((0.5, -3.0, 0.9))
    L.rotation_euler = (Vector((0, 0, 0)) - L.location).to_track_quat("-Z", "Y").to_euler()
    L.visible_diffuse = False

def run(out="wheel", frames=1, deg=10.0, blur=False, size=256, **_):
    root = build(); stage(size)
    sc = bpy.context.scene
    sc.render.use_motion_blur = blur
    if blur: sc.render.motion_blur_shutter = 1.0
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    files = []
    for f in range(frames):
        ang = math.radians(deg) * f / max(frames, 1)
        if blur:   # keyframe a fast spin so Cycles blurs it: ~ 60 deg per frame
            sc.frame_set(1); root.rotation_euler = (0, ang, 0); root.keyframe_insert("rotation_euler", frame=1)
            root.rotation_euler = (0, ang + math.radians(60), 0); root.keyframe_insert("rotation_euler", frame=2)
            sc.frame_set(1)
        else:
            root.rotation_euler = (0, ang, 0)
        sc.render.filepath = f"{out}_{f:02d}.png"
        bpy.ops.render.render(write_still=True); files.append(sc.render.filepath)
    tris = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    return {"files": files, "faces": tris, "objects": len(bpy.data.objects)}

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    kw = dict(zip(argv[::2], argv[1::2]))
    kw = {k.lstrip("-"): (int(v) if v.isdigit() else (v == "1" if k == "--blur" else v)) for k, v in kw.items()}
    if "blur" in kw: kw["blur"] = kw["blur"] in (1, True, "1")
    print("@@JSON@@" + json.dumps(run(**kw)))
