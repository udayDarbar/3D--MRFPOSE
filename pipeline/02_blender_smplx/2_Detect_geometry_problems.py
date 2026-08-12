import bpy, bmesh

print("\n Scanning for geometry problems...\n")

for obj in bpy.context.scene.objects:
    if obj.type != 'MESH':
        continue

    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bm = bmesh.from_edit_mesh(obj.data)

    non_manifold_edges = [e for e in bm.edges if not e.is_manifold]
    non_manifold_verts = [v for v in bm.verts if not v.is_manifold]
    zero_area          = [f for f in bm.faces if f.calc_area() < 1e-8]
    inward_faces       = [f for f in bm.faces
                          if f.normal.dot(f.calc_center_median()) < 0]

    print(f"Object: {obj.name}")
    print(f"  Non-manifold edges : {len(non_manifold_edges)}")
    print(f"  Non-manifold verts : {len(non_manifold_verts)}")
    print(f"  Zero-area faces    : {len(zero_area)}")
    print(f"  Possibly inward    : {len(inward_faces)}")

    if zero_area:
        bmesh.ops.delete(bm, geom=zero_area, context='FACES')
        bmesh.update_edit_mesh(obj.data)
        print(f"  Zero-area faces removed")

    bpy.ops.object.mode_set(mode='OBJECT')

print("\n Script 2 complete. Fix any objects showing high non-manifold counts.")