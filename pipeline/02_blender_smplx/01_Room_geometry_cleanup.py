import bpy, bmesh

MERGE_THRESHOLD = 0.0001

def clean_mesh(obj):
    print(f"\n Cleaning: {obj.name}")
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bm = bmesh.from_edit_mesh(obj.data)

    before = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=MERGE_THRESHOLD)
    print(f"  Merged {before - len(bm.verts)} duplicate verts")

    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    print(f"  Removed {len(loose)} loose verts")

    zero_area = [f for f in bm.faces if f.calc_area() < 1e-8]
    if zero_area:
        bmesh.ops.delete(bm, geom=zero_area, context='FACES')
        print(f"  Removed {len(zero_area)} zero-area faces")

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    print(f"  Normals recalculated")

    bmesh.update_edit_mesh(obj.data)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.transform_apply(scale=True, rotation=True, location=False)
    print(f"  Scale and rotation applied")

for obj in bpy.context.scene.objects:
    if obj.type == 'MESH':
        clean_mesh(obj)

print("\n Script 1 complete.")