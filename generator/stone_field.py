"""Carve-only stone relief for a colour region (Blender bmesh, used by blender_module.py).

A normal map cannot print, so the stone look is real geometry, modelled on the chunky ashlar of
the reference photos (ART_DIRECTION.md):
  walls   courses of rectangular blocks: deep mortar, pillowed (rounded) block edges, rough
          crinkled faces, some blocks set back
  floors  one rounded, slightly tilted flagstone per face with a crinkled rock surface
  caps    rough blocks with rounded edges
Every vertex only moves INTO the material (walls along -normal, floors/caps straight down), so
clearances only grow and colour regions never overlap. The mesh is refined adaptively where
the relief changes fast (mortar, edges, creases) and stays coarse elsewhere. Settings:
interface_v1.json "stone_field".
"""
import math, bisect, random
import bmesh
from mathutils import Vector, noise, kdtree
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

SURF = (1, 2, 3)          # 1 floor top, 2 wall face, 3 cap top
FOLLOW = {1: (4,), 3: (5,), 2: ()}   # vertical side faces that bend with a floor/cap edge


def smooth(e0, e1, x):
    if x <= e0: return 0.0
    if x >= e1: return 1.0
    t = (x - e0) / (e1 - e0)
    return t * t * (3 - 2 * t)


def h01(a, b=0, c=0):
    """Deterministic hash of ints -> [0, 1)."""
    x = (a * 73856093) ^ (b * 19349663) ^ (c * 83492791)
    x = (x ^ (x >> 13)) * 1274126177 & 0xFFFFFFFF
    return (x ^ (x >> 16)) / 4294967296.0


def crinkle(p, scale):
    """Crumpled-rock relief in [0, 1]: sharp creases (1) between rounded lumps (~0.3)."""
    r = noise.turbulence(p / scale, 3, True, noise_basis="PERLIN_ORIGINAL")
    c = 1.0 - min(1.0, r / 1.1)
    return min(1.0, max(0.0, (c - 0.22) / 0.5))       # stretched: raw turbulence is low-contrast


class Walls:
    """Block layout on the wall faces: courses by height, head joints by distance along each wall loop."""

    def __init__(self, loops, beds, cfg, seed):
        self.cfg = cfg; self.beds = sorted(beds)
        pts, self.data, self.length = [], [], []
        for li, lp in enumerate(loops):
            s = 0.0
            for i in range(len(lp)):
                a = Vector(lp[i]); b = Vector(lp[(i + 1) % len(lp)]); d = b - a; Ln = d.length
                if Ln < 1e-6: continue
                u = d / Ln; n = int(Ln / 0.4) + 1
                for k in range(n + 1):
                    q = a + u * (Ln * k / n); pts.append((q.x, q.y, 0.0)); self.data.append((li, s, a, u, Ln))
                s += Ln
            self.length.append(s)
        self.kd = kdtree.KDTree(max(1, len(pts)))
        for i, p in enumerate(pts): self.kd.insert(p, i)
        self.kd.balance()
        lo, hi = cfg["stone_length_mm"]
        self.joints, self.recess = [], []
        for li, Lt in enumerate(self.length):
            jl, rl = [], []
            for k in range(len(self.beds) + 1):
                rng = random.Random(seed * 7919 + li * 131 + k)
                x, js = rng.uniform(0, hi), []
                while x < Lt - lo * 0.6:
                    js.append(x); x += rng.uniform(lo, hi)
                if not js: js = [0.0]
                jl.append(js); rl.append([rng.random() for _ in js])
            self.joints.append(jl); self.recess.append(rl)

    def depth(self, p):
        c = self.cfg
        _, idx, _ = self.kd.find((p.x, p.y, 0.0))
        li, s0, a, u, Ln = self.data[idx]
        s = s0 + min(Ln, max(0.0, (p.x - a.x) * u.x + (p.y - a.y) * u.y))
        Lt = self.length[li]
        k = bisect.bisect_right(self.beds, p.z)
        dz = 9.0
        if k > 0: dz = abs(p.z - self.beds[k - 1])
        if k < len(self.beds): dz = min(dz, abs(self.beds[k] - p.z))
        js = self.joints[li][k]; i = bisect.bisect_right(js, s)
        left = js[i - 1] if i > 0 else js[-1] - Lt
        right = js[i] if i < len(js) else js[0] + Lt
        ds = min(s - left, right - s); sid = (i - 1) % len(js)
        dj = min(ds, dz) + c["edge_jitter_mm"] * noise.noise(p / 1.8)
        mw = c["mortar_width_mm"] / 2
        mortar = c["mortar_depth_mm"] * (1 - smooth(mw - 0.12, mw + 0.18, dj))
        pillow = c["pillow_mm"] * (1 - smooth(mw, mw + c["pillow_radius_mm"], dj))
        stone = c["recess_mm"] * self.recess[li][k][sid] + c["rough_mm"] * crinkle(p, c["rough_scale_mm"]) \
            + c.get("fine_mm", 0.0) * crinkle(p + Vector((3.7, 11.2, 0)), c.get("fine_scale_mm", 1.0))
        return min(c["max_depth_mm"], max(mortar, pillow + soft(stone, c["face_max_mm"])))


def flat_depth(p, dE, sid, centre, c, ctx=None):
    j = c["edge_jitter_mm"] * noise.noise(p / 2.5)
    edge = c["edge_round_mm"] * (1 - smooth(0.0, c["edge_radius_mm"], dE + j))
    if ctx is not None and "seam_width_mm" in c:          # floor: one cell = 1-4 stones
        dS, sub = seam_info(p, ctx); sid = sid * 64 + sub
        dS += 0.5 * j
        hw = c["seam_width_mm"] / 2
        edge = max(edge, c["seam_round_mm"] * (1 - smooth(hw, hw + c["edge_radius_mm"] * 0.7, dS)))
    cx, cy = centre
    tilt = c["tilt_mm"] * (1 + 2 * ((h01(sid, 1) - 0.5) * (p.x - cx) + (h01(sid, 2) - 0.5) * (p.y - cy)) / 22.0)
    rough = c["rough_mm"] * crinkle(p, c["rough_scale_mm"]) + c.get("fine_mm", 0.0) * crinkle(p + Vector((17.3, 5.1, 0)), c.get("fine_scale_mm", 1.0))
    cushion = c.get("cushion_mm", 0.0) * (0.5 + 0.5 * noise.noise(p / c.get("cushion_scale_mm", 8.0) + Vector((sid * 1.37, 0, 0))))
    face = soft(c["recess_mm"] * h01(sid % 100003) + tilt + rough + cushion, c["face_max_mm"])
    return min(c["max_depth_mm"], face + edge)            # outlines always cut deeper than the rough face


def soft(d, m):
    """Saturate smoothly at m (a hard clamp leaves flat mesas)."""
    return m * math.tanh(max(0.0, d) / m)


SPLITS = {"1": [], "2h": [(0, .5, 1, .5)], "2v": [(.5, 0, .5, 1)], "3a": [(.5, 0, .5, 1), (.5, .5, 1, .5)],
          "3b": [(0, .45, 1, .45), (.55, .45, .55, 1)], "4": [(.5, 0, .5, 1), (0, .5, 1, .5)]}


def seam_info(p, ctx):
    """Decorative seams inside a floor cell: (distance to nearest seam in mm, sub-stone index)."""
    P, ox = ctx["P"], ctx["ox"]
    u, v = (p.x - ox) / P, p.y / P; i, j = math.floor(u), math.floor(v); u -= i; v -= j
    names = ctx["split_names"]; w = ctx["split_w"]
    r = h01(i + 1000, j + 1000, 7) * sum(w); acc = 0.0; pat = names[-1]
    for nm, ww in zip(names, w):
        acc += ww
        if r < acc: pat = nm; break
    rot = h01(i + 1000, j + 1000, 9) < 0.5
    if rot: u, v = v, u
    best, sub = 99.0, 0
    for (u0, v0, u1, v1) in SPLITS[pat]:
        if u0 == u1:
            if v0 <= v <= v1: best = min(best, abs(u - u0) * P)
            sub = sub * 2 + (u > u0 and v0 <= v <= v1)
        else:
            if u0 <= u <= u1: best = min(best, abs(v - v0) * P)
            sub = sub * 2 + (v > v0 and u0 <= u <= u1)
    return best, (i * 131 + j) * 16 + sub


def box_dist(p, b):
    dx = max(b[0] - p.x, 0.0, p.x - b[3]); dy = max(b[1] - p.y, 0.0, p.y - b[4]); dz = max(b[2] - p.z, 0.0, p.z - b[5])
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def carve(o, region, ctx, dbg=None):
    """Carve stone relief into object o (region 'slate' or 'beige'). Returns a stats dict."""
    C = ctx["cfg"]; FLOOR, TOP, CAP, F = ctx["FLOOR"], ctx["TOP"], ctx["CAP"], ctx["F"]
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    tag = bm.faces.layers.int.new("tag"); sidl = bm.faces.layers.int.new("sid")
    slot2d = ctx["slot_ko"]

    def pick(f):
        n = f.normal; c = f.calc_center_median()
        if any(abs((v.co - c).dot(n)) > 0.02 for v in f.verts): return 0
        if any(r[0] <= c.x <= r[2] and r[1] <= c.y <= r[3] for r in slot2d): return 0
        A = f.calc_area(); zs = [v.co.z for v in f.verts]
        if n.z > 0.95 and abs(c.z - FLOOR) < 0.35 and A >= 2.0: return 1
        if region == "beige" and n.z > 0.95 and c.z > TOP - 0.6 and A >= 2.0: return 3
        if abs(n.z) < 0.15:
            if min(zs) >= F - 0.05 and max(zs) <= FLOOR + 0.15: return 4
            if region == "beige" and min(zs) >= TOP - CAP - 0.05: return 5
            if region == "slate" and FLOOR + 0.2 < c.z < TOP - CAP and A >= 1.0: return 2
        return 0

    centres = {}
    for i, f in enumerate(bm.faces):
        f[tag] = pick(f); f[sidl] = i + 1
        if f[tag] in (1, 3):
            c = f.calc_center_median(); centres[i + 1] = (c.x, c.y)
    if not any(f[tag] in SURF for f in bm.faces):
        bm.free(); return {"moved": 0}

    # ---- triangulate every n-gon once (self-touching n-gons stay as they are, protected)
    protect = set()
    for f in [f for f in bm.faces if len(f.verts) > 3]:
        vs = list(f.verts); nrm0 = f.normal.copy(); tg = f[tag]; sd = f[sidl]
        tris = tessellate_polygon([[v.co for v in vs]])
        ring = {frozenset((i, (i + 1) % len(vs))) for i in range(len(vs))}
        chords = {frozenset(pr) for t3 in tris for pr in ((t3[0], t3[1]), (t3[1], t3[2]), (t3[2], t3[0]))} - ring
        if len(tris) != len(vs) - 2 or any(bm.edges.get([vs[a], vs[b]]) for a, b in (tuple(c) for c in chords)):
            protect.update(f.edges); continue
        big = max(tris, key=lambda t3: (vs[t3[1]].co - vs[t3[0]].co).cross(vs[t3[2]].co - vs[t3[0]].co).length)
        flip = (vs[big[1]].co - vs[big[0]].co).cross(vs[big[2]].co - vs[big[0]].co).dot(nrm0) < 0
        bm.faces.remove(f)
        for t3 in tris:
            nf = bm.faces.new([vs[t3[0]], vs[t3[2]], vs[t3[1]]] if flip else [vs[t3[0]], vs[t3[1]], vs[t3[2]]])
            nf[tag] = tg; nf[sidl] = sd

    # ---- distance to the outline of each floor/cap stone (for the rounded edges)
    bpts = []
    for e in bm.edges:
        ks = [f[tag] for f in e.link_faces]
        s_ = [k for k in ks if k in (1, 3)]
        if len(s_) == 1:
            a, b = e.verts[0].co, e.verts[1].co; n = max(1, int((b - a).length / 0.25))
            for i in range(n + 1): bpts.append(a.lerp(b, i / n))
    kdE = kdtree.KDTree(max(1, len(bpts)))
    for i, q in enumerate(bpts): kdE.insert(q, i)
    kdE.balance()

    walls = ctx["walls"]

    def field(p, k, sid):
        if k == 2: return walls.depth(p)
        dE = kdE.find(p)[2] if bpts else 9.0
        return flat_depth(p, dE, sid, centres.get(sid, (p.x, p.y)), C["floor"] if k == 1 else C["cap"], ctx if k == 1 else None)

    cache = {}

    def vdep(v, k, sid):
        d = cache.get(v)
        if d is None: d = cache[v] = field(v.co, k, sid)
        return d

    emin = {1: C["floor"]["edge_mm"][0], 2: C["wall"]["edge_mm"][0], 3: C["cap"]["edge_mm"][0]}
    emax = {1: C["floor"]["edge_mm"][1], 2: C["wall"]["edge_mm"][1], 3: C["cap"]["edge_mm"][1]}
    tol = C["variation_tol_mm"]
    settled = set()
    for it_ in range(C.get("max_refine_passes", 26)):
        todo = []
        for e in bm.edges:
            if e in settled or e in protect: continue
            fs = e.link_faces
            if len(fs) != 2 or len(fs[0].verts) != 3 or len(fs[1].verts) != 3:
                settled.add(e); continue
            sf = fs[0] if fs[0][tag] in SURF else (fs[1] if fs[1][tag] in SURF else None)
            if sf is None: settled.add(e); continue
            k = sf[tag]; Ln = e.calc_length()
            if Ln <= emin[k]: settled.add(e); continue
            if Ln > emax[k]: todo.append((Ln, e)); continue
            a, b = e.verts; da = vdep(a, k, sf[sidl]); db = vdep(b, k, sf[sidl])
            dm = field((a.co + b.co) / 2, k, sf[sidl])
            if abs(dm - (da + db) / 2) > tol or abs(da - db) > 0.3: todo.append((Ln, e))
            else: settled.add(e)
        if not todo: break
        if dbg and it_ in (25, 26):
            for Ln, e in todo[:6]:
                fs = e.link_faces
                dbg(f"   loop edge L={Ln:.3f} tags={[f[tag] for f in fs]} nverts={[len(f.verts) for f in fs]} at {tuple(round(c, 2) for c in (e.verts[0].co + e.verts[1].co) / 2)}")
        todo.sort(key=lambda x: -x[0]); n_split = 0
        for _, e in todo:
            if not e.is_valid: continue
            fs = list(e.link_faces)
            if len(fs) != 2 or any(len(f.verts) != 3 for f in fs): continue
            opp = [next(v for v in f.verts if v not in e.verts) for f in fs]
            nv = bmesh.utils.edge_split(e, e.verts[0], 0.5)[1]
            for f, ov in zip(fs, opp): bmesh.utils.face_split(f, nv, ov)
            n_split += 1
        if dbg: dbg(f"stone {region} iter {it_} split {n_split} faces {len(bm.faces)}")

    # ---- which vertices may move, and in which direction
    bm.normal_update()
    move, pinned = {}, []
    for v in bm.verts:
        fs = v.link_faces
        if not fs: continue
        ks = [f[tag] for f in fs]
        surf = {k for k in ks if k in SURF}
        if 0 in ks or len(surf) != 1 or any(len(f.verts) > 3 for f in fs):
            if surf: pinned.append(v.co.copy())
            continue
        k = surf.pop()
        if any(kk != k and kk not in FOLLOW[k] for kk in ks):
            pinned.append(v.co.copy()); continue
        sfs = [f for f in fs if f[tag] == k]
        if k == 2:
            n0 = sfs[0].normal
            if any(f.normal.dot(n0) < 0.9 for f in sfs): pinned.append(v.co.copy()); continue
            nd = sum((f.normal for f in sfs), Vector()); nd.z = 0
            if nd.length < 1e-6: pinned.append(v.co.copy()); continue
            nd.normalize()
        else:
            nd = Vector((0, 0, 1))
        move[v] = (k, sfs[0][sidl], nd)
    kdP = kdtree.KDTree(max(1, len(pinned)))
    for i, q in enumerate(pinned): kdP.insert(q, i)
    kdP.balance()
    bvh = BVHTree.FromBMesh(bm)
    kos = ctx["ko_boxes"]; fadeK = C["keepout_fade_mm"]; fadeP = C["pin_fade_mm"]; core = C["wall"]["min_core_mm"]
    moved, dmax = 0, 0.0
    disp = []
    for v, (k, sid, nd) in move.items():
        d = vdep(v, k, sid)
        dp = kdP.find(v.co)[2] if pinned else 99.0
        d = min(d * smooth(0.0, fadeP, dp), 0.7 * dp)
        for b in kos:
            if d <= 0: break
            dk = box_dist(v.co, b)
            if dk < fadeK + 0.7: d = min(d * smooth(0.0, fadeK, dk), 0.7 * dk)
        for bb, tr in ctx.get("ko_shapes", []):          # bones: follow the actual shape, not its box
            if d <= 0: break
            if box_dist(v.co, bb) < fadeK + 0.7:
                hit = tr.find_nearest(v.co)
                if hit[0] is not None:
                    dk = max(0.0, hit[3] - 0.25)
                    d = min(d * smooth(0.0, fadeK, dk), 0.7 * dk)
        if k == 2 and d > 0:
            hit = bvh.ray_cast(v.co - nd * 0.02, -nd, 12.0)
            if hit[0] is not None: d = min(d, max(0.0, (hit[3] + 0.02 - core) / 2))
        if d > 0.005: disp.append((v, nd * -d)); dmax = max(dmax, d)
    for v, dv in disp:
        v.co += dv; moved += 1
    bm.faces.layers.int.remove(tag); bm.faces.layers.int.remove(sidl)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return {"moved": moved, "max_depth_mm": round(dmax, 3), "faces": len(o.data.polygons)}
