"""Blender (5.x, background): removable door for the door slots (issue #4).

flatpak run org.blender.Blender -b -P $REPO/generator/blender_door.py -- OUT_DIR [THICKNESS ...]

One door per thickness (default: the interface door thickness). It prints flat,
face up: beige plank panel (slot 3) with black iron straps and knob (slot 1)
on top, so there is a single colour change. The panel edges slide into the
2.9 mm wall-end slots; the straps stop short of the edges so only the panel
enters the slot. A tab with a finger hole on top lifts it out.
Writes door_t<NN>_{beige,black}.stl, door_t<NN>.stl, door_t<NN>_checks.json and a preview.
"""
import sys, os, json, math
import bpy, bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out_dir = argv[0]; thicknesses = [float(a) for a in argv[1:]]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import geom
from geom import IF, P, g, t, FLOOR, TOP

ds = IF["door_slot_mm"]
gap_w = P - 2 * g - 2 * t
DW = gap_w + 2 * (ds["depth"] - ds["side_clearance"])       # panel width, edges ride in the slots
DH = TOP + IF["door_post_mm"]["above_wall"] - FLOOR - 0.5   # from the threshold to just under the post tops
TAB_W, TAB_H, HOLE = 9.0, 6.0, 3.4
thicknesses = thicknesses or [ds["door_thickness"]]
os.makedirs(out_dir, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.unit_settings.system = "METRIC"; sc.unit_settings.scale_length = 0.001
    return sc


def box(name, x0, y0, z0, x1, y1, z1):
    me = bpy.data.meshes.new(name)
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    me.from_pydata(v, [], [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def boolean(target, tool, op):
    m = target.modifiers.new(op, "BOOLEAN"); m.operation = op; m.object = tool; m.solver = "EXACT"; m.use_self = True
    bpy.context.view_layer.objects.active = target; bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(tool); return target


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    objs[0].name = name; return objs[0]


def stats(o):
    bm = bmesh.new(); bm.from_mesh(o.data); v = bm.calc_volume(signed=True)
    nm = sum(1 for e in bm.edges if not e.is_manifold); bm.free(); return v, nm


for T in thicknesses:
    sc = reset(); tag = f"door_t{round(T * 10):02d}"
    # beige panel with tab, finger hole and plank grooves
    panel = join([box("p", 0, 0, 0, DW, DH, T), box("tab", DW / 2 - TAB_W / 2, DH - 0.5, 0, DW / 2 + TAB_W / 2, DH + TAB_H, T)], "beige")
    bpy.ops.object.select_all(action="DESELECT"); panel.select_set(True)
    m = panel.modifiers.new("u", "REMESH"); panel.modifiers.remove(m)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=1e-4)
    bpy.ops.object.mode_set(mode="OBJECT")
    boolean(panel, box("self", -1, -1, -1, DW + 1, DH + TAB_H + 1, T + 1), "INTERSECT")    # fuse panel and tab
    bpy.ops.mesh.primitive_cylinder_add(radius=HOLE / 2, depth=T + 2, vertices=24, location=(DW / 2, DH + TAB_H / 2 - 0.3, T / 2))
    boolean(panel, bpy.context.active_object, "DIFFERENCE")
    grooves = [box("gr", x - 0.25, 1.0, T - 0.4, x + 0.25, DH - 1.0, T + 1) for x in [DW * k / 6 for k in range(1, 6)]]
    boolean(panel, join(grooves, "grooves"), "DIFFERENCE")
    # black iron straps (stop 2.2 mm short of the slot edges) and a knob
    e = ds["depth"] + 0.4
    straps = [box("s", e, y, T, DW - e, y + 2.4, T + 0.6) for y in (3.0, DH - 5.4)]
    bpy.ops.mesh.primitive_cylinder_add(radius=1.6, depth=1.4, vertices=20, location=(DW * 0.72, DH / 2, T + 0.7))
    black = join(straps + [bpy.context.active_object], "black")
    boolean(black, box("blk", -1, -1, T, DW + 1, DH + TAB_H + 1, T + 3), "INTERSECT")
    v_b, nm_b = stats(panel); v_k, nm_k = stats(black)
    checks = {"door": tag, "thickness_mm": T, "panel_width_mm": round(DW, 2), "panel_height_mm": round(DH, 2),
              "slot_width_mm": ds["width"], "clearance_per_side_mm": round((ds["width"] - T) / 2, 2),
              "gap_width_mm": round(gap_w, 2), "beige": {"volume_mm3": round(v_b, 1), "nonmanifold_edges": nm_b},
              "black": {"volume_mm3": round(v_k, 1), "nonmanifold_edges": nm_k}, "interface": geom.INTERFACE,
              "ok": nm_b == 0 and nm_k == 0}
    json.dump(checks, open(os.path.join(out_dir, tag + "_checks.json"), "w"), indent=1)
    print("CHECKS", json.dumps(checks))
    for o in (panel, black):
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
        bpy.ops.wm.stl_export(filepath=os.path.join(out_dir, f"{tag}_{o.name}.stl"), export_selected_objects=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.wm.stl_export(filepath=os.path.join(out_dir, tag + ".stl"), export_selected_objects=True)
    panel.color = (0.78, 0.71, 0.58, 1); black.color = (0.05, 0.05, 0.05, 1)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam)
    ctr = Vector((DW / 2, (DH + TAB_H) / 2, 0)); cam.location = ctr + Vector((25, -45, 55))
    cam.rotation_euler = (cam.location - ctr).to_track_quat("Z", "Y").to_euler(); sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "OBJECT"
    sc.display.shading.show_cavity = True; sc.display.shading.show_shadows = True
    sc.render.resolution_x, sc.render.resolution_y = 700, 600
    sc.render.filepath = os.path.join(out_dir, tag + "_preview.png"); bpy.ops.render.render(write_still=True)
