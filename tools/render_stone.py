# Close-up of a built module's stonework under a low raking light (shows real relief, no normal maps):
#   flatpak run org.blender.Blender -b -P tools/render_stone.py -- <exports/modules/ID/ID> <out.png> [corner|wide|floor|wall]
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; pre, out = a[0], a[1]; mode = a[2] if len(a) > 2 else "corner"; wide = mode == "wide"
bpy.ops.wm.read_factory_settings(use_empty=True)
cols = {"black": (0.015, 0.015, 0.018), "slate": (0.20, 0.23, 0.27), "beige": (0.60, 0.52, 0.38), "white": (0.85, 0.85, 0.82)}
objs = {}
for k, c in cols.items():
    try: bpy.ops.wm.stl_import(filepath=f"{pre}_{k}.stl")
    except Exception: continue
    if not bpy.context.selected_objects: continue
    o = bpy.context.selected_objects[0]; m = bpy.data.materials.new(k); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = 0.85
    o.data.materials.append(m); objs[k] = o
vs = [v.co for v in objs["black"].data.vertices]
mn = Vector([min(v[i] for v in vs) for i in range(3)]); mx = Vector([max(v[i] for v in vs) for i in range(3)])
W, H = mx.x - mn.x, mx.y - mn.y
if wide:
    tgt = Vector((mn.x + W * 0.5, mn.y + H * 0.55, 8)); cam_loc = Vector((mn.x + W * 0.5, mn.y - H * 0.35, 8 + max(W, H) * 0.95)); lens = 32
elif mode == "floor":   # miniature's-eye view across the floor towards the back wall
    tgt = Vector((mn.x + W * 0.45, mn.y + H * 0.62, 9)); cam_loc = Vector((mn.x + W * 0.38, mn.y + H * 0.22, 32)); lens = 40
elif mode == "wall":    # straight at the back wall
    tgt = Vector((mn.x + W * 0.5, mn.y + H - 8, 13)); cam_loc = Vector((mn.x + W * 0.5 - 10, mn.y + H - 62, 26)); lens = 50
else:   # a back corner of the module, from inside
    tgt = Vector((mn.x + 14, mn.y + H - 14, 11)); cam_loc = tgt + Vector((38, -46, 34)); lens = 50
bpy.ops.object.camera_add(location=cam_loc); cam = bpy.context.active_object
cam.rotation_euler = (tgt - cam_loc).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
sc = bpy.context.scene; sc.camera = cam
bpy.ops.object.light_add(type="SUN"); s = bpy.context.active_object; s.data.energy = 4.0; s.data.angle = math.radians(2)
s.rotation_euler = (math.radians(72), 0, math.radians(-60 if mode in ("floor", "wall") else -35))     # low and raking, from the camera's left
bpy.ops.object.light_add(type="SUN"); f = bpy.context.active_object; f.data.energy = 0.6
f.rotation_euler = (math.radians(30), 0, math.radians(150))
w = bpy.data.worlds.new("w"); w.color = (0.12, 0.12, 0.14); sc.world = w
ids = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in ids else "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 1200, 900
try:
    sc.eevee.use_gtao = True; sc.eevee.gtao_distance = 2.0
except Exception: pass
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
