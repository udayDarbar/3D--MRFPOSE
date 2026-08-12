"""
Machine Learning Lab Room Creator - LSUS
Dr. Subhajit Chakrabarty's Lab
Automates creation of precise room geometry from actual measurements

Usage:
1. Open Blender
2. Go to Scripting tab
3. Paste this script
4. Run script (Alt+P)
"""

import bpy
import math

# ============================================================================
# CONFIGURATION - ACTUAL LAB MEASUREMENTS
# ============================================================================

ROOM_CONFIG = {
    "length": 4.97,        # meters (X-axis) - East-West
    "width": 3.657,        # meters (Y-axis) - North-South
    "height": 2.8,         # meters (Z-axis) - floor to ceiling
    "wall_thickness": 0.15 # meters (15cm - drywall with 2x4 studs)
}

# Material properties for RF simulation
MATERIALS = {
    "walls": {
        "type": "drywall",
        "rf_permittivity": 3.5,
        "rf_conductivity": 0.005,
        "color": (0.95, 0.94, 0.92, 1.0)  # Off-white/beige (from photos)
    },
    "floor": {
        "type": "carpet_on_concrete",
        "rf_permittivity": 4.5,  # Concrete base with thin carpet
        "rf_conductivity": 0.03,
        "color": (0.45, 0.45, 0.50, 1.0)   # Gray carpet (from photos)
    },
    "ceiling": {
        "type": "drywall",
        "rf_permittivity": 3.5,
        "rf_conductivity": 0.005,
        "color": (0.98, 0.98, 0.98, 1.0) # White ceiling
    }
}

# Door definition (from photos - wood door with "Machine Learning Lab" sign)
DOOR = {
    "wall": "south",       # Door appears to be on south wall from photos
    "x_offset": 0.9,       # meters from left corner (estimated from photos)
    "width": 0.91,         # meters (standard 36" door)
    "height": 2.03,        # meters (standard 80" door)
    "material": "wood",
    "rf_permittivity": 2.5,
    "rf_conductivity": 0.005
}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def clear_scene():
    """Delete all objects in scene"""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    print("Scene cleared")

def set_metric_units():
    """Set scene to metric units"""
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.length_unit = 'METERS'
    bpy.context.scene.unit_settings.scale_length = 1.0
    print("Units set to metric")

def add_custom_properties(obj, properties):
    """Add RF material properties to object"""
    for key, value in properties.items():
        obj[key] = value
    print(f"Added custom properties to {obj.name}")

def create_material(name, color):
    """Create and assign a material with color"""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    
    # Set base color
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = color
    
    return mat

# ============================================================================
# ROOM GEOMETRY CREATION
# ============================================================================

def create_floor(config, material_props):
    """Create floor plane with exact dimensions"""
    bpy.ops.mesh.primitive_plane_add(
        size=1,
        location=(0, 0, 0)
    )
    
    floor = bpy.context.active_object
    floor.name = "Floor"
    
    # Set exact dimensions
    floor.dimensions = (config["length"], config["width"], 0)
    
    # Add material properties
    add_custom_properties(floor, {
        "rf_permittivity": material_props["rf_permittivity"],
        "rf_conductivity": material_props["rf_conductivity"],
        "material_type": material_props["type"],
        "rf_thickness": 0.20  # Concrete slab + carpet
    })
    
    # Create and assign material
    mat = create_material("Floor_Material", material_props["color"])
    floor.data.materials.append(mat)
    
    print(f"Floor created: {config['length']}m × {config['width']}m")
    return floor

def create_wall_with_thickness(name, length, height, thickness, position, rotation, material_props):
    """Create a wall with proper thickness using solidify"""
    bpy.ops.mesh.primitive_cube_add(
        size=1,
        location=position,
        rotation=rotation
    )
    
    wall = bpy.context.active_object
    wall.name = name
    
    # Set exact dimensions (length x thickness x height)
    wall.dimensions = (length, thickness, height)
    
    # Add material properties
    add_custom_properties(wall, {
        "rf_permittivity": material_props["rf_permittivity"],
        "rf_conductivity": material_props["rf_conductivity"],
        "material_type": material_props["type"],
        "rf_thickness": thickness
    })
    
    # Create and assign material
    mat = create_material(f"{name}_Material", material_props["color"])
    wall.data.materials.append(mat)
    
    print(f"{name} created: {length}m × {height}m × {thickness}m thick")
    return wall

def create_walls(config, material_props):
    """Create all four walls with proper thickness"""
    length = config["length"]
    width = config["width"]
    height = config["height"]
    thickness = config["wall_thickness"]
    
    half_length = length / 2
    half_width = width / 2
    half_height = height / 2
    half_thickness = thickness / 2
    
    walls = []
    
    # North wall (along X-axis, at +Y) - Has whiteboard and TV
    wall = create_wall_with_thickness(
        "Wall_North",
        length, height, thickness,
        position=(0, half_width + half_thickness, half_height),
        rotation=(0, 0, 0),
        material_props=material_props
    )
    walls.append(wall)
    
    # South wall (along X-axis, at -Y) - Has door
    wall = create_wall_with_thickness(
        "Wall_South",
        length, height, thickness,
        position=(0, -half_width - half_thickness, half_height),
        rotation=(0, 0, 0),
        material_props=material_props
    )
    walls.append(wall)
    
    # East wall (along Y-axis, at +X) - Has posters
    wall = create_wall_with_thickness(
        "Wall_East",
        width, height, thickness,
        position=(half_length + half_thickness, 0, half_height),
        rotation=(0, 0, math.radians(90)),
        material_props=material_props
    )
    walls.append(wall)
    
    # West wall (along Y-axis, at -X)
    wall = create_wall_with_thickness(
        "Wall_West",
        width, height, thickness,
        position=(-half_length - half_thickness, 0, half_height),
        rotation=(0, 0, math.radians(90)),
        material_props=material_props
    )
    walls.append(wall)
    
    return walls

def create_ceiling(config, material_props):
    """Create ceiling plane"""
    bpy.ops.mesh.primitive_plane_add(
        size=1,
        location=(0, 0, config["height"])
    )
    
    ceiling = bpy.context.active_object
    ceiling.name = "Ceiling"
    
    # Set exact dimensions
    ceiling.dimensions = (config["length"], config["width"], 0)
    
    # Add material properties
    add_custom_properties(ceiling, {
        "rf_permittivity": material_props["rf_permittivity"],
        "rf_conductivity": material_props["rf_conductivity"],
        "material_type": material_props["type"],
        "rf_thickness": 0.12
    })
    
    # Create and assign material
    mat = create_material("Ceiling_Material", material_props["color"])
    ceiling.data.materials.append(mat)
    
    print(f"Ceiling created at height: {config['height']}m")
    return ceiling

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def create_room():
    """Main function to create complete ML Lab room"""
    print("=" * 60)
    print("Creating Machine Learning Lab - LSUS")
    print("Dr. Subhajit Chakrabarty's Lab")
    print("=" * 60)
    
    # Setup
    clear_scene()
    set_metric_units()
    
    # Create geometry
    floor = create_floor(ROOM_CONFIG, MATERIALS["floor"])
    walls = create_walls(ROOM_CONFIG, MATERIALS["walls"])
    ceiling = create_ceiling(ROOM_CONFIG, MATERIALS["ceiling"])
    
    # Create parent object for organization
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
    room_parent = bpy.context.active_object
    room_parent.name = "ML_Lab_Complete"
    
    # Parent all objects
    all_objects = [floor, ceiling] + walls
    for obj in all_objects:
        obj.select_set(True)
    room_parent.select_set(True)
    bpy.context.view_layer.objects.active = room_parent
    bpy.ops.object.parent_set(type='OBJECT', keep_transform=True)
    
    print("=" * 60)
    print("ML Lab room creation complete!")
    print(f"Dimensions: {ROOM_CONFIG['length']}m × {ROOM_CONFIG['width']}m × {ROOM_CONFIG['height']}m")
    print(f"Wall thickness: {ROOM_CONFIG['wall_thickness']}m")
    print("Next steps:")
    print("1. Run ml_lab_furniture.py to add all furniture")
    print("2. Verify RF properties in Object Properties panel")
    print("3. Export as FBX with Custom Properties enabled")
    print("=" * 60)

# Run the script
if __name__ == "__main__":
    create_room()