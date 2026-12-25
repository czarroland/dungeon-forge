# Close-up render of one sconce of a built module:  blender -b -P tools/render_closeup.py -- <exports/modules/ID/ID> <out.png>
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; pre, out = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
cols = {"black": (0.02, 0.02, 0.025), "slate": (0.22, 0.25, 0.29), "beige": (0.62, 0.55, 0.42), "white": (0.85, 0.85, 0.82)}
objs = {}
for k, c in cols.items():
    try: bpy.ops.wm.stl_import(filepath=f"{pre}_{k}.stl")
    except Exception: continue
    o = bpy.context.selected_objects[0]; m = bpy.data.materials.new(k); m.diffuse_color = (*c, 1)
    m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    o.data.materials.append(m); objs[k] = o
fl = [o for o in [objs["beige"]]][0]
pts = [fl.matrix_world @ v.co for v in fl.data.vertices if 22.6 < v.co.z < 23.3]
# cluster the first flame
p0 = pts[0]; cl = [p for p in pts if (p - p0).length < 4]
ctr = sum(cl, Vector()) / len(cl); ctr.z = 17.5
# wall normal: direction to module centre
mins = [min(v.co[i] for v in objs["black"].data.vertices) for i in range(3)]; maxs = [max(v.co[i] for v in objs["black"].data.vertices) for i in range(3)]
mc = Vector(((mins[0] + maxs[0]) / 2, (mins[1] + maxs[1]) / 2, 17.5)); d = (mc - ctr); d.z = 0; d.normalize()
side = Vector((-d.y, d.x, 0))
cam_loc = ctr + d * 34 + side * 16 + Vector((0, 0, 9))
bpy.ops.object.camera_add(location=cam_loc); cam = bpy.context.active_object
cam.rotation_euler = (ctr - cam_loc).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 50
bpy.context.scene.camera = cam
bpy.ops.object.light_add(type="SUN", location=(0, 0, 50)); s = bpy.context.active_object; s.data.energy = 3.5
s.rotation_euler = (math.radians(50), 0, math.atan2(d.y, d.x) + 0.6)
w = bpy.data.worlds.new("w"); w.color = (0.55, 0.57, 0.6); bpy.context.scene.world = w
sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 1000, 800; sc.render.filepath = out
bpy.ops.render.render(write_still=True)
