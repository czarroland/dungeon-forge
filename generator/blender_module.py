"""Blender (5.x, background): turn a SolidCraft module envelope into four printable
colour regions in the reference style (irregular stone, chunky chipped caps,
pilasters, gate posts, bevelled and cracked flagstones, bones).

flatpak run org.blender.Blender -b -P $REPO/generator/blender_module.py -- \
    ENVELOPE.stl LAYOUT.json OUT_PREFIX [--seed N]

Regions (closed meshes, touching but not overlapping):
  black  foundation with tray pockets, underside ID engraved
  slate  walls (irregular courses, staggered joints, recessed blocks), pilasters,
         gate posts, flagstones
  beige  capstones (segmented, chipped), pilaster and post caps, worn
         flagstones, door thresholds
  white  bones on the floor (rooms 2-4, corridors 1)
Writes OUT_PREFIX_{black,slate,beige,white}.stl, OUT_PREFIX.stl, .blend,
_preview.png, _top.png and _checks.json. Absolute paths only (flatpak).
"""
import sys, os, json, math, random, argparse
from collections import defaultdict
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser()
ap.add_argument("envelope"); ap.add_argument("layout"); ap.add_argument("out")
ap.add_argument("--seed", type=int, default=None)
a = ap.parse_args(argv)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import geom
from geom import IF, P, g, F, t, FLOOR, TOP, inset, area, clean

CAP = IF["capstone_height_mm"]; MG = IF["mortar_gap_mm"]; GD = IF["masonry_groove_depth_mm"]
COURSES = IF["masonry_course_choices_mm"]; BEV = IF["flagstone_bevel_mm"]
SF = IF.get("stone_field", {}); SF_ON = bool(SF.get("enabled"))
if SF_ON: BEV = 0.0          # stone_field rounds the flagstone edges itself
L = geom.load(a.layout)
seed = a.seed if a.seed is not None else L.get("style_seed", sum(ord(c) for c in L["id"]))
rng = random.Random(seed)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"; sc.unit_settings.scale_length = 0.001
coll = sc.collection


# ------------------------------------------------------------------ mesh helpers
def mesh_obj(name, verts, faces):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update()   # correct normals before ear-clipping
    ng = [f for f in bm.faces if len(f.verts) > 4]        # concave caps: ear-clip them ourselves
    if ng: bmesh.ops.triangulate(bm, faces=ng, quad_method="BEAUTY", ngon_method="EAR_CLIP")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return o


def prism(name, poly, z0, z1):
    n = len(poly)
    v = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
    f = [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    return mesh_obj(name, v, f)


def box(name, x0, y0, z0, x1, y1, z1):
    return prism(name, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)


def frustum(name, x0, y0, x1, y1, z0, z1, b):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0 + b, y0 + b, z1), (x1 - b, y0 + b, z1), (x1 - b, y1 - b, z1), (x0 + b, y1 - b, z1)]
    f = [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    return mesh_obj(name, v, f)


def obox(name, c, u, hl, hw, z0, z1):
    """Box centred at 2D c, half-length hl along unit u, half-width hw across."""
    n = (-u[1], u[0])
    pts = [(c[0] + sx * hl * u[0] + sy * hw * n[0], c[1] + sx * hl * u[1] + sy * hw * n[1])
           for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return prism(name, pts, z0, z1)


def chip(name, c3, u, s):
    """Cube of side s rotated 45 deg about edge direction u, centred on c3 (notches an edge)."""
    U = Vector((u[0], u[1], 0)).normalized(); N = Vector((-U.y, U.x, 0)); Z = Vector((0, 0, 1))
    A = (N + Z).normalized() * s / 2; B = (Z - N).normalized() * s / 2; Cc = U * s * 0.8
    v = [tuple(Vector(c3) + sx * Cc + sy * A + sz * B) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    f = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    return mesh_obj(name, v, f)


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


def zslab(name, z0, z1, pad=60):
    return box(name, bx0 - pad, by0 - pad, z0, bx1 + pad, by1 + pad, z1)


def dbg(tag, o):
    if os.environ.get("DF_DEBUG"):
        try: fc = floor_clear(o)
        except NameError: fc = "?"
        print("DBG", tag, stats(o), "floor_clear", fc)


def stats(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    v = bm.calc_volume(signed=True); nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free(); return v, nm


def point_in(polys, x, y):
    inside = False
    for poly in polys:
        n = len(poly)
        for i in range(n):
            (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                inside = not inside
    return inside


def rdp(pts, eps):
    """Ramer-Douglas-Peucker on a closed loop (keeps shape within eps mm)."""
    def _r(seq):
        if len(seq) < 3: return seq
        (x1, y1), (x2, y2) = seq[0], seq[-1]; L_ = math.hypot(x2 - x1, y2 - y1) or 1e-9
        dmax, idx = 0, 0
        for i in range(1, len(seq) - 1):
            d = abs((x2 - x1) * (y1 - seq[i][1]) - (x1 - seq[i][0]) * (y2 - y1)) / L_
            if d > dmax: dmax, idx = d, i
        return _r(seq[:idx + 1])[:-1] + _r(seq[idx:]) if dmax > eps else [seq[0], seq[-1]]
    if len(pts) < 5: return pts
    k = max(range(len(pts)), key=lambda i: math.dist(pts[0], pts[i]))
    a_, b_ = _r(pts[:k + 1]), _r(pts[k:] + [pts[0]])
    return clean(a_[:-1] + b_[:-1])


def slice_loops(obj, z):
    """Closed 2D loops where plane z cuts the mesh, oriented with material on the left."""
    bm = bmesh.new(); bm.from_mesh(obj.data)
    res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1))
    adj = defaultdict(list)
    for e in res["geom_cut"]:
        if isinstance(e, bmesh.types.BMEdge):
            p, q = e.verts; adj[p].append(q); adj[q].append(p)
    loops, seen = [], set()
    for v0 in list(adj):
        if v0 in seen: continue
        loop, prev, cur = [v0], None, v0; seen.add(v0)
        while True:
            nxt = [w for w in adj[cur] if w is not prev and (w is v0 or w not in seen)]
            if not nxt: break
            w = nxt[0]
            if w is v0: break
            loop.append(w); seen.add(w); prev, cur = cur, w
        pts = rdp(clean([(p.co.x, p.co.y) for p in loop]), 0.05)
        if len(pts) >= 3: loops.append(pts)
    bm.free()
    out = []
    for lp in loops:   # material on the left
        for i in range(len(lp)):
            (x1, y1), (x2, y2) = lp[i], lp[(i + 1) % len(lp)]
            Ln = math.hypot(x2 - x1, y2 - y1)
            if Ln > 0.5: break
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2; nx, ny = -(y2 - y1) / Ln, (x2 - x1) / Ln
        out.append(lp if point_in(loops, mx + nx * 0.05, my + ny * 0.05) else lp[::-1])
    return out


def ring(poly, d, z0, z1):
    """Band between a loop and its inset into the material."""
    inn, out = inset(poly, d), inset(poly, -0.3)   # start 0.3 mm out in the air: no slivers on curves
    big, small = (out, inn) if abs(area(out)) > abs(area(inn)) else (inn, out)
    return boolean(prism("rb", big, z0, z1), prism("rs", small, z0 - 1, z1 + 1), "DIFFERENCE")


def walk(loop, spacing_fn, start):
    """Yield (point, unit dir, segment index, s along loop) every spacing_fn() along the loop."""
    n = len(loop); s_next = start; acc = 0.0
    for i in range(n):
        p0, p1 = Vector(loop[i]), Vector(loop[(i + 1) % n]); d = p1 - p0; Ln = d.length
        if Ln < 1e-6: continue
        u = d / Ln
        while s_next < acc + Ln:
            if min(s_next - acc, acc + Ln - s_next) >= 0.9:   # keep joints off bends
                yield p0 + u * (s_next - acc), u, i, s_next
            s_next += spacing_fn()
        acc += Ln


def repair(o):
    """Close tiny defects left by booleans: merge, dissolve degenerate, fill small holes."""
    if stats(o)[1] == 0: return 0
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=12)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return stats(o)[1]


def safe_cut(target, groups, tag):
    """Apply cutter groups one by one; undo any group that leaves open edges or junk over the floor."""
    skipped = 0
    base_nm = stats(target)[1]; clear0 = floor_clear(target)
    for grp in groups:
        if not grp: continue
        keep = target.data.copy()
        boolean(target, join(grp, tag), "DIFFERENCE", self_=True)
        if stats(target)[1] > base_nm or (clear0 and not floor_clear(target)):
            old = target.data; target.data = keep; bpy.data.meshes.remove(old); skipped += 1
        else:
            bpy.data.meshes.remove(keep)
    return skipped


# ------------------------------------------------------------------ envelope + layout
bpy.ops.wm.stl_import(filepath=a.envelope)
env = bpy.context.selected_objects[0]; env.name = "Envelope"
cs = [env.matrix_world @ Vector(c) for c in env.bound_box]
bx0, by0 = min(c.x for c in cs), min(c.y for c in cs)
bx1, by1 = max(c.x for c in cs), max(c.y for c in cs)
ox = bx0 - g
shapes, Hc, Wc = geom.shapes(L, ox)
Fg = [inset(s, g) for s in shapes]
In = [inset(s, g + t) for s in shapes]
gaps = geom.gaps(L, ox)

CELL_CENTRES = [(ox + (i + 0.5) * P, (Hc - j - 0.5) * P) for i, j in geom.walkable_cells(L)]


def floor_clear(o, zmax=FLOOR + 1.0):
    """Nothing of o hangs over the middle of any walkable cell (catches junk sheets from booleans)."""
    tree = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
    for x, y in CELL_CENTRES:
        loc, _, _, _ = tree.ray_cast(Vector((x, y, TOP + 20)), Vector((0, 0, -1)))
        if loc is not None and loc.z > zmax: return False
    return True


# ------------------------------------------------------------------ black: foundation + ID
black = boolean(copy(env, "black"), zslab("cutF", -1, F), "INTERSECT")
idcell = None
ID_BIG, ID_SMALL = geom.underside_id(L)
uid = IF["underside_id"]
for j in range(Hc):
    for i in range(Wc):
        cx, cy = ox + (i + 0.5) * P, (j + 0.5) * P
        if all(point_in(Fg, cx + dx, cy + dy) for dx in (-15, 0, 15) for dy in (-10, 0, 10)):
            idcell = (cx, cy); break
    if idcell: break


def engraving(body, size, cx, cy):
    bpy.ops.object.text_add(location=(0, 0, 0))
    tx = bpy.context.active_object; tx.data.body = body
    tx.data.size = size; tx.data.align_x = "CENTER"; tx.data.align_y = "CENTER"
    bpy.ops.object.convert(target="MESH")
    k = min(1.0, (P - 16) / max(tx.dimensions.x, 1e-6))
    tx.scale = (-k, k, 1); bpy.ops.object.transform_apply(scale=True)    # mirrored: reads from below
    bm = bmesh.new(); bm.from_mesh(tx.data)
    ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    for v in [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]: v.co.z = uid["depth_mm"] + 0.2
    for v in bm.verts:
        if v.co.z < 0.1: v.co.z = -0.2
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(tx.data); bm.free()
    tx.location = (cx, cy, 0); bpy.ops.object.transform_apply(location=True)
    return tx


if idcell:
    big = engraving(ID_BIG, uid["big_mm"], idcell[0], idcell[1] - 2.0)
    small = engraving(ID_SMALL, uid["small_mm"], idcell[0], idcell[1] + uid["big_mm"] / 2 + 2.6)
    boolean(black, join([big, small], "id_text"), "DIFFERENCE")

# ------------------------------------------------------------------ walls, split slate / caps
walls = boolean(copy(env, "walls"), zslab("cutW", F, TOP + 1), "INTERSECT")
ZS = TOP - CAP + 0.0137   # split slightly off the round value: never through mesh vertices
slate = boolean(copy(walls, "slate_walls"), zslab("cutS", F - 1, ZS), "INTERSECT")
caps = boolean(walls, zslab("cutC", ZS, TOP + 1), "INTERSECT"); caps.name = "caps"
repair(slate); repair(caps)
wall_loops = slice_loops(slate, (F + TOP - CAP) / 2)

dbg("slate_after_split", slate)
# ------------------------------------------------------------------ gate posts and pilasters
rect_poly = lambda r: [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]
features = [(rect_poly(r), IF["door_post_mm"]["above_wall"]) for r in geom.door_posts(L, ox)] + \
           [(q, IF["pilaster_mm"]["cap_above_wall"]) for q in geom.pilasters(L, ox)]
kept = []
for p_, h_ in features:              # add posts/pilasters one at a time; drop any that opens the mesh
    ks, kc = slate.data.copy(), caps.data.copy()
    nm0 = stats(slate)[1] + stats(caps)[1]
    boolean(slate, prism("fs", p_, F, TOP - CAP), "UNION")
    boolean(caps, prism("fc", p_, TOP - CAP, TOP + h_), "UNION")
    if stats(slate)[1] + stats(caps)[1] > nm0:
        o1, o2 = slate.data, caps.data; slate.data, caps.data = ks, kc
        bpy.data.meshes.remove(o1); bpy.data.meshes.remove(o2)
    else:
        bpy.data.meshes.remove(ks); bpy.data.meshes.remove(kc); kept.append((p_, h_))
skipped_features = len(features) - len(kept)
repair(slate); repair(caps)
features = kept
dbg("slate_after_posts", slate)
# door slots (#4): vertical slots in both wall ends of every door gap, open at the top
slot_groups = [[box("ds", r[0], r[1], FLOOR, r[2], r[3], TOP + IF["door_post_mm"]["above_wall"] + 1)] for r in geom.door_slots(L, ox)]
skipped_slots = safe_cut(slate, [[copy(o, "dss") for o in g_] for g_ in slot_groups], "slot_s")
skipped_slots += safe_cut(caps, slot_groups, "slot_c")

dbg("slate_after_slots", slate)
# ------------------------------------------------------------------ irregular masonry on the slate walls
zb, z = [], FLOOR
while True:
    h = rng.choice(COURSES)
    if z + h > TOP - CAP - 1.2: break
    z += h; zb.append(z)
groups = []
for loop in ([] if SF_ON else wall_loops):
    for z0 in zb:                           # bed joints, one group each
        groups.append([ring(loop, GD, z0, z0 + 0.7)])
    edges = [FLOOR] + zb + [TOP - CAP - 0.4]
    for k_ in range(len(edges) - 1):        # head joints and recessed blocks, one group per course
        lo_ = edges[k_] + (0.6 if k_ else 0.0)                     # overlap the bed joint by 0.1:
        hi_ = edges[k_ + 1] + (0.1 if k_ + 1 < len(edges) - 1 else 0.0)  # never coplanar with it
        if hi_ - lo_ < 1.0: continue
        prev, grp = None, []
        for p, u, seg_i, s in walk(loop, lambda: rng.uniform(5.5, 12.0), rng.uniform(1.5, 7.0)):
            nrm = Vector((-u.y, u.x))
            c = p + nrm * (GD / 2 - 0.1)
            grp.append(obox("hj", (c.x, c.y), (u.x, u.y), 0.4, GD / 2 + 0.1, lo_, hi_))
            if prev and prev[2] == seg_i and rng.random() < 0.28 and s - prev[3] > 4.0:
                mid = (prev[0] + p) / 2 + nrm * 0.15
                grp.append(obox("rc", (mid.x, mid.y), (u.x, u.y), (s - prev[3]) / 2 - 0.8, 0.25, lo_ + 0.4, hi_ - 0.4))
            prev = (p, u, seg_i, s)
        groups.append(grp)
skipped_masonry = safe_cut(slate, groups, "masonry_cutter")

dbg("slate_after_masonry", slate)
# ------------------------------------------------------------------ capstones: block joints and chips
cap_loops = slice_loops(caps, TOP - CAP / 2)
ccut = []
for loop in cap_loops:
    for p, u, _, _ in walk(loop, lambda: rng.uniform(9.0, 15.0), rng.uniform(2.0, 8.0)):
        nrm = Vector((-u.y, u.x)); c = p + nrm * (t / 2)
        ccut.append(obox("cj", (c.x, c.y), (u.x, u.y), 0.35, t / 2 + 0.2, TOP - 0.8, TOP + 1))
    for p, u, _, _ in walk(loop, lambda: rng.uniform(14.0, 30.0), rng.uniform(4.0, 12.0)):
        ccut.append(chip("ch", (p.x, p.y, TOP), (u.x, u.y), rng.uniform(1.0, 1.6)))
skipped_caps = safe_cut(caps, [ccut[i:i + 40] for i in range(0, len(ccut), 40)], "cap_cutter")

dbg("slate_after_caps", slate)
# ------------------------------------------------------------------ wall details: sconces, skull niches, rings
# Interior wall faces only. Anything that projects from a wall starts at least
# min_height_above_floor above the floor, so it never touches a base; skulls sit
# in niches flush with the face. Colours stay inside existing bands: the sconce
# bracket is slate, its flame beige at capstone height, skulls white at bone height.
WD = IF["wall_details"]
flames, skulls = [], []
detail_count = {"sconce": 0, "skull": 0, "ring": 0}
slot_boxes = geom.door_slots(L, ox)
avoid = [(r[0] - 6, r[1] - 6, r[2] + 6, r[3] + 6) for r in slot_boxes] + \
        [(min(q[0] for q in p) - 4, min(q[1] for q in p) - 4, max(q[0] for q in p) + 4, max(q[1] for q in p) + 4) for p, _ in features]
near = lambda x, y: any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in avoid)


def wedge_bracket(c, u, n, w, pr, z0, z1):
    """Slate bracket on the wall: 45 deg underside from z0, full protrusion pr up to z1 (fallback only)."""
    v = []
    for sx in (-1, 1):
        base = c + u * (sx * w / 2)
        v += [tuple(base.to_3d() + Vector((0, 0, z0))), tuple((base - n * 0.3).to_3d() + Vector((0, 0, z0))),
              tuple((base + n * pr).to_3d() + Vector((0, 0, z0 + pr))), tuple((base + n * pr).to_3d() + Vector((0, 0, z1))),
              tuple((base - n * 0.3).to_3d() + Vector((0, 0, z1)))]
    f = [[0, 1, 4, 3, 2][::-1], [5, 6, 9, 8, 7], [0, 5, 6, 1], [1, 6, 9, 4], [4, 9, 8, 3], [3, 8, 7, 2], [2, 7, 5, 0]]
    return mesh_obj("bracket", v, f)


def _w(c, u, n, a, b, z):
    """Wall-local (a along the wall, b out into the room, z up) to world."""
    p = c + u * a + n * b
    return (p.x, p.y, z)


def lathe(name, c, u, n, b0, prof, segs=24):
    """Surface of revolution around the vertical axis at (a=0, b=b0); prof = [(r, z)] bottom to top, capped."""
    v, f = [], []
    for r, z in prof:
        for k in range(segs):
            th = 2 * math.pi * k / segs
            v.append(_w(c, u, n, r * math.cos(th), b0 + r * math.sin(th), z))
    for i in range(len(prof) - 1):
        for k in range(segs):
            a0, a1 = i * segs + k, i * segs + (k + 1) % segs
            f.append([a0, a1, a1 + segs, a0 + segs])
    v.append(_w(c, u, n, 0, b0, prof[0][1])); v.append(_w(c, u, n, 0, b0, prof[-1][1]))
    bot, top = len(v) - 2, len(v) - 1; last = (len(prof) - 1) * segs
    for k in range(segs):
        f.append([bot, (k + 1) % segs, k]); f.append([top, last + k, last + (k + 1) % segs])
    return mesh_obj(name, v, f)


def tube(name, pts, r, segs=12):
    """Round tube along a 3D polyline (world coordinates), capped."""
    pts = [Vector(p) for p in pts]; v, f = [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized(); b = d.cross(a)
        for k in range(segs):
            th = 2 * math.pi * k / segs
            v.append(tuple(p + a * (r * math.cos(th)) + b * (r * math.sin(th))))
    for i in range(len(pts) - 1):
        for k in range(segs):
            a0, a1 = i * segs + k, i * segs + (k + 1) % segs
            f.append([a0, a1, a1 + segs, a0 + segs])
    v.append(tuple(pts[0])); v.append(tuple(pts[-1])); s0, s1 = len(v) - 2, len(v) - 1; last = (len(pts) - 1) * segs
    for k in range(segs):
        f.append([s0, (k + 1) % segs, k]); f.append([s1, last + k, last + (k + 1) % segs])
    return mesh_obj(name, v, f)


def organic(o, voxel=0.1, smooth=4):
    """Fuse overlapping pieces into one closed skin and soften it (forged / sculpted look)."""
    r_ = o.modifiers.new("r", "REMESH"); r_.mode = "VOXEL"; r_.voxel_size = voxel
    s_ = o.modifiers.new("s", "CORRECTIVE_SMOOTH"); s_.iterations = smooth; s_.smooth_type = "LENGTH_WEIGHTED"
    s_.use_only_smooth = True
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier="r"); bpy.ops.object.modifier_apply(modifier="s")
    return o


def sculpted_sconce(c, u, n, z0, z1, seed_):
    """Forged-iron torch sconce (slate) with a twisting flame (beige).
    Backplate shield, an arm rising at 45 deg, a flared cup with a rolled rim whose flat top is z1
    (the slate/beige split), and a flame of three twisting licks sitting on that top.
    Every downward-facing surface is 45 deg or steeper: prints without supports."""
    sc_ = WD["sconce"]; bc = sc_["cup_offset"]; rc = sc_["cup_radius"]; fh = sc_["flame_height"]
    # backplate: pointed shield, 0.7 proud of the wall face, 0.4 into the wall
    hw = sc_["width"] / 2; zt = z1 - 1.0
    outline = [(-hw, zt), (hw, zt), (hw, z0 + 2.2), (0, z0), (-hw, z0 + 2.2)]
    v = [_w(c, u, n, a, b, z) for b in (-0.4, 0.7) for a, z in outline]; m = len(outline)
    f = [list(range(m))[::-1], list(range(m, 2 * m))] + [[i, (i + 1) % m, (i + 1) % m + m, i + m] for i in range(m)]
    plate = mesh_obj("plate", v, f)
    rivets = []
    for a, z in ((0, zt - 0.8), (-hw + 0.8, z0 + 2.6), (hw - 0.8, z0 + 2.6)):
        ctr = Vector(_w(c, u, n, a, 0.7, z))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.45, segments=10, ring_count=6, location=tuple(ctr))
        rivets.append(bpy.context.active_object)
    # arm: from the low point of the plate up and out at 45 deg into the cup's underside
    za = z0 + 1.2; zb = z1 - 2.0
    arm = tube("arm", [_w(c, u, n, 0, 0.3 + t_ * (bc - 0.3), za + t_ * (zb - za) + 0.35 * math.sin(math.pi * t_)) for t_ in
                       [i / 8 for i in range(9)]], 0.55)
    # cup: flared bowl, rolled rim, flat top at z1
    cup = lathe("cup", c, u, n, bc, [(0.45, z1 - 2.6), (0.75, z1 - 2.0), (1.15, z1 - 1.2), (rc - 0.15, z1 - 0.45), (rc, z1 + 0.3)])
    rim = tube("rim", [_w(c, u, n, (rc - 0.1) * math.cos(2 * math.pi * k / 24), bc + (rc - 0.1) * math.sin(2 * math.pi * k / 24),
                          z1 - 0.35) for k in range(25)], 0.32, 8)
    iron = organic(join([plate, arm, cup, rim] + rivets, "sconce_iron"), 0.09, 3)
    boolean(iron, box("cap", -1e4, -1e4, z0 - 0.5, 1e4, 1e4, z1), "INTERSECT")      # flat top for the flame
    # flame: radius tapers to a point, three licks twisting upward, slight lean away from the wall
    rr = random.Random(seed_); twist = rr.uniform(2.5, 4.0) * rr.choice((-1, 1)); ph = rr.uniform(0, 2 * math.pi)
    segs, rings = 24, 18; v, f = [], []
    for i in range(rings):
        t_ = i / (rings - 1) * 0.96
        base = (rc - 0.35) * (1 - t_ ** 1.5) ** 0.85 * (1 + 0.18 * math.sin(math.pi * t_))
        for k in range(segs):
            th = 2 * math.pi * k / segs
            r = base * (1 + 0.38 * t_ * math.sin(3 * th + twist * t_ + ph))
            v.append(_w(c, u, n, r * math.cos(th), bc + 0.25 * t_ * t_ + r * math.sin(th), z1 + t_ * fh))
    for i in range(rings - 1):
        for k in range(segs):
            a0, a1 = i * segs + k, i * segs + (k + 1) % segs
            f.append([a0, a1, a1 + segs, a0 + segs])
    v.append(_w(c, u, n, 0, bc, z1)); v.append(_w(c, u, n, 0, bc + 0.3, z1 + fh)); s0, s1 = len(v) - 2, len(v) - 1
    last = (rings - 1) * segs
    for k in range(segs):
        f.append([s0, (k + 1) % segs, k]); f.append([s1, last + k, last + (k + 1) % segs])
    flame = organic(mesh_obj("flame", v, f), 0.08, 2)
    boolean(flame, box("fc", -1e4, -1e4, z1, 1e4, 1e4, z1 + fh + 2), "INTERSECT")   # sits exactly on the cup top
    return iron, flame


inner_segs = []
for loop in wall_loops:
    n_ = len(loop)
    for i in range(n_):
        a_, b_ = Vector(loop[i]), Vector(loop[(i + 1) % n_]); d_ = b_ - a_; Ln = d_.length
        if Ln < 24: continue
        u = d_ / Ln; n = Vector((u.y, -u.x))           # material on the left: room is on the right
        m = (a_ + b_) / 2 + n * 1.0
        if any(point_in([q], m.x, m.y) for q in In): inner_segs.append((a_, u, n, Ln))
kinds = list(WD["weights"]); wts = list(WD["weights"].values())
adds, niches = [], []          # (kind, boolean tool, partner object)
used_spots = []                # never two details within 8 mm (segments can meet at a point)
for a_, u, n, Ln in inner_segs:
    s_ = rng.uniform(10, 30)
    while s_ < Ln - 10:
        c = a_ + u * s_
        if not near(c.x, c.y) and all((c - q).length > 8.0 for q in used_spots):
            used_spots.append(c.copy())
            kind = rng.choices(kinds, weights=wts)[0]
            if kind == "sconce":
                sc_ = WD["sconce"]; z1 = ZS; z0 = max(FLOOR + WD["min_height_above_floor_mm"], z1 - 6.8)
                br, fl = sculpted_sconce(c, u, n, z0, z1, rng.randrange(1 << 30))
                if stats(br)[1] or stats(fl)[1]:              # never ship an open sculpt: fall back to the plain bracket
                    bpy.data.objects.remove(br); bpy.data.objects.remove(fl)
                    br = wedge_bracket(c, u, n, sc_["width"], sc_["protrusion"], z0, z1); fc = c + n * (sc_["protrusion"] / 2 + 0.1)
                    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=1.35, radius2=0.15, depth=sc_["flame_height"],
                                                    location=(fc.x, fc.y, z1 + sc_["flame_height"] / 2))
                    fl = bpy.context.active_object; detail_count["sconce_fallback"] = detail_count.get("sconce_fallback", 0) + 1
                adds.append(("sconce", br, fl))
            elif kind == "skull":
                sk = WD["skull_niche"]
                niche = obox("niche", tuple(c - n * (sk["depth"] / 2 - 0.2)), tuple(u), sk["width"] / 2, sk["depth"] / 2 + 0.2,
                             FLOOR + 0.05, FLOOR + sk["height"])   # off the masonry's FLOOR plane
                sc3 = c - n * (sk["depth"] - 2.05)         # skull stays behind the wall face
                bpy.ops.mesh.primitive_uv_sphere_add(radius=2.0, segments=16, ring_count=12, location=(sc3.x, sc3.y, FLOOR + 2.6))
                head = bpy.context.active_object
                jaw = obox("jaw", tuple(sc3 + n * 0.2), tuple(u), 1.3, 1.2, FLOOR, FLOOR + 1.4)
                sk_o = join([head, jaw], "skull")
                r_ = sk_o.modifiers.new("r", "REMESH"); r_.mode = "VOXEL"; r_.voxel_size = 0.15
                bpy.context.view_layer.objects.active = sk_o; bpy.ops.object.modifier_apply(modifier="r")
                boolean(sk_o, prism("wf", [tuple(c + u * -4 - n * 6), tuple(c + u * 4 - n * 6), tuple(c + u * 4), tuple(c + u * -4)],
                                    FLOOR + 0.05, FLOOR + 6), "INTERSECT")        # nothing in front of the face, nothing below the floor
                eyes = [obox("eye", tuple(sc3 + u * sx * 0.75 + n * 1.7), tuple(u), 0.42, 0.8, FLOOR + 2.7, FLOOR + 3.5) for sx in (-1, 1)]
                boolean(sk_o, join(eyes, "eyes"), "DIFFERENCE")
                if stats(sk_o)[1]: repair(sk_o)
                if stats(sk_o)[1]:                      # still open: drop this skull and its niche
                    bpy.data.objects.remove(sk_o); bpy.data.objects.remove(niche)
                else:
                    niches.append(("skull", niche, sk_o))
            else:
                rg = WD["ring"]; zc = max(FLOOR + WD["min_height_above_floor_mm"] + rg["radius"] + 1, ZS - 5)
                bpy.ops.mesh.primitive_torus_add(major_radius=rg["radius"], minor_radius=rg["wire"], major_segments=16, minor_segments=6,
                                                 location=tuple((c + n * (rg["protrusion"] - rg["wire"])).to_3d() + Vector((0, 0, zc))),
                                                 rotation=(math.pi / 2, 0, math.atan2(u.y, u.x)))
                ring_o = bpy.context.active_object
                peg = obox("peg", tuple(c + n * 0.2), tuple(u), 0.5, 0.7, zc + rg["radius"] - 0.6, zc + rg["radius"] + 0.6)
                ro = join([ring_o, peg], "ring")
                r_ = ro.modifiers.new("r", "REMESH"); r_.mode = "VOXEL"; r_.voxel_size = 0.12
                bpy.context.view_layer.objects.active = ro; bpy.ops.object.modifier_apply(modifier="r")
                adds.append(("ring", ro, None))
        s_ += rng.uniform(*WD["spacing_mm"])


def apply_batch(items, op, target):
    """Apply all tools in one boolean; if that opens the mesh or leaves anything over the floor,
    fall back to one at a time. Returns kept items."""
    if not items: return []
    keep = target.data.copy(); nm0 = stats(target)[1]
    boolean(target, join([copy(it[1], "bt") for it in items], "batch_tool"), op, self_=True)
    if stats(target)[1] <= nm0 and floor_clear(target):
        bpy.data.meshes.remove(keep); return items
    old = target.data; target.data = keep; bpy.data.meshes.remove(old)
    kept = []
    for it in items:
        k2 = target.data.copy()
        boolean(target, copy(it[1], "bt1"), op)
        if stats(target)[1] > nm0 or not floor_clear(target):
            dbg("drop_" + it[0], target)
            if os.environ.get("DF_DEBUG"):
                bm_ = bmesh.new(); bm_.from_mesh(target.data)
                print("   at", [tuple(round(c, 2) for c in (e.verts[0].co + e.verts[1].co) / 2) for e in bm_.edges if not e.is_manifold][:4],
                      "tool bbox", [tuple(round(x, 1) for x in it[1].bound_box[0]), tuple(round(x, 1) for x in it[1].bound_box[6])]); bm_.free()
            o2 = target.data; target.data = k2; bpy.data.meshes.remove(o2)
        else:
            bpy.data.meshes.remove(k2); kept.append(it)
    return kept


dbg("slate_before_details", slate)
kept_niches = apply_batch(niches, "DIFFERENCE", slate)     # cuts first: a later exact boolean can open
dbg("slate_after_niches", slate)                             # the fine seams of the sculpted sconces
kept_adds = apply_batch(adds, "UNION", slate)
dbg("slate_after_adds", slate)

def wbox(o, pad):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return tuple(min(c[i] for c in cs) - pad for i in range(3)) + tuple(max(c[i] for c in cs) + pad for i in range(3))
KO_BOXES = [wbox(it[1], 0.6) for it in kept_adds + kept_niches] + [wbox(it[2], 0.6) for it in kept_adds if it[2] is not None]
for it in adds:
    bpy.data.objects.remove(it[1])
    if it not in kept_adds and it[2] is not None: bpy.data.objects.remove(it[2])
for it in niches:
    bpy.data.objects.remove(it[1])
    if it not in kept_niches: bpy.data.objects.remove(it[2])
flames = [it[2] for it in kept_adds if it[2] is not None]
skulls = [it[2] for it in kept_niches]
detail_count = {"sconce": sum(1 for it in kept_adds if it[0] == "sconce"), "ring": sum(1 for it in kept_adds if it[0] == "ring"),
                "skull": len(kept_niches), "dropped": len(adds) + len(niches) - len(kept_adds) - len(kept_niches)}

# ------------------------------------------------------------------ floor: one flagstone per grid cell (#3)
# Each logical cell is one slab framed by a wide black line (the movement grid);
# decorative seams inside a cell are shallow grey grooves that never reach the black.
PATS = {"2h": [(0, .5, 1, .5)], "2v": [(.5, 0, .5, 1)], "3a": [(.5, 0, .5, 1), (.5, .5, 1, .5)],
        "3b": [(0, .4, 1, .4), (.6, .4, .6, 1)], "4": [(.5, 0, .5, 1), (0, .5, 1, .5)],
        "5": [(.35, 0, .35, .6), (0, .6, 1, .6), (.65, .6, .65, 1)], "1": []}
PAT_WEIGHTS = {"1": 3, "2h": 2, "2v": 2, "3a": 2, "3b": 2, "4": 2, "5": 2}
CL = IF["floor_cell_line_mm"]; DS = IF["floor_deco_seam_mm"]
slabs = {"slate": [], "beige": []}; seams = []
for i in range(Wc):
    for j in range(Hc):
        x0, y0 = ox + i * P, j * P
        h = IF["flagstone_height_mm"] + rng.uniform(-0.08, 0.06)
        slabs["beige" if rng.random() < 0.12 else "slate"].append(
            frustum("st", x0 + CL / 2, y0 + CL / 2, x0 + P - CL / 2, y0 + P - CL / 2, F, F + h, BEV))
        for (u0, v0, u1, v1) in [] if SF_ON else PATS[rng.choices(list(PAT_WEIGHTS), weights=list(PAT_WEIGHTS.values()))[0]]:
            a_ = Vector((x0 + u0 * P, y0 + v0 * P)); b_ = Vector((x0 + u1 * P, y0 + v1 * P)); d_ = b_ - a_
            c_ = (a_ + b_) / 2
            seams.append(obox("sm", (c_.x, c_.y), tuple(d_.normalized()), d_.length / 2 - CL, DS["width"] / 2,
                              FLOOR - DS["depth"], FLOOR + 1))
xs_all = [p[0] for s in In for p in s]; ys_all = [p[1] for s in In for p in s]
for k_ in range(0 if SF_ON else int(Wc * Hc * 0.6)):          # a few jagged cracks
    cx, cy = rng.uniform(min(xs_all), max(xs_all)), rng.uniform(min(ys_all), max(ys_all))
    if not point_in(In, cx, cy): continue
    ang = rng.uniform(0, math.pi); p_ = Vector((cx, cy))
    for seg_ in range(rng.randint(2, 3)):
        ln = rng.uniform(3, 6); u_ = Vector((math.cos(ang), math.sin(ang))); c_ = p_ + u_ * ln / 2
        seams.append(obox("ck", (c_.x, c_.y), (u_.x, u_.y), ln / 2 + 0.25, 0.22, FLOOR - DS["depth"], FLOOR + 1))
        p_ = p_ + u_ * ln; ang += rng.uniform(-0.9, 0.9)
parts = {}
for k_, lst in slabs.items():
    if not lst: continue
    o = join(lst, f"slabs_{k_}")
    boolean(o, join([prism("fm", inset(s, g + t + MG / 2), F - 1, FLOOR + 2) for s in shapes], "floor_mask"), "INTERSECT", self_=True)
    if features:
        grown = []
        for p, _ in features:
            xs = [q[0] for q in p]; ys = [q[1] for q in p]
            grown.append(box("fg", min(xs) - MG / 2, min(ys) - MG / 2, F - 1, max(xs) + MG / 2, max(ys) + MG / 2, FLOOR + 2))
        boolean(o, join(grown, "feat_gap"), "DIFFERENCE", self_=True)
    if seams:
        boolean(o, join([copy(c_, "sc") for c_ in seams], "seam_cutter"), "DIFFERENCE", self_=True)
    parts[k_] = o
for c_ in seams: bpy.data.objects.remove(c_)
worn = [parts["beige"]] if "beige" in parts else []
slate_st = [parts["slate"]] if "slate" in parts else []
thresholds, gapstones = [], []
for typ, side, (x0, y0, x1, y1) in gaps:
    s_ = frustum("gap", x0 + MG / 2, y0 + MG / 2, x1 - MG / 2, y1 - MG / 2, F, FLOOR, 0.0 if SF_ON else 0.25)
    (thresholds if typ in ("door", "entrance_door", "entrance") else gapstones).append(s_)

# ------------------------------------------------------------------ bones
bones = []
inner = [inset(s, 7) for s in In]
xs_i = [p[0] for s in inner for p in s]; ys_i = [p[1] for s in inner for p in s]
want = rng.randint(2, 4) if L["kind"] == "room" else 1
tries = 0
while len(bones) < want and tries < 300:
    tries += 1
    cxb, cyb = rng.uniform(min(xs_i), max(xs_i)), rng.uniform(min(ys_i), max(ys_i))
    ang = rng.uniform(0, math.pi); ln = rng.uniform(6, 9)
    ends = [(cxb + sg * ln / 2 * math.cos(ang), cyb + sg * ln / 2 * math.sin(ang)) for sg in (-1, 1)]
    if not all(point_in(inner, *e) for e in ends + [(cxb, cyb)]): continue
    if any(f_ and point_in([f_], cxb, cyb) for f_, _ in features): continue
    (ax_, ay_), (bx_, by_) = ends                    # never across a cell centre: a base would rock on it
    def _segd(px, py):
        dx, dy = bx_ - ax_, by_ - ay_; tt = max(0.0, min(1.0, ((px - ax_) * dx + (py - ay_) * dy) / (dx * dx + dy * dy)))
        return math.hypot(px - ax_ - tt * dx, py - ay_ - tt * dy)
    if any(_segd(x_, y_) < 3.0 for x_, y_ in CELL_CENTRES): continue
    bpy.ops.mesh.primitive_cylinder_add(radius=0.75, depth=ln, vertices=12, location=(cxb, cyb, FLOOR + 0.75), rotation=(0, math.pi / 2, ang))
    pb = [bpy.context.active_object]
    for ex, ey in ends:
        for off in (-0.7, 0.7):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=12, ring_count=8,
                location=(ex - off * math.sin(ang), ey + off * math.cos(ang), FLOOR + 0.9))
            pb.append(bpy.context.active_object)
    b = join(pb, f"bone{len(bones)}")
    bpy.ops.object.select_all(action="DESELECT"); b.select_set(True); bpy.context.view_layer.objects.active = b
    r = b.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = 0.2
    bpy.ops.object.modifier_apply(modifier="r")
    boolean(b, zslab("bc", FLOOR, FLOOR + 5), "INTERSECT")
    bones.append(b)

# ------------------------------------------------------------------ regions
KO_SHAPES = [(wbox(b_, 0.0), BVHTree.FromObject(b_, bpy.context.evaluated_depsgraph_get())) for b_ in bones]
regions = {"black": [black], "slate": [slate] + slate_st + gapstones, "beige": [caps] + worn + thresholds + flames, "white": bones + skulls}
objs = {}
for k, lst in regions.items():
    o = join(lst, k)
    if o is None: continue
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)   # no vertex merge: regions have no touching pieces
    bpy.ops.object.mode_set(mode="OBJECT")
    objs[k] = o
for k_, o in objs.items(): dbg("region_" + k_, o)
for o in objs.values(): repair(o)
if "white" in objs:
    for k in ("slate", "beige"):
        if k in objs: boolean(objs["white"], objs[k], "DIFFERENCE", keep=True)
    # self-clean: drop any white piece (skull/bone) left open or reduced to a sliver
    w = objs["white"]
    if stats(w)[1]:
        bpy.ops.object.select_all(action="DESELECT"); w.select_set(True); bpy.context.view_layer.objects.active = w
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.separate(type="LOOSE"); bpy.ops.object.mode_set(mode="OBJECT")
        pieces = list(bpy.context.selected_objects); good = []
        for pc in pieces:
            v_, nm_ = stats(pc)
            if nm_ == 0 and abs(v_) > 2.0: good.append(pc)
            else: bpy.data.objects.remove(pc)
        if good:
            objs["white"] = join(good, "white")
        else:
            del objs["white"]
for o in list(coll.objects):
    if o.name not in objs and o.name != "Envelope": bpy.data.objects.remove(o)


# ------------------------------------------------------------------ surface texture: carved stone grain
# A normal map cannot print, so the stone grain is real geometry: large exposed faces (flagstone tops,
# capstone tops, wall faces) are refined to ~edge_mm triangles and their inner vertices pushed INTO the
# material by a fractal stone pattern. Carve-only: clearances only grow, regions never overlap, face
# borders stay put so every region stays closed. Door slots keep their exact size (keep-out).
from mathutils import noise
from mathutils.geometry import tessellate_polygon
ST = IF["surface_texture"]
SLOT_KO = [(r[0] - ST["slot_keepout_mm"], r[1] - ST["slot_keepout_mm"], r[2] + ST["slot_keepout_mm"],
            r[3] + ST["slot_keepout_mm"]) for r in geom.door_slots(L, ox)]


def stone_depth(co, amp):
    q = co / ST["scale_mm"]
    f = noise.fractal(q, 0.9, 2.1, 4, noise_basis="PERLIN_ORIGINAL")            # ~[-1, 1]
    cell = noise.voronoi(q * 0.7, distance_metric="DISTANCE")[0]                # pits/chisel marks
    d_ = 0.5 + 0.45 * f + 0.35 * max(0.0, 0.35 - cell[0]) / 0.35
    return amp * min(1.0, max(0.0, d_))


def texture_region(o, kind):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    lay = bm.faces.layers.int.new("tex")
    def pick(f):
        n = f.normal; c = f.calc_center_median()
        if f.calc_area() < ST["min_face_area_mm2"]: return 0
        if any(abs((v.co - c).dot(n)) > 0.02 for v in f.verts): return 0              # flat faces only (curved walls)
        if any(r[0] <= c.x <= r[2] and r[1] <= c.y <= r[3] for r in SLOT_KO): return 0
        if n.z > 0.95 and abs(c.z - FLOOR) < 0.35: return 1                       # flagstone tops
        if kind == "beige" and n.z > 0.95 and c.z > TOP - 0.6: return 3            # capstone tops
        if kind == "slate" and abs(n.z) < 0.15 and FLOOR + 0.2 < c.z < TOP - CAP: return 2   # wall faces
        return 0
    sel = []
    for f in bm.faces:
        f[lay] = pick(f)
        if f[lay]: sel.append(f)
    if not sel: bm.free(); return 0
    def nmc(): return sum(1 for e in bm.edges if not e.is_manifold)
    if os.environ.get("DF_DEBUG"): print("TEX", kind, "start nm", nmc())
    bmesh.ops.triangulate(bm, faces=sel, ngon_method="EAR_CLIP")
    if os.environ.get("DF_DEBUG"): print("TEX", kind, "tri nm", nmc())
    # longest-edge bisection: the whole mesh is triangles (ear-clipped once, up front), and every long edge
    # touching the textured area is split together with BOTH its triangles, so no face is ever re-fanned.
    protect = set()
    for f in [f for f in bm.faces if len(f.verts) > 3]:
        vs = list(f.verts); nrm0 = f.normal.copy(); tag = f[lay]
        tris = tessellate_polygon([[v.co for v in vs]])
        ring = {frozenset((i, (i + 1) % len(vs))) for i in range(len(vs))}
        chords = {frozenset(pr) for t3 in tris for pr in ((t3[0], t3[1]), (t3[1], t3[2]), (t3[2], t3[0]))} - ring
        if len(tris) != len(vs) - 2 or any(bm.edges.get([vs[a], vs[b]]) for a, b in (tuple(c) for c in chords)):
            protect.update(f.edges); continue                     # self-touching n-gon: leave it exactly as it is
        big = max(tris, key=lambda t3: (vs[t3[1]].co - vs[t3[0]].co).cross(vs[t3[2]].co - vs[t3[0]].co).length)
        flip = (vs[big[1]].co - vs[big[0]].co).cross(vs[big[2]].co - vs[big[0]].co).dot(nrm0) < 0   # one winding per n-gon
        bm.faces.remove(f)
        for t3 in tris:
            nf = bm.faces.new([vs[t3[0]], vs[t3[2]], vs[t3[1]]] if flip else [vs[t3[0]], vs[t3[1]], vs[t3[2]]]); nf[lay] = tag
    if os.environ.get("DF_DEBUG"): print("TEX", kind, "full-tri nm", nmc())
    for it_ in range(30):
        long_ = sorted((e for e in bm.edges if len(e.link_faces) == 2 and e.calc_length() > ST["edge_mm"]
                        and e not in protect and any(f[lay] for f in e.link_faces)), key=lambda e: -e.calc_length())
        if not long_ or (it_ > 8 and len(long_) < 50): break      # a few slivers by protected n-gons stay long
        n_split = 0
        for e in long_:
            if not e.is_valid: continue
            fs = list(e.link_faces)
            if len(fs) != 2 or any(len(f.verts) != 3 for f in fs): continue
            opp = [next(v for v in f.verts if v not in e.verts) for f in fs]
            nv = bmesh.utils.edge_split(e, e.verts[0], 0.5)[1]
            for f, ov in zip(fs, opp):
                bmesh.utils.face_split(f, nv, ov)
            n_split += 1
        if os.environ.get("DF_DEBUG"): print("TEX", kind, "iter", it_, "split", n_split, "nm", nmc())
    amp = {1: ST["floor_depth_mm"], 2: ST["wall_depth_mm"], 3: ST["cap_depth_mm"]}
    bm.normal_update(); moved = 0
    for v in bm.verts:
        fs = v.link_faces
        if not fs or any(not f[lay] for f in fs): continue
        n = fs[0].normal.copy(); k = fs[0][lay]
        if any(f[lay] != k or f.normal.dot(n) < 0.999 for f in fs): continue
        v.co -= n * stone_depth(v.co, amp[k]); moved += 1
    bm.faces.layers.int.remove(lay)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return moved


import stone_field
SF_CTX = {"cfg": SF, "FLOOR": FLOOR, "TOP": TOP, "CAP": CAP, "F": F, "slot_ko": SLOT_KO, "ko_boxes": KO_BOXES, "ko_shapes": KO_SHAPES, "P": P, "ox": ox,
          "split_names": list(SF.get("floor", {}).get("split_weights", {"1": 1})), "split_w": list(SF.get("floor", {}).get("split_weights", {"1": 1}).values()),
          "walls": stone_field.Walls(wall_loops, zb, SF.get("wall", {}), seed) if SF_ON else None}
texture = {}
for k_ in ("slate", "beige"):
    if k_ in objs:
        nm_before = stats(objs[k_])[1]; keep_ = objs[k_].data.copy()
        texture[k_] = stone_field.carve(objs[k_], k_, SF_CTX, dbg=(print if os.environ.get("DF_DEBUG") else None)) if SF_ON \
            else texture_region(objs[k_], k_)
        if (stats(objs[k_])[1] > nm_before and repair(objs[k_]) > nm_before) or not floor_clear(objs[k_]):
            if os.environ.get("DF_DEBUG"):
                tr_ = BVHTree.FromObject(objs[k_], bpy.context.evaluated_depsgraph_get())
                for x, y in CELL_CENTRES:
                    loc, nrm, idx, _ = tr_.ray_cast(Vector((x, y, TOP + 20)), Vector((0, 0, -1)))
                    if loc is not None and loc.z > FLOOR + 1:
                        print("COVER", (round(x, 1), round(y, 1)), tuple(round(q, 2) for q in loc), tuple(round(q, 2) for q in nrm), idx)
                        pf = objs[k_].data.polygons[idx] if idx < len(objs[k_].data.polygons) else None
                        if pf: print("   face verts", [tuple(round(q, 1) for q in objs[k_].data.vertices[i].co) for i in pf.vertices][:8], len(pf.vertices))
                        break
            old_ = objs[k_].data; objs[k_].data = keep_; bpy.data.meshes.remove(old_)
            texture[k_] = "rolled back (opened the mesh or covered the floor)"
        else:
            bpy.data.meshes.remove(keep_)


# ------------------------------------------------------------------ checks
def zintervals(bvh, x, y, z0, z1):
    hits, z = [], z0
    while True:
        loc, nrm, idx, dist = bvh.ray_cast(Vector((x, y, z)), Vector((0, 0, 1)), z1 - z)
        if loc is None: break
        hits.append(loc.z); z = loc.z + 1e-4
    return [(hits[i], hits[i + 1]) for i in range(0, len(hits) - 1, 2)]


def overlap(A, B, step=0.5):
    """Volume inside both A and B, by vertical ray parity on a step-mm grid."""
    ca = [A.matrix_world @ Vector(c) for c in A.bound_box]; cb = [B.matrix_world @ Vector(c) for c in B.bound_box]
    lo = [max(min(c[i] for c in ca), min(c[i] for c in cb)) for i in range(3)]
    hi = [min(max(c[i] for c in ca), max(c[i] for c in cb)) for i in range(3)]
    if any(hi[i] <= lo[i] for i in range(3)): return 0.0
    dg = bpy.context.evaluated_depsgraph_get()
    ta, tb = BVHTree.FromObject(A, dg), BVHTree.FromObject(B, dg)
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


checks = {"layout": L["id"], "seed": seed, "regions": {}, "overlaps_mm3": {}, "features": len(features),
          "wall_loops": len(wall_loops), "courses": len(zb) + 1,
          "skipped_cutter_groups": {"masonry": skipped_masonry, "caps": skipped_caps, "features": skipped_features, "door_slots": skipped_slots},
          "underside_id": [ID_BIG, ID_SMALL] if idcell else None, "door_slots": len(geom.door_slots(L, ox)),
          "interface": geom.INTERFACE, "wall_details": detail_count}
for k, o in objs.items():
    v, nm = stats(o)
    c2 = [o.matrix_world @ Vector(c) for c in o.bound_box]
    checks["regions"][k] = {"volume_mm3": round(v, 1), "nonmanifold_edges": nm,
                            "z": [round(min(c.z for c in c2), 2), round(max(c.z for c in c2), 2)]}
    if nm:
        bm = bmesh.new(); bm.from_mesh(o.data)
        checks["regions"][k]["nonmanifold_at"] = [
            (round(((e.verts[0].co + e.verts[1].co) / 2).x - ox, 1), round(((e.verts[0].co + e.verts[1].co) / 2).y, 1),
             round(((e.verts[0].co + e.verts[1].co) / 2).z, 1)) for e in bm.edges if not e.is_manifold][:6]
        bm.free()
ks = list(objs)
for i in range(len(ks)):
    for j in range(i + 1, len(ks)):
        checks["overlaps_mm3"][f"{ks[i]}&{ks[j]}"] = round(overlap(objs[ks[i]], objs[ks[j]]), 3)
allc = [objs[k].matrix_world @ v.co for k in objs for v in objs[k].data.vertices]
checks["bbox"] = [[round(min(c[i] for c in allc) - ox * (i == 0), 3) for i in range(3)],
                  [round(max(c[i] for c in allc) - ox * (i == 0), 3) for i in range(3)]]
checks["clear_corridor_width_mm"] = round(P - 2 * g - 2 * t, 2)
checks["surface_texture_vertices"] = texture
checks["floor_clear"] = {k: floor_clear(o) for k, o in objs.items() if k != "black"}
checks["ok"] = all(r["nonmanifold_edges"] == 0 for r in checks["regions"].values()) and \
    all(v < 0.5 for v in checks["overlaps_mm3"].values()) and all(checks["floor_clear"].values())
json.dump(checks, open(a.out + "_checks.json", "w"), indent=1)
print("CHECKS", json.dumps(checks))

# ------------------------------------------------------------------ export (module at its own origin)
bpy.data.objects.remove(env)
for o in objs.values():
    o.location.x -= ox
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.transform_apply(location=True)
bpy.ops.wm.save_as_mainfile(filepath=a.out + ".blend")
for k, o in objs.items():
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
    bpy.ops.wm.stl_export(filepath=f"{a.out}_{k}.stl", export_selected_objects=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.wm.stl_export(filepath=a.out + ".stl", export_selected_objects=True)

# ------------------------------------------------------------------ previews
COL = {"black": (0.04, 0.04, 0.045, 1), "slate": (0.40, 0.44, 0.48, 1), "beige": (0.78, 0.71, 0.58, 1), "white": (0.93, 0.93, 0.90, 1)}
for k, o in objs.items(): o.color = COL[k]
Wm, Hm = Wc * P, Hc * P
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); coll.objects.link(cam)
ctr = Vector((Wm / 2, Hm / 2, F)); span = max(Wm, Hm)
sc.camera = cam
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "OBJECT"
sc.display.shading.show_cavity = True; sc.display.shading.cavity_type = "BOTH"
sc.display.shading.cavity_ridge_factor = 1.2; sc.display.shading.cavity_valley_factor = 1.4
sc.display.shading.show_shadows = True
sc.world = bpy.data.worlds.new("w"); sc.world.color = (0.07, 0.08, 0.10)
sc.render.resolution_x, sc.render.resolution_y = 1100, 850
cam.location = ctr + Vector((span * 0.45, -span * 0.85, span * 0.75)); cam.data.lens = 38
cam.rotation_euler = (cam.location - ctr).to_track_quat("Z", "Y").to_euler()
sc.render.filepath = a.out + "_preview.png"; bpy.ops.render.render(write_still=True)
cam.data.type = "ORTHO"; cam.data.ortho_scale = span * 1.08
cam.location = Vector((Wm / 2, Hm / 2, 200)); cam.rotation_euler = (0, 0, 0)
sc.render.resolution_x = max(64, int(1000 * Wm / span)); sc.render.resolution_y = max(64, int(1000 * Hm / span))
sc.render.filepath = a.out + "_top.png"; bpy.ops.render.render(write_still=True)
print("DONE", a.out)
