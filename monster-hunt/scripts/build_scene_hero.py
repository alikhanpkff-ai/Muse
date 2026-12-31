"""
Monster Hunt — original dark-fantasy cinematic, 15s @ 24fps (360 frames).
Hero hunter + dragon (real Sketchfab CC BY models), Poly Haven CC0 environment assets when
present (assets/downloads/), cinematic lighting/fog/DOF/motion blur.
Run: blender -b --factory-startup --python build_scene.py [--python render_chunk.py]
Env: RES_X, RES_Y, SAMPLES, SAVE_BLEND=1
"""
import bpy, bmesh, math, os, random
from mathutils import Vector, Euler

random.seed(42)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DL = os.path.join(ROOT, "assets", "downloads")

# ---------- reset ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 360
scene.render.fps = 24
scene.render.resolution_x = int(os.environ.get("RES_X", "1280"))
scene.render.resolution_y = int(os.environ.get("RES_Y", "720"))
scene.render.resolution_percentage = 100
scene.render.engine = "CYCLES"
cy = scene.cycles
cy.device = "CPU"
cy.samples = int(os.environ.get("SAMPLES", "64"))
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.07
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 4
cy.diffuse_bounces = 2
cy.glossy_bounces = 2
cy.volume_bounces = 0
cy.volume_step_rate = 3.0
cy.transparent_max_bounces = 4
cy.use_motion_blur = True
scene.render.motion_blur_shutter = 0.5
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 1.0
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = os.path.join(ROOT, "frames", "frame_")
scene.render.use_persistent_data = True

def find_asset(*parts):
    p = os.path.join(DL, *parts)
    return p if os.path.exists(p) else None

# ---------- materials ----------
def principled(name, color, rough=0.7, metal=0.0, emission=None, e_strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1)
        bsdf.inputs["Emission Strength"].default_value = e_strength
    return m

def textured_mat(name, color_a, color_b, rough=0.8, metal=0.0, scale=6.0,
                 bump=0.35, voronoi=0.0, tex_diff=None, tex_nor=None, tex_rough=None, uv_scale=1.0):
    """Procedural noise/voronoi PBR, optionally blended with a CC0 texture set."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt, links = m.node_tree, m.node_tree.links
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    links.new(tex.outputs["Object"], mapping.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 6
    noise.inputs["Roughness"].default_value = 0.75
    links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*color_a, 1)
    ramp.color_ramp.elements[1].color = (*color_b, 1)
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    if tex_diff and os.path.exists(tex_diff):
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(tex_diff)
        img.extension = "REPEAT"
        links.new(tex.outputs["UV"], img.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs["Fac"].default_value = 0.85
        links.new(ramp.outputs["Color"], mix.inputs[1])
        links.new(img.outputs["Color"], mix.inputs[2])
        links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump_node = nt.nodes.new("ShaderNodeBump")
    bump_node.inputs["Strength"].default_value = bump
    bump_node.inputs["Distance"].default_value = 0.25
    if voronoi > 0:
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = voronoi
        links.new(mapping.outputs["Vector"], vor.inputs["Vector"])
        links.new(vor.outputs["Distance"], bump_node.inputs["Height"])
    elif tex_nor and os.path.exists(tex_nor):
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(tex_nor)
        img.image.colorspace_settings.name = "Non-Color"
        img.extension = "REPEAT"
        links.new(tex.outputs["UV"], img.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 1.0
        links.new(img.outputs["Color"], nmap.inputs["Color"])
        links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        links.new(noise.outputs["Fac"], bump_node.inputs["Height"])
    else:
        links.new(noise.outputs["Fac"], bump_node.inputs["Height"])
    if not (tex_nor and os.path.exists(tex_nor) and voronoi == 0):
        links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])
    if tex_rough and os.path.exists(tex_rough):
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(tex_rough)
        img.image.colorspace_settings.name = "Non-Color"
        img.extension = "REPEAT"
        links.new(tex.outputs["UV"], img.inputs["Vector"])
        links.new(img.outputs["Color"], bsdf.inputs["Roughness"])
    return m

ground_diff = find_asset("polyhaven", "forest_ground_04", "forest_ground_04_diff_2k.jpg")
ground_nor = find_asset("polyhaven", "forest_ground_04", "forest_ground_04_nor_gl_2k.jpg")
ground_rough = find_asset("polyhaven", "forest_ground_04", "forest_ground_04_rough_2k.jpg")
bark_diff = find_asset("polyhaven", "pine_bark", "pine_bark_diff_2k.jpg")
bark_nor = find_asset("polyhaven", "pine_bark", "pine_bark_nor_gl_2k.jpg")

MAT = {
    "ground": textured_mat("Ground", (0.07, 0.06, 0.04), (0.20, 0.17, 0.11), 0.95, scale=3,
                           bump=0.5, tex_diff=ground_diff, tex_nor=ground_nor, tex_rough=ground_rough, uv_scale=0.35),
    "bark": textured_mat("Bark", (0.04, 0.03, 0.025), (0.13, 0.10, 0.07), 0.95, scale=9,
                         bump=0.7, tex_diff=bark_diff, tex_nor=bark_nor, uv_scale=0.6),
    "canopy": textured_mat("Canopy", (0.006, 0.018, 0.012), (0.022, 0.05, 0.032), 0.95, scale=14, bump=0.6),
    "rock": textured_mat("Rock", (0.05, 0.055, 0.06), (0.16, 0.17, 0.18), 0.9, scale=5, bump=0.6),
    "scales": textured_mat("MonsterScales", (0.018, 0.035, 0.03), (0.06, 0.095, 0.08), 0.52, scale=3,
                           bump=0.18, voronoi=22.0),
    "hide": textured_mat("MonsterHide", (0.025, 0.022, 0.02), (0.07, 0.06, 0.05), 0.8, scale=7, bump=0.5),
    "belly": textured_mat("MonsterBelly", (0.16, 0.13, 0.09), (0.30, 0.25, 0.18), 0.7, scale=8, bump=0.4, voronoi=10.0),
    "bone": textured_mat("Bone", (0.22, 0.19, 0.14), (0.38, 0.34, 0.27), 0.6, scale=5, bump=0.25),
    "steel": textured_mat("Steel", (0.16, 0.17, 0.20), (0.42, 0.45, 0.50), 0.35, metal=0.9, scale=10, bump=0.2),
    "darksteel": textured_mat("DarkSteel", (0.03, 0.035, 0.045), (0.12, 0.13, 0.16), 0.45, metal=0.85, scale=10, bump=0.25),
    "leather": textured_mat("Leather", (0.05, 0.03, 0.02), (0.13, 0.08, 0.05), 0.85, scale=12, bump=0.35),
    "cloak": textured_mat("Cloak", (0.02, 0.015, 0.03), (0.06, 0.04, 0.09), 0.95, scale=8, bump=0.3),
    "gold": principled("GoldTrim", (0.45, 0.30, 0.08), 0.35, 0.95),
    "eye": principled("MonsterEye", (0.2, 0.02, 0.0), 0.25, 0, emission=(1.0, 0.25, 0.02), e_strength=6.0),
    "rune": principled("RuneGlow", (0.0, 0.1, 0.15), 0.3, 0, emission=(0.1, 0.7, 1.0), e_strength=2.2),
    "lantern": principled("LanternGlass", (0.4, 0.2, 0.05), 0.4, 0, emission=(1.0, 0.55, 0.15), e_strength=8.0),
    "mouth": principled("Mouth", (0.08, 0.01, 0.015), 0.45),
    "tongue": textured_mat("Tongue", (0.12, 0.02, 0.03), (0.28, 0.06, 0.08), 0.35, scale=6, bump=0.2),
}

# ---------- geometry helpers ----------
def finish(obj, mat=None, parent=None, smooth=True, subdiv=0, bevel=0.0):
    if mat:
        obj.data.materials.append(mat)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if subdiv:
        mod = obj.modifiers.new("Subdiv", "SUBSURF")
        mod.levels = subdiv
        mod.render_levels = subdiv
    if bevel:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    if parent:
        obj.parent = parent
    return obj

def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    scene.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    return o

def ellipsoid(name, loc, scale, mat, parent=None, subdiv=1, rot=(0, 0, 0), noise_amp=0.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if noise_amp:
        tex = bpy.data.textures.new(name + "Noise", "CLOUDS")
        tex.noise_scale = 0.55
        mod = o.modifiers.new("Displace", "DISPLACE")
        mod.texture = tex
        mod.strength = noise_amp
        mod.mid_level = 0.5
    return finish(o, mat, parent, subdiv=subdiv)

def capsule(name, p1, p2, radius, mat, parent=None, taper=1.0):
    p1, p2 = Vector(p1), Vector(p2)
    mid, d = (p1 + p2) / 2, p2 - p1
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=radius, radius2=radius * taper,
                                    depth=d.length, location=mid)
    o = bpy.context.active_object
    o.name = name
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return finish(o, mat, parent, subdiv=0)

def cone(name, loc, radius, depth, mat, parent=None, rot=(0, 0, 0), bend=0.0):
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=radius, radius2=0.0, depth=depth, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = rot
    if bend:
        mod = o.modifiers.new("Bend", "SIMPLE_DEFORM")
        mod.deform_method = "BEND"
        mod.angle = bend
    return finish(o, mat, parent, subdiv=0)

def box(name, loc, scale, mat, parent=None, rot=(0, 0, 0), bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, mat, parent, smooth=False, bevel=bevel)

def lathe(name, profile, mat, parent=None, scale_xy=(1, 1), segments=28):
    """Profile: list of (radius, z). Revolve around Z."""
    verts, faces = [], []
    for r, z in profile:
        for i in range(segments):
            a = 2 * math.pi * i / segments
            verts.append((r * math.cos(a) * scale_xy[0], r * math.sin(a) * scale_xy[1], z))
    for j in range(len(profile) - 1):
        for i in range(segments):
            a = j * segments + i
            b = j * segments + (i + 1) % segments
            faces.append((a, b, b + segments, a + segments))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    o = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(o)
    return finish(o, mat, parent, subdiv=1)

def key(obj, frame, loc=None, rot=None, scale=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert("location", frame=frame)
    if rot is not None:
        obj.rotation_euler = rot
        obj.keyframe_insert("rotation_euler", frame=frame)
    if scale is not None:
        obj.scale = scale
        obj.keyframe_insert("scale", frame=frame)

D = math.radians

# ---------- world / atmosphere ----------
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
bg = wn["Background"]
bg.inputs[0].default_value = (0.012, 0.025, 0.05, 1)
bg.inputs[1].default_value = 0.9
hdri = find_asset("polyhaven", "dark_autumn_forest_2k.hdr")
if hdri:
    env = wn.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(hdri)
    mix = wn.new("ShaderNodeMixRGB")
    mix.blend_type = "MIX"
    mix.inputs["Fac"].default_value = 0.35
    world.node_tree.links.new(env.outputs["Color"], mix.inputs[2])
    mix.inputs[1].default_value = (0.012, 0.025, 0.05, 1)
    world.node_tree.links.new(mix.outputs["Color"], bg.inputs[0])

# fog volume
bpy.ops.mesh.primitive_cube_add(location=(0, 6, 4))
fog = bpy.context.active_object
fog.name = "FogVolume"
fog.scale = (26, 30, 5)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
fm = bpy.data.materials.new("Fog")
fm.use_nodes = True
out = fm.node_tree.nodes["Material Output"]
vol = fm.node_tree.nodes.new("ShaderNodeVolumePrincipled")
vol.inputs["Density"].default_value = 0.0075
vol.inputs["Color"].default_value = (0.45, 0.58, 0.75, 1)
vol.inputs["Anisotropy"].default_value = 0.55
fm.node_tree.links.new(vol.outputs["Volume"], out.inputs["Volume"])
# remove surface
bsdf = fm.node_tree.nodes.get("Principled BSDF")
if bsdf:
    fm.node_tree.nodes.remove(bsdf)
fog.data.materials.append(fm)

# ---------- ground ----------
bpy.ops.mesh.primitive_plane_add(size=70, location=(0, 6, 0))
ground = bpy.context.active_object
ground.name = "Ground"
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.subdivide(number_cuts=48)
bpy.ops.object.mode_set(mode="OBJECT")
tex = bpy.data.textures.new("GroundNoise", "CLOUDS")
tex.noise_scale = 2.2
mod = ground.modifiers.new("Displace", "DISPLACE")
mod.texture = tex
mod.strength = 0.55
mod.mid_level = 0.62
# flatten the clearing where action happens via vertex weights would be complex;
# mid_level keeps centre near 0 on average; actors stand at z offsets tuned visually.
finish(ground, MAT["ground"])
# UV scale for ground texture tiling
for loop in ground.data.uv_layers.active.data:
    loop.uv = (loop.uv[0] * 14, loop.uv[1] * 14)

# ---------- forest ----------
def make_tree(x, y, s, lean):
    root = empty("Tree", (x, y, -0.2))
    root.rotation_euler = (lean, random.uniform(-0.03, 0.03), random.uniform(0, 6.28))
    root.scale = (s, s, s)
    capsule("Trunk", (0, 0, 0), (0.25, 0, 5.2), 0.34, MAT["bark"], root, taper=0.45)
    for i in range(3):
        a = random.uniform(0, 6.28)
        h = random.uniform(2.6, 4.6)
        capsule("Branch", (0.1, 0, h),
                (math.cos(a) * random.uniform(1.2, 2.2), math.sin(a) * random.uniform(1.2, 2.2), h + random.uniform(0.7, 1.4)),
                0.13, MAT["bark"], root, taper=0.35)
    for i in range(2):
        ellipsoid("Canopy", (random.uniform(-0.9, 0.9), random.uniform(-0.9, 0.9), 5.4 + i * 0.95),
                  (2.3 - i * 0.5, 2.3 - i * 0.5, 1.05), MAT["canopy"], root, subdiv=1, noise_amp=0.55)
    return root

tree_positions = []
for i in range(68):
    while True:
        x, y = random.uniform(-24, 24), random.uniform(-14, 30)
        if math.hypot(x, y - 2) > 7.5:  # keep clearing
            break
    tree_positions.append((x, y))
    make_tree(x, y, random.uniform(0.8, 1.7), random.uniform(-0.05, 0.05))
# hero trees framing the clearing
for x, y, s in [(-7.5, 4, 1.5), (8, 6, 1.4), (-10, -4, 1.3), (10, -3, 1.6), (-6, 11, 1.6), (7, 13, 1.5)]:
    make_tree(x, y, s, random.uniform(-0.04, 0.04))

# a tree that falls during the attack
fall_tree = make_tree(4.6, 2.2, 1.15, 0.0)
key(fall_tree, 1, rot=(0, 0, fall_tree.rotation_euler.z))
key(fall_tree, 168, rot=(0, 0, fall_tree.rotation_euler.z))
key(fall_tree, 205, rot=(0, D(38), fall_tree.rotation_euler.z))
key(fall_tree, 225, rot=(0, D(52), fall_tree.rotation_euler.z))
key(fall_tree, 360, rot=(0, D(52), fall_tree.rotation_euler.z))

# rocks + stumps + grass tufts
for i in range(30):
    x, y = random.uniform(-16, 16), random.uniform(-10, 22)
    s = random.uniform(0.25, 1.1)
    if math.hypot(x, y - 2) < (6.0 if s > 0.65 else 3.2):
        continue
    ellipsoid("Rock", (x, y, s * 0.18), (s, s * random.uniform(0.7, 1), s * 0.6),
              MAT["rock"], subdiv=1, rot=(random.uniform(-0.2,0.2), 0, random.uniform(0, 6.28)), noise_amp=0.34)
for i in range(80):
    x, y = random.uniform(-14, 14), random.uniform(-9, 18)
    cone("GrassTuft", (x, y, 0.11), random.uniform(0.06, 0.12), random.uniform(0.2, 0.38),
         MAT["canopy"], rot=(random.uniform(-0.25, 0.25), random.uniform(-0.25, 0.25), 0))

# imported CC0 models if present (boulder / stump / mossy rock)
for gltf in ["tree_stump_01/tree_stump_01_2k.gltf"]:
    p = find_asset("polyhaven", *gltf.split("/"))
    if p:
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=p)
            for o in set(bpy.data.objects) - before:
                if o.parent is None:
                    o.location = (random.uniform(-7, 7), random.uniform(6, 13), 0)
                    o.rotation_euler.z = random.uniform(0, 6.28)
        except Exception as e:
            print("glTF import failed", p, e)


# === HERO ASSETS (real models, see ASSETS.md) ===
HERO = os.path.join(ROOT, "assets", "hero")

def import_hero(filename, root_name, scale):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERO, filename))
    new = [o for o in bpy.data.objects if o not in before]
    keep = []
    for o in new:
        if o.name == "Icosphere":
            bpy.data.objects.remove(o, do_unlink=True)
        else:
            keep.append(o)
    new = keep
    root = empty(root_name, (0, 0, 0))
    inner = empty(root_name + "Inner", (0, 0, 0), parent=root)
    for o in new:
        if o.parent is None:
            o.parent = inner
    inner.scale = (scale, scale, scale)
    arm = next(o for o in new if o.type == "ARMATURE")
    print(f"HERO {root_name}: {len(new)} objects, armature {arm.name}, {len(arm.data.bones)} bones")
    return root, inner, arm, new

# Knight ~2.95m tall incl. sword plume; scale 0.78 -> ~2.0m hunter. Faces -Y in rest pose.
knight, knight_inner, knight_arm, knight_objs = import_hero(
    "the_forgotten_knight.glb", "Knight", 0.78)
# Dragon ~3.2m long in rest pose; scale 3.1 -> ~10m monster. Head toward -X.
dragon, dragon_inner, dragon_arm, dragon_objs = import_hero(
    "zagmatorah_ancient_dragon.glb", "Dragon", 3.6)
# clear imported action so our keyframes own the rig
if dragon_arm.animation_data:
    dragon_arm.animation_data.action = None

sword_empty = bpy.data.objects.get("sword_82")

def bone_key(arm, name, frame, rot_deg):
    pb = arm.pose.bones.get(name)
    if pb is None:
        print("MISSING BONE", name)
        return
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = Euler((D(rot_deg[0]), D(rot_deg[1]), D(rot_deg[2])))
    pb.keyframe_insert("rotation_euler", frame=frame)

def bone_track(arm, name, keys):
    for frame, rot in keys:
        bone_key(arm, name, frame, rot)


# ---------- optional extra real models (assets/extra/*.glb, if downloaded) ----------
import glob as _glob
_extra_cache = {}
def import_extra(path, name, target_h, loc, rot_z=0.0):
    """Import a GLB once; repeats are linked duplicates (shared mesh/textures)."""
    if path in _extra_cache:
        template, h, zmin = _extra_cache[path]
        mapping = {}
        new = []
        for o in template:
            c = o.copy()  # shares mesh data + materials
            scene.collection.objects.link(c)
            mapping[o] = c
            new.append(c)
        for o, c in mapping.items():
            if o.parent in mapping:
                c.parent = mapping[o.parent]
                c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        roots = [c for o, c in mapping.items() if o.parent not in mapping]
    else:
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=path)
        except Exception as e:
            print("EXTRA import failed", path, e); return None
        new = [o for o in bpy.data.objects if o not in before and o.name != "Icosphere"]
        for o in list(bpy.data.objects):
            if o.name == "Icosphere":
                bpy.data.objects.remove(o, do_unlink=True)
        # drop bundled display ground planes (huge + flat) e.g. dragon skeleton
        bpy.context.view_layer.update()
        for o in list(new):
            if o.type == "MESH":
                bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
                dx = max(v.x for v in bb) - min(v.x for v in bb)
                dy = max(v.y for v in bb) - min(v.y for v in bb)
                dz = max(v.z for v in bb) - min(v.z for v in bb)
                if max(dx, dy) > 50:  # bundled display base (skeleton GLB: 62x62 plane)
                    print("EXTRA drop display plane", o.name, round(dx,1), round(dy,1), round(dz,2))
                    bpy.data.objects.remove(o, do_unlink=True)
                    new.remove(o)
        roots = [o for o in new if o.parent is None]
        bpy.context.view_layer.update()
        mins = [1e9]*3; maxs = [-1e9]*3
        for o in new:
            if o.type == "MESH":
                for c in o.bound_box:
                    w = o.matrix_world @ Vector(c)
                    for i in range(3):
                        mins[i] = min(mins[i], w[i]); maxs[i] = max(maxs[i], w[i])
        h = max(maxs[2] - mins[2], 0.01)
        zmin = mins[2]
        _extra_cache[path] = (list(new), h, zmin)
    root = empty(name, loc)
    root.rotation_euler = (0, 0, D(rot_z))
    for o in roots:
        o.parent = root
    sc = target_h / h
    root.scale = (sc, sc, sc)
    root.location.z = loc[2] - zmin * sc
    print(f"EXTRA {name}: {os.path.basename(path)} h={h:.2f} scale={sc:.3f} objects={len(new)}")
    return root

_extra_files = sorted(_glob.glob(os.path.join(ROOT, "assets", "extra", "*.glb")))
_pine_spots = [(-9, 2), (9.5, 3), (-11, 9), (11, 10), (-8, 15), (8.5, 16), (-13, -2), (13, -1)]
_pine_files = [f for f in _extra_files if "pine" in os.path.basename(f).lower()]
for i, (x, y) in enumerate(_pine_spots):
    if _pine_files:
        import_extra(_pine_files[i % len(_pine_files)], f"Pine{i}",
                     random.uniform(9, 13), (x, y, -0.15), random.uniform(0, 360))
for _path in _extra_files:
    _n = os.path.basename(_path).lower()
    if "pine" in _n:
        continue
    elif "arch" in _n or "pillar" in _n:
        import_extra(_path, "RuinsArch", 4.2, (-8.5, 18, -0.1), 24)
    elif "ruin" in _n:
        import_extra(_path, "RuinsPack", 3.2, (6.8, 11, -0.1), -30)
    elif "wyvern" in _n:
        _w = import_extra(_path, "BgWyvern", 2.6, (-13, 24, 7.5), 65)
        if _w:
            key(_w, 1, loc=(-15, 26, 8.0))
            key(_w, 180, loc=(-4, 27, 9.0))
            key(_w, 360, loc=(9, 25, 8.2))
    elif "skeleton" in _n:
        import_extra(_path, "DragonSkeleton", 1.6, (4.6, -1.5, -0.05), 40)
    elif "claymore" in _n or "shield" in _n:
        import_extra(_path, "ClaymoreShield", 1.05, (-4.4, 3.2, -0.12), -18)
    else:
        print("EXTRA unplaced (unknown type):", _path)

# ---------- lights ----------
def light(name, typ, loc, energy, color, parent=None, rot=(0, 0, 0)):
    data = bpy.data.lights.new(name, typ)
    data.energy = energy
    data.color = color
    o = bpy.data.objects.new(name, data)
    scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    if parent:
        o.parent = parent
    return o

moon = light("Moon", "SUN", (0, 0, 20), 2.7, (0.55, 0.70, 1.0), rot=(D(52), D(18), D(-35)))
moon.data.angle = D(2.5)
rim = light("RimSpot", "SPOT", (6, 16, 9), 1300, (0.45, 0.65, 1.0))
rim.data.spot_size = D(55)
rim.data.spot_blend = 0.6
rim_target = empty("RimTarget", (0, 4, 2))
tc = rim.constraints.new("TRACK_TO")
tc.target = rim_target
tc.track_axis, tc.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
lantern_light = light("LanternLight", "POINT", (-0.7, -0.7, 1.1), 26, (1.0, 0.58, 0.22), parent=knight)
lantern_light.data.shadow_soft_size = 0.12
sword_light = light("SwordLight", "POINT", (0, 0, 1.6), 0, (0.35, 0.8, 1.0), parent=knight)
fill = light("Fill", "POINT", (-8, -8, 6), 300, (0.35, 0.45, 0.7))
dragon_rim = light("DragonRim", "POINT", (0, 3.5, 2.2), 500, (0.5, 0.68, 1.0), parent=dragon)

# ---------- particles: fireflies, dust, debris ----------
def particle_system(obj, count, start, end, lifetime, size, vel, gravity, mat, name):
    ps = obj.modifiers.new(name, "PARTICLE_SYSTEM").particle_system
    s = ps.settings
    s.count = count
    s.frame_start, s.frame_end = start, end
    s.lifetime = lifetime
    s.particle_size = size
    s.size_random = 0.7
    s.normal_factor = vel
    s.factor_random = 0.9
    s.effector_weights.gravity = gravity
    s.render_type = "OBJECT"
    s.instance_object = None
    s.use_rotations = True
    return ps

# firefly emitter + instanced glowing sphere
bpy.ops.mesh.primitive_plane_add(size=26, location=(0, 6, 1.6))
ff_emit = bpy.context.active_object
ff_emit.name = "FireflyEmitter"
ff_emit.hide_render = True
ellipsoid("FireflyProto", (0, -30, -5), (0.02, 0.02, 0.02),
          principled("Firefly", (0.3, 0.4, 0.05), 0.5, 0, emission=(0.75, 1.0, 0.35), e_strength=10))
ps = particle_system(ff_emit, 260, 1, 360, 240, 1.0, 0.06, 0.0, None, "Fireflies")
ps.settings.instance_object = bpy.data.objects["FireflyProto"]
ps.settings.render_type = "OBJECT"
ps.settings.use_emit_random = True
# debris burst at claw impact
bpy.ops.mesh.primitive_ico_sphere_add(radius=0.55, location=(0.2, 2.6, 0.25))
debris_emit = bpy.context.active_object
debris_emit.name = "DebrisEmitter"
debris_emit.hide_render = True
ellipsoid("DebrisProto", (2, -30, -5), (0.07, 0.05, 0.06), MAT["rock"], subdiv=0, noise_amp=0.03)
ps2 = particle_system(debris_emit, 420, 166, 190, 90, 1.0, 3.6, 1.0, None, "Debris")
ps2.settings.instance_object = bpy.data.objects["DebrisProto"]
ps2.settings.render_type = "OBJECT"
# dust burst (soft sprites via small pale spheres, low count)
bpy.ops.mesh.primitive_ico_sphere_add(radius=0.9, location=(0.2, 2.6, 0.5))
dust_emit = bpy.context.active_object
dust_emit.name = "DustEmitter"
dust_emit.hide_render = True
ellipsoid("DustProto", (4, -30, -5), (0.16, 0.16, 0.16),
          principled("Dust", (0.30, 0.28, 0.24), 1.0), subdiv=1)
ps3 = particle_system(dust_emit, 140, 166, 205, 110, 1.0, 1.1, -0.05, None, "Dust")
ps3.settings.instance_object = bpy.data.objects["DustProto"]
ps3.settings.render_type = "OBJECT"

# ---------- camera ----------
cam_data = bpy.data.cameras.new("Camera")
cam_data.lens = 38
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 3.2
cam_data.clip_start, cam_data.clip_end = 0.1, 120
cam = bpy.data.objects.new("Camera", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_target = empty("CamTarget", (0, 2, 1.6))
tc = cam.constraints.new("TRACK_TO")
tc.target = cam_target
tc.track_axis, tc.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"


# ---------- ANIMATION ----------
# Knight: root = position/heading, inner = roll pivot. Rest pose faces -Y,
# so heading rotZ ~180 faces the dragon at +Y.
for f, loc, rz in [
    (1,   (-1.9, -3.0, 0.22), 158),
    (48,  (-0.8, -1.4, 0.22), 172),
    (96,  (0.0, -0.4, 0.22), 180),
    (144, (0.0, 0.1, 0.16), 184),
    (164, (0.0, 0.1, 0.16), 190),
    (186, (-1.6, -0.7, 0.55), 205),
    (208, (-2.7, -1.2, 0.30), 196),
    (228, (-2.7, -1.1, 0.22), 188),
    (288, (-2.3, -0.5, 0.22), 184),
    (324, (-1.7, 0.1, 0.22), 182),
    (360, (-1.55, 0.35, 0.22), 180),
]:
    key(knight, f, loc=loc, rot=(0, 0, D(rz)))
# dodge roll around forward axis (inner Y after heading) + crouch/settle
for f, ry, rx, dz in [(1, 0, 0, 0), (164, 0, 0, 0), (186, -170, -12, 0.95),
                      (208, -345, -4, 0.35), (228, -360, 0, 0), (360, -360, 0, 0)]:
    key(knight_inner, f, loc=(0, 0, dz), rot=(D(rx), D(ry), 0))

# Knight rig: brace, dodge tuck, rise, sword raise finale
bone_track(knight_arm, "spine_01.x_57", [
    (1, (4, 0, 0)), (96, (7, 0, 0)), (144, (14, 0, -4)), (186, (38, 0, 0)),
    (228, (10, 0, 0)), (300, (6, 0, 0)), (340, (-6, 0, 0)), (360, (-8, 0, 0))])
bone_track(knight_arm, "head.x_5", [
    (1, (-4, 0, 0)), (96, (-12, 0, 0)), (144, (-18, 0, 0)), (228, (-14, 0, 0)),
    (340, (-16, 0, 0)), (360, (-18, 0, 0))])
# right arm (sword arm): rest -> raise overhead for finale
bone_track(knight_arm, "arm_stretch.r_55", [
    (1, (0, 0, 0)), (144, (-18, 0, -12)), (208, (-40, 0, -30)),
    (288, (-25, 0, -10)), (330, (-150, 0, -18)), (360, (-168, 0, -14))])
bone_track(knight_arm, "forearm_stretch.r_54", [
    (1, (0, 0, 0)), (144, (-24, 0, 0)), (288, (-30, 0, 0)),
    (330, (-38, 0, 0)), (360, (-22, 0, 0))])
bone_track(knight_arm, "arm_stretch.l_30", [
    (1, (0, 0, 0)), (144, (-30, 0, 18)), (208, (-55, 0, 35)),
    (300, (-38, 0, 14)), (340, (-95, 0, 10)), (360, (-105, 0, 8))])
bone_track(knight_arm, "forearm_stretch.l_29", [
    (1, (0, 0, 0)), (144, (-35, 0, 0)), (300, (-45, 0, 0)), (360, (-55, 0, 0))])
for side in ("l", "r"):
    bone_track(knight_arm, f"thigh_stretch.{side}_{'63' if side=='l' else '69'}", [
        (1, (0, 0, 0)), (144, (-16, 0, 0)), (186, (-55, 0, 0)),
        (228, (-12, 0, 0)), (360, (-8, 0, 0))])
    bone_track(knight_arm, f"leg_stretch.{side}_{'61' if side=='l' else '67'}", [
        (1, (0, 0, 0)), (144, (22, 0, 0)), (186, (70, 0, 0)),
        (228, (16, 0, 0)), (360, (10, 0, 0))])
# sword follows the raise (separate mesh in the GLB)
if sword_empty:
    base_loc = sword_empty.location.copy()
    for f, rx, dz in [(1, 0, 0), (288, 0, 0), (330, -155, 0.55), (360, -172, 0.72)]:
        sword_empty.location = base_loc + Vector((0, 0, dz))
        sword_empty.rotation_euler = Euler((D(rx), 0, 0))
        sword_empty.keyframe_insert("location", frame=f)
        sword_empty.keyframe_insert("rotation_euler", frame=f)
# sword glow ramps for finale
for f, e in [(1, 0), (300, 0), (336, 55), (360, 90)]:
    sword_light.data.energy = e
    sword_light.data.keyframe_insert("energy", frame=f)
for f, e in [(1, 26), (150, 34), (186, 14), (240, 30), (360, 36)]:
    lantern_light.data.energy = e
    lantern_light.data.keyframe_insert("energy", frame=f)

# Dragon: root motion. Rest head toward -X; rotZ 90 faces head toward -Y (knight/camera).
for f, loc, rz, rx in [
    (1,   (4.5, 19.0, 6.5), 104, 0),
    (48,  (3.2, 14.5, 5.0), 98, 0),
    (84,  (2.2, 11.0, 3.2), 93, 0),
    (112, (1.4, 8.4, 0.45), 90, 0),    # touchdown
    (144, (1.2, 8.0, 0.35), 89, 0),     # roar reveal
    (166, (0.7, 6.2, 0.25), 90, 0),    # lunge
    (184, (0.4, 4.8, 0.1), 92, 0),    # claw/bite at knight's old spot
    (214, (1.0, 6.8, 0.7), 88, 0),     # recoil
    (264, (-0.6, 8.6, 1.3), 80, 0),    # circle/reposition
    (312, (-0.4, 8.0, 0.8), 84, 0),
    (340, (-0.2, 7.6, 1.1), 86, 0),    # rear for final roar
    (360, (-0.2, 7.5, 1.2), 86, 0),
]:
    key(dragon, f, loc=loc, rot=(D(rx), 0, D(rz)))
# breathing / weight bob on inner
for f in range(1, 361, 24):
    key(dragon_inner, f, loc=(0, 0, 0.05 * math.sin(f / 24 * math.pi)))

# Dragon rig: neck/head/jaw roars + bite
for name, amp in [("Neck03_04", 0.5), ("Neck02_05", 0.7), ("Neck01_06", 0.9), ("Head_07", 1.0)]:
    bone_track(dragon_arm, name, [
        (1, (0, 0, -6.0 * amp)), (84, (0, 0, -2.0 * amp)), (112, (0, 0, 8.0 * amp)),
        (132, (0, 0, -16.0 * amp)), (152, (0, 0, -20.0 * amp)), (166, (0, 0, -4.0 * amp)),
        (184, (0, 0, 14.0 * amp)), (214, (0, 0, -6.0 * amp)), (288, (0, 0, -2.0 * amp)),
        (336, (0, 0, -18.0 * amp)), (360, (0, 0, -21.0 * amp))])
bone_track(dragon_arm, "LowerHead_011", [  # jaw
    (1, (0, 0, -4)), (96, (0, 0, -8)), (124, (0, 0, -34)), (152, (0, 0, -42)),
    (166, (0, 0, -18)), (184, (0, 0, -30)), (196, (0, 0, -2)),
    (300, (0, 0, -10)), (336, (0, 0, -40)), (360, (0, 0, -46))])
# wings: flap on approach, spread for roar, beat on lunge/recoil
for side, sgn in (("l", 1), ("r", -1)):
    flap = []
    for f in range(1, 113, 12):
        flap.append((f, (0, 0, sgn * (20 if (f // 12) % 2 else -16))))
    flap += [(124, (0, 0, sgn * 30)), (152, (0, 0, sgn * 34)),
             (172, (0, 0, sgn * -6)), (196, (0, 0, sgn * 30)),
             (240, (0, 0, sgn * 16)), (300, (0, 0, sgn * 24)),
             (336, (0, 0, sgn * 36)), (360, (0, 0, sgn * 40))]
    bone_track(dragon_arm, f"UpperArm_{side}_{'031' if side=='l' else '014'}", flap)
    bone_track(dragon_arm, f"ForeArm_{side}_{'035' if side=='l' else '018'}",
               [(f, (0, 0, r[2] * 0.45)) for f, r in flap])
# tail sway (travelling wave)
for i in range(1, 11):
    name = f"Tail{i:02d}_{66 + i:03d}"
    keys = []
    for f in range(1, 361, 24):
        keys.append((f, (0, 7 * math.sin(f / 19.0 - i * 0.55), 0)))
    bone_track(dragon_arm, name, keys)
# legs brace on landing / lunge
for side, up, fore in (("l", "UpperLeg_l_047", "ForeLeg_l_049"),
                       ("r", "UpperLeg_r_057", "ForeLeg_r_059")):
    bone_track(dragon_arm, up, [(1, (0, 0, 10)), (112, (0, 0, -16)),
                                (184, (0, 0, -22)), (264, (0, 0, -6)), (360, (0, 0, -14))])
    bone_track(dragon_arm, fore, [(1, (0, 0, -14)), (112, (0, 0, 20)),
                                  (184, (0, 0, 26)), (264, (0, 0, 8)), (360, (0, 0, 18))])

# falling tree syncs with dragon touchdown/lunge
# (fall_tree keys already set in environment section; retime:)
if fall_tree.animation_data and fall_tree.animation_data.action:
    fall_tree.animation_data.action = None
_ftz = fall_tree.rotation_euler.z
for f, ry in [(1, 0), (176, 0), (212, 38), (232, 52), (360, 52)]:
    key(fall_tree, f, rot=(0, D(ry), _ftz))

# Camera: one continuous choreographed move
for f, loc, tgt in [
    (1,   (-6.5, -9.5, 2.0), (-1.5, -1.0, 1.5)),
    (48,  (-3.5, -9.0, 2.3), (0.0, 1.5, 1.8)),
    (96,  (4.5, -8.0, 2.8), (1.0, 5.0, 2.4)),
    (132, (7.5, -4.5, 3.4), (0.8, 6.5, 2.6)),
    (168, (6.0, -6.5, 2.6), (0.0, 3.0, 1.8)),
    (196, (-5.5, -7.5, 2.2), (-1.8, 1.5, 1.6)),
    (252, (-6.5, -9.0, 2.6), (-0.8, 3.5, 2.2)),
    (312, (-7.5, -4.5, 1.6), (-0.4, 3.0, 2.2)),
    (360, (-8.2, -3.2, 1.9), (-0.3, 3.4, 2.5)),
]:
    key(cam, f, loc=loc)
    key(cam_target, f, loc=tgt)
for f, fd in [(1, 8), (96, 11), (168, 9), (252, 11), (360, 10)]:
    cam_data.dof.focus_distance = fd
    cam_data.dof.keyframe_insert("focus_distance", frame=f)
# impact shake at touchdown (112) and claw strike (184)
for centre in (112, 184):
    for f in range(centre, centre + 22, 2):
        amp = 0.10 * (1 - (f - centre) / 24)
        scene.frame_set(f)
        base = cam.location.copy()
        cam.location = base + Vector((random.uniform(-amp, amp),
                                      random.uniform(-amp, amp),
                                      random.uniform(-amp, amp)))
        cam.keyframe_insert("location", frame=f)
        cam.location = base

# ---------- compositor: gentle glow + grade ----------
scene.use_nodes = True
ct = scene.node_tree
ct.nodes.clear()
rl = ct.nodes.new("CompositorNodeRLayers")
glare = ct.nodes.new("CompositorNodeGlare")
glare.glare_type = "FOG_GLOW"
glare.quality = "MEDIUM"
glare.threshold = 0.85
glare.size = 6
bal = ct.nodes.new("CompositorNodeColorBalance")
bal.correction_method = "LIFT_GAMMA_GAIN"
bal.lift = (0.96, 1.0, 1.08)
bal.gamma = (1.02, 1.0, 0.98)
bal.gain = (1.06, 1.0, 0.94)
hs = ct.nodes.new("CompositorNodeHueSat")
hs.inputs["Saturation"].default_value = 1.12
hs.inputs["Value"].default_value = 1.02
comp = ct.nodes.new("CompositorNodeComposite")
ct.links.new(rl.outputs["Image"], glare.inputs["Image"])
ct.links.new(glare.outputs["Image"], bal.inputs["Image"])
ct.links.new(bal.outputs["Image"], hs.inputs["Image"])
ct.links.new(hs.outputs["Image"], comp.inputs["Image"])

scene.frame_set(1)
print(f"SCENE OK objects={len(bpy.data.objects)} res={scene.render.resolution_x}x{scene.render.resolution_y} samples={cy.samples}")
if os.environ.get("SAVE_BLEND") == "1":
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "monster-hunt.blend"))
    print("BLEND SAVED")
