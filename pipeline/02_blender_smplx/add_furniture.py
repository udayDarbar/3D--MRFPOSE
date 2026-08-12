"""
Machine Learning Lab Furniture - LSUS
Dr. Subhajit Chakrabarty's Lab
All furniture and equipment from actual lab photos

Usage:
1. Run ml_lab_room.py first
2. Run this script (Alt+P in Blender)
"""

import bpy
import math

# ============================================================================
# FURNITURE DEFINITIONS - FROM LAB PHOTOS
# ============================================================================

FURNITURE = [
    # ========== DESKS/TABLES ==========
    
    # Main long white/gray table (center of room, from photos 4 & 5)
    {
        "type": "desk",
        "name": "Main_Lab_Table",
        "position": (0.5, 0.2, 0.375),  # Center-ish of room
        "dimensions": (2.8, 0.75, 0.75),  # Long table, ~9 feet
        "material": "plastic_metal",
        "rf_permittivity": 3.2,
        "rf_conductivity": 0.02,
        "color": (0.85, 0.85, 0.85, 1.0)  # Light gray/white
    },
    
    # Wooden corner desk with 3 monitors (from photos 2 & 6)
    {
        "type": "desk",
        "name": "Corner_Desk_Wood",
        "position": (-1.8, -1.3, 0.37),  # Near south-west corner
        "dimensions": (1.4, 0.75, 0.74),  # Corner style desk
        "material": "wood",
        "rf_permittivity": 2.5,
        "rf_conductivity": 0.005,
        "color": (0.55, 0.35, 0.20, 1.0)  # Brown wood
    },
    
    # Small desk near door (from photo 2)
    {
        "type": "desk",
        "name": "Desk_Near_Door",
        "position": (-0.9, -1.3, 0.37),  # Near door
        "dimensions": (1.2, 0.60, 0.74),
        "material": "wood",
        "rf_permittivity": 2.5,
        "rf_conductivity": 0.005,
        "color": (0.55, 0.35, 0.20, 1.0)  # Brown wood
    },
    
    # ========== OFFICE CHAIRS ==========
    
    {
        "type": "chair",
        "name": "Office_Chair_01",
        "position": (0.5, -0.3, 0.45),
        "dimensions": (0.60, 0.60, 1.0),
        "material": "fabric",
        "rf_permittivity": 1.8,
        "rf_conductivity": 0.002,
        "color": (0.15, 0.15, 0.15, 1.0)  # Black mesh chair
    },
    
    {
        "type": "chair",
        "name": "Office_Chair_02",
        "position": (-1.8, -0.8, 0.45),
        "dimensions": (0.60, 0.60, 1.0),
        "material": "fabric",
        "rf_permittivity": 1.8,
        "rf_conductivity": 0.002,
        "color": (0.15, 0.15, 0.15, 1.0)
    },
    
    {
        "type": "chair",
        "name": "Office_Chair_03",
        "position": (-0.9, -0.8, 0.45),
        "dimensions": (0.60, 0.60, 1.0),
        "material": "fabric",
        "rf_permittivity": 1.8,
        "rf_conductivity": 0.002,
        "color": (0.15, 0.15, 0.15, 1.0)
    },
    
    # ========== MONITORS (Multiple Dell and other monitors) ==========
    
    # Main table monitors (left to right in photo 4)
    {
        "type": "monitor",
        "name": "Monitor_Main_01",
        "position": (-0.4, 0.45, 1.12),
        "dimensions": (0.05, 0.55, 0.35),  # ~24" monitor
        "material": "plastic_metal",
        "rf_permittivity": 3.5,
        "rf_conductivity": 0.1,
        "color": (0.1, 0.1, 0.1, 1.0),
        "has_metal": True
    },
    
    {
        "type": "monitor",
        "name": "Monitor_Main_02",
        "position": (0.4, 0.45, 1.12),
        "dimensions": (0.05, 0.50, 0.32),  # ~22" monitor
        "material": "plastic_metal",
        "rf_permittivity": 3.5,
        "rf_conductivity": 0.1,
        "color": (0.1, 0.1, 0.1, 1.0),
        "has_metal": True
    },
    
    {
        "type": "monitor",
        "name": "Monitor_Main_03",
        "position": (1.1, 0.45, 1.12),
        "dimensions": (0.05, 0.55, 0.35),  # ~24" monitor
        "material": "plastic_metal",
        "rf_permittivity": 3.5,
        "rf_conductivity": 0.1,
        "color": (0.1, 0.1, 0.1, 1.0),
        "has_metal": True
    },
    
    # Corner desk monitors (3 Dell monitors from photo 2 & 6)
    {
        "type": "monitor",
        "name": "Dell_Monitor_01",
        "position": (-1.9, -1.05, 1.12),
        "dimensions": (0.05, 0.50, 0.32),  # Dell ~22"
        "material": "plastic_metal",
        "rf_permittivity": 3.5,
        "rf_conductivity": 0.1,
        "color": (0.1, 0.1, 0.1, 1.0),
        "has_metal": True
    },
    
    {
        "type": "monitor",
        "name": "Dell_Monitor_02",
        "position": (-1.5, -1.05, 1.12),
        "dimensions": (0.05, 0.50, 0.32),
        "material": "plastic_metal",
        "rf_permittivity": 3.5,
        "rf_conductivity": 0.1,
        "color": (0.1, 0.1, 0.1, 1.0),
        "has_metal": True
    },
    
    {
        "type": "monitor",
        "name": "Dell_Monitor_03",
        "position": (-2.15, -0.85, 1.12),
        "dimensions": (0.05, 0.50, 0.32),
        "material": "plastic_metal",
        "rf_permittivity": 3.5,
        "rf_conductivity": 0.1,
        "color": (0.1, 0.1, 0.1, 1.0),
        "has_metal": True
    },
    
    # Desk near door monitors (2 monitors from photo 2)
    {
        "type": "monitor",
        "name": "Monitor_Door_01",
        "position": (-1.1, -1.05, 1.12),
        "dimensions": (0.05, 0.50, 0.32),
        "material": "plastic_metal",
        "rf_permittivity": 3.5,
        "rf_conductivity": 0.1,
        "color": (0.1, 0.1, 0.1, 1.0),
        "has_metal": True
    },
    
    {
        "type": "monitor",
        "name": "Monitor_Door_02",
        "position": (-0.7, -1.05, 1.12),
        "dimensions": (0.05, 0.50, 0.32),
        "material": "plastic_metal",
        "rf_permittivity": 3.5,
        "rf_conductivity": 0.1,
        "color": (0.1, 0.1, 0.1, 1.0),
        "has_metal": True
    },
    
    # ========== WALL-MOUNTED EQUIPMENT ==========
    
    # Wall-mounted TV (Toshiba, from photo 1)
    {
        "type": "tv",
        "name": "Wall_TV_Toshiba",
        "position": (1.2, 1.75, 1.6),  # High on north wall
        "dimensions": (0.08, 1.1, 0.65),  # ~50" TV
        "material": "plastic_metal",
        "rf_permittivity": 3.5,
        "rf_conductivity": 0.2,  # Higher due to electronics
        "color": (0.05, 0.05, 0.05, 1.0),  # Black
        "has_metal": True
    },
    
    # Large whiteboard (from photo 3)
    {
        "type": "whiteboard",
        "name": "Whiteboard_Main",
        "position": (-0.5, 1.75, 1.4),  # On north wall, centered-ish
        "dimensions": (2.4, 0.02, 1.2),  # Large whiteboard
        "material": "plastic_metal",
        "rf_permittivity": 3.0,
        "rf_conductivity": 0.5,  # Metal backing
        "color": (1.0, 1.0, 1.0, 1.0),  # White surface
        "rotation": (0, 0, 0)
    },
    
    # ========== FILING CABINET ==========
    
    {
        "type": "filing_cabinet",
        "name": "File_Cabinet_4Drawer",
        "position": (2.2, 1.4, 0.66),  # Near north wall, visible through door in photo 1
        "dimensions": (0.46, 0.65, 1.32),  # Standard 4-drawer cabinet
        "material": "metal",
        "rf_permittivity": 1.0,
        "rf_conductivity": 1000000,  # Steel
        "color": (0.75, 0.72, 0.65, 1.0)  # Beige/tan metal
    },
    
    # ========== PRINTER/SCANNER EQUIPMENT ==========
    
    # Printer/Scanner (from photos 4 & 5 - on equipment rack)
    {
        "type": "printer",
        "name": "Printer_Scanner",
        "position": (2.0, 0.8, 0.85),  # On rack/shelf
        "dimensions": (0.50, 0.45, 0.40),
        "material": "plastic",
        "rf_permittivity": 3.0,
        "rf_conductivity": 0.01,
        "color": (0.1, 0.1, 0.1, 1.0)  # Black printer
    },
    
    # Equipment rack (supporting printer)
    {
        "type": "equipment_rack",
        "name": "Equipment_Rack",
        "position": (2.0, 0.8, 0.5),
        "dimensions": (0.60, 0.50, 1.0),  # Rack structure
        "material": "metal",
        "rf_permittivity": 1.0,
        "rf_conductivity": 100000,
        "color": (0.2, 0.2, 0.2, 1.0)  # Dark gray metal
    },
    
    # ========== WALL DECORATIONS (Important for RF!) ==========
    
    # Research poster 1 (LSUS poster on wall in photo 4)
    {
        "type": "poster",
        "name": "Research_Poster_01",
        "position": (0.3, 1.75, 1.5),  # On north wall
        "dimensions": (0.91, 0.01, 1.22),  # Standard research poster size
        "material": "paper",
        "rf_permittivity": 2.0,
        "rf_conductivity": 0.0001,
        "color": (0.9, 0.9, 0.9, 1.0)  # Light colored poster
    },
    
    # Research poster 2 (on east wall in photos 4 & 5)
    {
        "type": "poster",
        "name": "Research_Poster_02",
        "position": (2.4, 0.3, 1.5),  # On east wall
        "dimensions": (0.01, 0.91, 1.22),
        "material": "paper",
        "rf_permittivity": 2.0,
        "rf_conductivity": 0.0001,
        "color": (0.9, 0.9, 0.9, 1.0)
    },
    
    # Cork board (from photos 5 & 6)
    {
        "type": "cork_board",
        "name": "Cork_Board",
        "position": (2.4, -0.8, 1.5),  # On east wall
        "dimensions": (0.02, 0.60, 0.45),
        "material": "wood",  # Cork is similar RF properties to wood
        "rf_permittivity": 2.0,
        "rf_conductivity": 0.001,
        "color": (0.70, 0.55, 0.35, 1.0)  # Cork brown
    },
    
    # ========== LAPTOP (on corner desk from photo 6) ==========
    
    {
        "type": "laptop",
        "name": "Laptop_01",
        "position": (-1.6, -0.85, 0.77),  # On corner desk
        "dimensions": (0.35, 0.25, 0.02),  # Closed/open laptop
        "material": "plastic_metal",
        "rf_permittivity": 3.5,
        "rf_conductivity": 0.05,
        "color": (0.15, 0.15, 0.15, 1.0),
        "has_metal": True
    }
]

# RF Material database
RF_MATERIALS = {
    "wood": {"εr": 2.5, "σ": 0.005},
    "plastic": {"εr": 3.0, "σ": 0.01},
    "plastic_metal": {"εr": 3.5, "σ": 0.1},
    "metal": {"εr": 1.0, "σ": 1e6},
    "glass": {"εr": 6.5, "σ": 0.00001},
    "fabric": {"εr": 1.5, "σ": 0.0001},
    "paper": {"εr": 2.0, "σ": 0.0001}
}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def add_custom_properties(obj, properties):
    """Add RF material properties to object"""
    for key, value in properties.items():
        obj[key] = value

def create_material(name, color):
    """Create and assign a material with color"""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = color
    
    return mat

def create_furniture_piece(furniture_def):
    """Create a single piece of furniture"""
    # Create cube primitive
    bpy.ops.mesh.primitive_cube_add(
        size=1,
        location=furniture_def["position"]
    )
    
    obj = bpy.context.active_object
    obj.name = furniture_def["name"]
    
    # Set dimensions
    obj.dimensions = furniture_def["dimensions"]
    
    # Apply rotation if specified
    if "rotation" in furniture_def:
        obj.rotation_euler = furniture_def["rotation"]
    
    # Add RF properties
    rf_props = {
        "rf_permittivity": furniture_def["rf_permittivity"],
        "rf_conductivity": furniture_def["rf_conductivity"],
        "material_type": furniture_def["material"],
        "object_type": furniture_def["type"]
    }
    
    # Add special flags
    if furniture_def.get("has_metal", False):
        rf_props["has_metal_components"] = True
    
    add_custom_properties(obj, rf_props)
    
    # Create and assign material
    mat = create_material(f"{furniture_def['name']}_Material", furniture_def["color"])
    obj.data.materials.append(mat)
    
    print(f"Created: {furniture_def['name']} at {furniture_def['position']}")
    
    return obj

# ============================================================================
# MAIN EXECUTION
# ============================================================================

def add_all_furniture():
    """Add all furniture pieces to ML Lab scene"""
    print("=" * 60)
    print("Adding Furniture to Machine Learning Lab")
    print("=" * 60)
    
    furniture_objects = []
    
    # Create each piece of furniture
    for furniture_def in FURNITURE:
        obj = create_furniture_piece(furniture_def)
        furniture_objects.append(obj)
    
    # Create parent empty for organization
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0))
    furniture_parent = bpy.context.active_object
    furniture_parent.name = "ML_Lab_Furniture"
    
    # Parent all furniture
    for obj in furniture_objects:
        obj.select_set(True)
    furniture_parent.select_set(True)
    bpy.context.view_layer.objects.active = furniture_parent
    bpy.ops.object.parent_set(type='OBJECT', keep_transform=True)
    
    print("=" * 60)
    print(f"Added {len(furniture_objects)} furniture pieces")
    print("\nFurniture inventory:")
    furniture_types = {}
    for f in FURNITURE:
        ftype = f["type"]
        furniture_types[ftype] = furniture_types.get(ftype, 0) + 1
    
    for ftype, count in sorted(furniture_types.items()):
        print(f"  - {count}× {ftype}")
    
    print("=" * 60)
    print("Next: Verify RF properties and export to Unity (FBX)")
    print("Ensure 'Custom Properties' is enabled in FBX export!")

# Run the script
if __name__ == "__main__":
    add_all_furniture()