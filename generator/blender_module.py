"""Blender (5.x, background): turn a SolidCraft module envelope into four printable
colour regions.

flatpak run org.blender.Blender -b -P $REPO/generator/blender_module.py -- \
    ENVELOPE.stl LAYOUT.json OUT_PREFIX [--seed 1]

Regions (one closed mesh each, touching but not overlapping):
  black  foundation + tray pockets, underside ID engraved
  slate  walls (course grooves + staggered joints), door jambs, flagstones
  beige  capstones (with small inner overhang), worn flagstones, door thresholds
  white  bones on the floor (rooms 2-4, corridors 1)
Writes OUT_PREFIX_{black,slate,beige,white}.stl, OUT_PREFIX.stl (all), .blend,
_preview.png and _checks.json. Absolute paths only (flatpak).
"""
import sys, os, json, math, random, argparse
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser()
ap.add_argument("envelope"); ap.add_argument("layout"); ap.add_argument("out")
ap.add_argument("--seed", type=int, default=1)
a = ap.parse_args(argv)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from envelope_ts import inset, world, IF  # same polygon maths as the envelope

P = IF["pitch_mm"]; g = IF["footprint_clearance_mm"]; F = IF["foundation_top_mm"]
t = IF["wall_thickness_mm"]; FH = IF["flagstone_height_mm"]; MG = IF["mortar_gap_mm"]
FLOOR = F + FH; TOP = FLOOR + IF["wall_height_above_floor_mm"]; CAP = IF["capstone_height_mm"]
COURSE = IF["masonry_course_mm"]; GD = IF["masonry_groove_depth_mm"]
rng = random.Random(a.seed)
L = json.load(open(a.layout))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"; sc.unit_settings.scale_length = 0.001
coll = sc.collection


# ---------------------------------------------------------------- helpers
def prism(name, poly, z0, z1):
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z0)) for x, y in poly]
    f = bm.faces.new(vs)
    bmesh.ops.extrude_face_region(bm, geom=[f])
    top = [v for v in bm.verts if abs(v.co.z - z0) < 1e-9 and v not in vs]
    for v in bm.verts:
        if v not in vs: v.co.z = z1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); return o


def box(name, x0, y0, z0, x1, y1, z1):
    return prism(name, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)


def obox(name, c, u, w, d, z0, z1):
    """Box centred at c (2D) with half-extent w along unit u and d across it."""
    n = (-u[1], u[0])
    pts = [(c[0] + sx * w * u[0] + sy * d * n[0], c[1] + sx * w * u[1] + sy * d * n[1])
           for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return prism(name, pts, z0, z1)


def join(objs, name):
    objs = [o for o in objs if o is not None]
    if not objs: return None
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    objs[0].name = name; return objs[0]


def boolean(target, tool, op, keep=False, self_=False):
    m = target.modifiers.new(op, "BOOLEAN"); m.operation = op; m.object = tool
    m.solver = "EXACT"; m.use_self = self_
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=m.name)
    if not keep: bpy.data.objects.remove(tool)
    return target


def copy(o, name):
    c = o.copy(); c.data = o.data.copy(); c.name = name; coll.objects.link(c); return c


def zslab(name, z0, z1, pad=50):
    return box(name, bx0 - pad, by0 - pad, z0, bx1 + pad, by1 + pad, z1)


def dbg(tag, o):
    if os.environ.get("DF_DEBUG"): print("DBG", tag, stats(o))


def stats(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    v = bm.calc_volume(signed=True); nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free(); return v, nm


# ---------------------------------------------------------------- envelope
bpy.ops.wm.stl_import(filepath=a.envelope)
env = bpy.context.selected_objects[0]; env.name = "Envelope"
cs = [env.matrix_world @ Vector(c) for c in env.bound_box]
bx0, by0 = min(c.x for c in cs), min(c.y for c in cs)
bx1, by1 = max(c.x for c in cs), max(c.y for c in cs)
ox = bx0 - g                                   # module grid origin in X (side-by-side layout)
poly, Hc = world(L); poly = [(x + ox, y) for x, y in poly]
Fg, In = inset(poly, g), inset(poly, g + t)

# exits: gap rectangles in the wall band, and their direction
gaps = []
for e in L["exits"]:
    x, y = e["cell"]; X0, Y0 = ox + x * P, (Hc - y - 1) * P
    lo, hi = g + t, P - g - t
    if e["side"] == "N": r = (X0 + lo, Y0 + P - g - t, X0 + hi, Y0 + P - g)
    elif e["side"] == "S": r = (X0 + lo, Y0 + g, X0 + hi, Y0 + g + t)
    elif e["side"] == "E": r = (X0 + P - g - t, Y0 + lo, X0 + P - g, Y0 + hi)
    else: r = (X0 + g, Y0 + lo, X0 + g + t, Y0 + hi)
    gaps.append((e, r))

# ---------------------------------------------------------------- black: foundation
black = boolean(copy(env, "black"), zslab("cutF", -1, F), "INTERSECT")
# underside ID, mirrored so it reads from below, centred in the first floor cell away from pockets
bpy.ops.object.text_add(location=(0, 0, 0))
txt = bpy.context.active_object; txt.data.body = L["id"].upper()
txt.data.size = 4.5; txt.data.align_x = "CENTER"; txt.data.align_y = "CENTER"; txt.data.extrude = 0
bpy.ops.object.convert(target="MESH")
cx = sum(p[0] for p in In) / len(In); cy = sum(p[1] for p in In) / len(In)
idw = txt.dimensions.x
txt.scale = (-1, 1, 1) if idw < P - 12 else (-(P - 12) / idw, (P - 12) / idw, 1)
bpy.ops.object.transform_apply(scale=True)
bm = bmesh.new(); bm.from_mesh(txt.data)
geom = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
for v in [g_ for g_ in geom["geom"] if isinstance(g_, bmesh.types.BMVert)]: v.co.z = IF["underside_id_depth_mm"] + 0.2
for v in bm.verts:
    if v.co.z < 0.1: v.co.z = -0.2
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(txt.data); bm.free()
# place in the cell containing the floor centroid, at the cell centre (pockets are at vertices)
ccx = ox + (math.floor((cx - ox) / P) + 0.5) * P; ccy = (math.floor(cy / P) + 0.5) * P
txt.location = (ccx, ccy, 0); bpy.ops.object.transform_apply(location=True)
boolean(black, txt, "DIFFERENCE")

# ---------------------------------------------------------------- walls
walls = boolean(copy(env, "walls"), zslab("cutW", F, TOP + 1), "INTERSECT")
# split the clean envelope first: slate below the capstone course, beige above
slate_walls = boolean(copy(walls, "slate_walls"), zslab("cutS", F - 1, TOP - CAP), "INTERSECT")
caps = boolean(walls, zslab("cutC", TOP - CAP, TOP + 1), "INTERSECT"); caps.name = "caps"
dbg("slate_walls", slate_walls); dbg("caps", caps)
# door jambs: slate pilasters beside each door gap, on the room side, sunk 0.3 into the wall
jambs, jamb_rects = [], []
for e, (x0, y0, x1, y1) in gaps:
    if e["type"] not in ("door", "entrance_door"): continue
    jw, jd = IF["door_jamb_mm"][1], IF["door_jamb_mm"][0]
    if e["side"] in "NS":
        yy0, yy1 = (y0 - jd, y0 + 0.3) if e["side"] == "N" else (y1 - 0.3, y1 + jd)
        jamb_rects += [(x0 - jw, yy0, x0, yy1), (x1, yy0, x1 + jw, yy1)]
    else:
        xx0, xx1 = (x0 - jd, x0 + 0.3) if e["side"] == "E" else (x1 - 0.3, x1 + jd)
        jamb_rects += [(xx0, y0 - jw, xx1, y0), (xx0, y1, xx1, y1 + jw)]
jambs = [box("j", r[0], r[1], F, r[2], r[3], TOP - CAP) for r in jamb_rects]
jamb_obj = join(jambs, "jambs")
# the jambs grown by half a mortar joint: flagstones stay clear of them
jamb_gap = join([box("jg", bx0_ - MG / 2, by0_ - MG / 2, F - 1, bx1_ + MG / 2, by1_ + MG / 2, FLOOR + 2)
                 for (bx0_, by0_, bx1_, by1_) in jamb_rects], "jamb_gap")
if jamb_obj:
    boolean(slate_walls, copy(jamb_obj, "jcopy"), "UNION", self_=True)
    dbg("slate_walls+jambs", slate_walls)
# masonry: horizontal course grooves and staggered vertical joints on both faces
cutters = []
z = F + FH + COURSE
while z < TOP - CAP - 1.0:
    outer = boolean(prism("go", Fg, z, z + 0.6), prism("gi", inset(Fg, GD), z - 1, z + 2), "DIFFERENCE")
    inner = boolean(prism("ho", inset(In, -GD), z, z + 0.6), prism("hi", In, z - 1, z + 2), "DIFFERENCE")
    cutters += [outer, inner]; z += COURSE
course = 0; z = F + FH
while z < TOP - CAP - 0.5:
    z1 = min(z + COURSE, TOP - CAP - 0.4)   # never reach the slate/cap split plane
    for pg, sgn in ((Fg, 1), (In, -1)):
        n = len(pg)
        for i in range(n):
            p0, p1 = Vector(pg[i]), Vector(pg[(i + 1) % n]); d = p1 - p0; Ln = d.length
            if Ln < 4: continue
            u = d / Ln; nrm = Vector((-u.y, u.x)) * sgn   # into the wall band
            s_ = (rng.uniform(2, 6) if course % 2 else rng.uniform(5, 9))
            while s_ < Ln - 2:
                c = p0 + u * s_ + nrm * (GD / 2 - 0.1)
                cutters.append(obox("vj", (c.x, c.y), (u.x, u.y), 0.3, GD / 2 + 0.1, z + 0.6, z1))
                s_ += rng.uniform(6.5, 10.5)
    course += 1; z += COURSE
cut = join(cutters, "masonry_cutter")
boolean(slate_walls, cut, "DIFFERENCE", self_=True)
dbg("slate_walls_masonry", slate_walls)
# capstone inner overhang (0.6 mm into the room), not across exit gaps
ring = boolean(prism("ro", In, TOP - CAP, TOP), prism("ri", inset(In, IF["capstone_inner_overhang_mm"]), TOP - CAP - 1, TOP + 1), "DIFFERENCE")
for e, (x0, y0, x1, y1) in gaps:
    boolean(ring, box("rg", x0 - 1, y0 - 1, TOP - CAP - 1, x1 + 1, y1 + 1, TOP + 1), "DIFFERENCE") if e["side"] in "NS" else \
        boolean(ring, box("rg", x0 - 1, y0 - 1, TOP - CAP - 1, x1 + 1, y1 + 1, TOP + 1), "DIFFERENCE")
dbg("caps", caps); dbg("ring", ring)
boolean(caps, ring, "UNION")
dbg("caps+ring", caps)

# ---------------------------------------------------------------- flagstones
stones = []
W = round((max(p[0] for p in poly) - ox) / P)
for i in range(W):
    for j in range(Hc):
        x0, y0 = ox + i * P, j * P
        pat = rng.choice(["1", "1", "2h", "2v", "4", "3"])
        if pat == "1": rs = [(0, 0, 1, 1)]
        elif pat == "2h": rs = [(0, 0, 1, .5), (0, .5, 1, 1)]
        elif pat == "2v": rs = [(0, 0, .5, 1), (.5, 0, 1, 1)]
        elif pat == "3": rs = [(0, 0, .5, 1), (.5, 0, 1, .5), (.5, .5, 1, 1)]
        else: rs = [(0, 0, .5, .5), (.5, 0, 1, .5), (0, .5, .5, 1), (.5, .5, 1, 1)]
        for (u0, v0, u1, v1) in rs:
            h = FH + rng.uniform(-0.15, 0.1)
            stones.append(box("st", x0 + u0 * P + MG / 2, y0 + v0 * P + MG / 2, F, x0 + u1 * P - MG / 2, y0 + v1 * P - MG / 2, F + h))
floor_stones = join(stones, "stones")
boolean(floor_stones, prism("floorIn", inset(In, MG / 2), F - 1, FLOOR + 2), "INTERSECT")  # mortar joint at the wall foot
if jamb_gap: boolean(floor_stones, jamb_gap, "DIFFERENCE")
if jamb_obj: bpy.data.objects.remove(jamb_obj)
# exit gap floors: beige threshold for doors, slate stone for openings
thresholds, gapstones = [], []
for e, (x0, y0, x1, y1) in gaps:
    m2 = MG / 2   # mortar joint against the cut wall ends and the room stones
    s = box("gap", x0 + m2, y0 + m2, F, x1 - m2, y1 - m2, FLOOR)
    (thresholds if e["type"] in ("door", "entrance_door", "entrance") else gapstones).append(s)
# split stones into slate / beige (worn) by loose part
bpy.ops.object.select_all(action="DESELECT"); floor_stones.select_set(True)
bpy.context.view_layer.objects.active = floor_stones
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.separate(type="LOOSE"); bpy.ops.object.mode_set(mode="OBJECT")
parts = [o for o in bpy.context.selected_objects]
worn = [o for o in parts if rng.random() < 0.13]
slate_st = [o for o in parts if o not in worn]

# ---------------------------------------------------------------- bones (rooms only)
bones = []
if True:   # rooms 2-4 bones, corridors 1
    inner = inset(In, 6)
    xs = [p[0] for p in inner]; ys = [p[1] for p in inner]
    for k in range(rng.randint(2, 4) if L["kind"] == "room" else 1):
        cxb, cyb = rng.uniform(min(xs), max(xs)), rng.uniform(min(ys), max(ys))
        ang = rng.uniform(0, math.pi); ln = rng.uniform(6, 9)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.75, depth=ln, vertices=12, location=(cxb, cyb, FLOOR + 0.75), rotation=(0, math.pi / 2, ang))
        parts_b = [bpy.context.active_object]
        for sgn in (-1, 1):
            ex, ey = cxb + sgn * ln / 2 * math.cos(ang), cyb + sgn * ln / 2 * math.sin(ang)
            for off in (-0.7, 0.7):
                bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=12, ring_count=8,
                    location=(ex - off * math.sin(ang), ey + off * math.cos(ang), FLOOR + 0.9))
                parts_b.append(bpy.context.active_object)
        b = join(parts_b, f"bone{k}")
        bpy.ops.object.select_all(action="DESELECT"); b.select_set(True)
        bpy.context.view_layer.objects.active = b
        r = b.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = 0.2
        bpy.ops.object.modifier_apply(modifier="r")
        boolean(b, zslab("bc", FLOOR, FLOOR + 5), "INTERSECT")   # flat underside on the floor
        bones.append(b)

# ---------------------------------------------------------------- regions
regions = {
    "black": [black],
    "slate": [slate_walls] + slate_st + gapstones,
    "beige": [caps] + worn + thresholds,
    "white": bones,
}
objs = {}
for k, lst in regions.items():
    o = join(lst, k)
    if o is None: continue
    # merge touching islands into one closed mesh (voxel-free union)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=1e-4); bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    objs[k] = o
# bones rest on uneven stones: carve the stones out of them so regions only touch
if "white" in objs:
    for k in ("slate", "beige"):
        if k in objs: boolean(objs["white"], objs[k], "DIFFERENCE", keep=True)
for o in list(coll.objects):
    if o.name not in objs and o.name != "Envelope": bpy.data.objects.remove(o)

# ---------------------------------------------------------------- checks
checks = {"layout": L["id"], "seed": a.seed, "regions": {}, "overlaps_mm3": {}}
vol_sum = 0
for k, o in objs.items():
    v, nm = stats(o); vol_sum += v
    cs2 = [o.matrix_world @ Vector(c) for c in o.bound_box]
    checks["regions"][k] = {"volume_mm3": round(v, 2), "nonmanifold_edges": nm,
                            "z": [round(min(c.z for c in cs2), 3), round(max(c.z for c in cs2), 3)]}
def zintervals(bvh, x, y, z0, z1):
    hits, z = [], z0
    while True:
        loc, nrm, idx, dist = bvh.ray_cast(Vector((x, y, z)), Vector((0, 0, 1)), z1 - z)
        if loc is None: break
        hits.append(loc.z); z = loc.z + 1e-4
    return [(hits[i], hits[i + 1]) for i in range(0, len(hits) - 1, 2)]


def overlap(A, B, step=0.4):
    """Volume inside both A and B, by vertical ray parity on a step-mm grid."""
    ca = [A.matrix_world @ Vector(c) for c in A.bound_box]; cb = [B.matrix_world @ Vector(c) for c in B.bound_box]
    lo = [max(min(c[i] for c in ca), min(c[i] for c in cb)) for i in range(3)]
    hi = [min(max(c[i] for c in ca), max(c[i] for c in cb)) for i in range(3)]
    if any(hi[i] <= lo[i] for i in range(3)): return 0.0
    ta = BVHTree.FromObject(A, bpy.context.evaluated_depsgraph_get())
    tb = BVHTree.FromObject(B, bpy.context.evaluated_depsgraph_get())
    v = 0.0; x = lo[0] + 0.0137
    while x < hi[0]:
        y = lo[1] + 0.0291
        while y < hi[1]:
            ia = zintervals(ta, x, y, lo[2] - 1, hi[2] + 1)
            if ia:
                for b0, b1 in zintervals(tb, x, y, lo[2] - 1, hi[2] + 1):
                    for a0, a1 in ia:
                        o = min(a1, b1) - max(a0, b0)
                        if o > 1e-3: v += o * step * step
            y += step
        x += step
    return v


ks = list(objs)
for i in range(len(ks)):
    for j in range(i + 1, len(ks)):
        checks["overlaps_mm3"][f"{ks[i]}&{ks[j]}"] = round(overlap(objs[ks[i]], objs[ks[j]]), 3)
for k, o in objs.items():   # where are open edges, if any
    bm = bmesh.new(); bm.from_mesh(o.data)
    bad = [tuple(round(c, 2) for c in ((e.verts[0].co + e.verts[1].co) / 2)) for e in bm.edges if not e.is_manifold][:6]
    if bad: checks["regions"][k]["nonmanifold_at"] = bad
    bm.free()
allc = [objs[k].matrix_world @ Vector(c) for k in objs for c in objs[k].bound_box]
checks["bbox"] = [[round(min(c[i] for c in allc) - ox * (i == 0), 3) for i in range(3)],
                  [round(max(c[i] for c in allc) - ox * (i == 0), 3) for i in range(3)]]
checks["clear_corridor_width_mm"] = round(P - 2 * g - 2 * t, 2)
checks["volume_total_mm3"] = round(vol_sum, 1)
json.dump(checks, open(a.out + "_checks.json", "w"), indent=1)
print("CHECKS", json.dumps(checks))

# ---------------------------------------------------------------- export
bpy.data.objects.remove(env)
for o in objs.values():                       # move module to its own origin
    o.location.x -= ox
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.transform_apply(location=True)
bpy.ops.wm.save_as_mainfile(filepath=a.out + ".blend")
for k, o in objs.items():
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
    bpy.ops.wm.stl_export(filepath=f"{a.out}_{k}.stl", export_selected_objects=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.wm.stl_export(filepath=a.out + ".stl", export_selected_objects=True)

# ---------------------------------------------------------------- preview
COL = {"black": (0.05, 0.05, 0.05, 1), "slate": (0.36, 0.40, 0.45, 1), "beige": (0.80, 0.72, 0.58, 1), "white": (0.95, 0.95, 0.93, 1)}
for k, o in objs.items(): o.color = COL[k]
W_mm, H_mm = W * P, Hc * P
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); coll.objects.link(cam)
c = Vector((W_mm / 2, H_mm / 2, F))
span = max(W_mm, H_mm)
cam.location = c + Vector((span * 0.55, -span * 0.95, span * 0.95))
cam.rotation_euler = (cam.location - c).to_track_quat("Z", "Y").to_euler()
cam.data.lens = 40
sc.camera = cam
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "OBJECT"
sc.display.shading.show_cavity = True; sc.display.shading.cavity_type = "BOTH"
sc.display.shading.show_shadows = True
sc.world = bpy.data.worlds.new("w"); sc.world.color = (0.08, 0.09, 0.11)
sc.render.resolution_x, sc.render.resolution_y = 1000, 800
sc.render.filepath = a.out + "_preview.png"
bpy.ops.render.render(write_still=True)
print("DONE", a.out)
