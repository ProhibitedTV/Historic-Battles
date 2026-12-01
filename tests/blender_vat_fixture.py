"""Native Blender sampling fixture: abstract looped, rigged ribbon; not a character."""
import sys,json
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import blender_vat,vat
out=Path(sys.argv[sys.argv.index("--")+1]).resolve()
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
mesh=bpy.data.meshes.new("Ribbon")
mesh.from_pydata([(-.2,0,0),(.2,0,0),(-.2,0,.4),(.2,0,.4),(-.2,0,.8),(.2,0,.8)],[],[(0,1,3,2),(2,3,5,4)])
mesh.update()
uv=mesh.uv_layers.new(name="UVMap")
for loop in mesh.loops:uv.data[loop.index].uv=(float(loop.vertex_index%2),float(loop.vertex_index//2)/2)
mat=bpy.data.materials.new("RibbonColor");mat.diffuse_color=(.3,.5,.7,1);mesh.materials.append(mat)
obj=bpy.data.objects.new("Ribbon",mesh);bpy.context.collection.objects.link(obj)
arm_data=bpy.data.armatures.new("Armature");arm=bpy.data.objects.new("Armature",arm_data);bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm;arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT");bone=arm_data.edit_bones.new("NeutralBend");bone.head=(0,0,0);bone.tail=(0,0,.8)
bpy.ops.object.mode_set(mode="OBJECT")
group=obj.vertex_groups.new(name="NeutralBend");group.add([0,1,2,3,4,5],1.0,"REPLACE")
mod=obj.modifiers.new("Rig","ARMATURE");mod.object=arm
pose=arm.pose.bones["NeutralBend"];pose.rotation_mode="XYZ"
for frame,angle in ((1,0),(16,.4),(31,0)):
    bpy.context.scene.frame_set(frame);pose.rotation_euler.x=angle;pose.keyframe_insert(data_path="rotation_euler",frame=frame)
receipt=blender_vat.export(obj,out,1,31,30,1200)
assert receipt["triangles"]==4 and receipt["midpoint_moved_corners"]>=6
assert vat.verify(out)["height"]==30
assert receipt["compaction"]["exact_reconstruction"] and receipt["compaction"]["removed_vertices"]>0
assert receipt["unique_vertices"]<receipt["corner_vertices"]
print("NATIVE_BLENDER_VAT_FIXTURE",json.dumps(receipt),flush=True)
