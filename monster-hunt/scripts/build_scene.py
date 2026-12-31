"""
Monster Hunt — original dark-fantasy cinematic, 15s @ 24fps (360 frames).
Procedural detailed hunter + monster, Poly Haven CC0 environment assets when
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
cy.adaptive_threshold = 0.05
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 6
cy.diffuse_bounces = 3
cy.glossy_bounces = 3
cy.volume_bounces = 0
cy.volume_step_rate = 2.0
cy.transparent_max_bounces = 4
cy.use_motion_blur = True
scene.render.motion_blur_shutter = 0.5
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.85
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
    "ground": textured_mat("Ground", (0.05, 0.045, 0.03), (0.16, 0.14, 0.09), 0.95, scale=3,
                           bump=0.5, tex_diff=ground_diff, tex_nor=ground_nor, tex_rough=ground_rough, uv_scale=0.35),
    "bark": textured_mat("Bark", (0.04, 0.03, 0.025), (0.13, 0.10, 0.07), 0.95, scale=9,
                         bump=0.7, tex_diff=bark_diff, tex_nor=bark_nor, uv_scale=0.6),
    "canopy": textured_mat("Canopy", (0.006, 0.018, 0.012), (0.022, 0.05, 0.032), 0.95, scale=14, bump=0.6),
    "rock": textured_mat("Rock", (0.05, 0.055, 0.06), (0.16, 0.17, 0.18), 0.9, scale=5, bump=0.6),
    "scales": textured_mat("MonsterScales", (0.02, 0.04, 0.035), (0.075, 0.115, 0.095), 0.5, scale=4,
                           bump=0.9, voronoi=16.0),
    "hide": textured_mat("MonsterHide", (0.05, 0.04, 0.035), (0.14, 0.11, 0.09), 0.8, scale=7, bump=0.5),
    "belly": textured_mat("MonsterBelly", (0.16, 0.13, 0.09), (0.30, 0.25, 0.18), 0.7, scale=8, bump=0.4, voronoi=10.0),
    "bone": textured_mat("Bone", (0.22, 0.19, 0.14), (0.38, 0.34, 0.27), 0.6, scale=5, bump=0.25),
    "steel": textured_mat("Steel", (0.16, 0.17, 0.20), (0.42, 0.45, 0.50), 0.35, metal=0.9, scale=10, bump=0.2),
    "darksteel": textured_mat("DarkSteel", (0.03, 0.035, 0.045), (0.12, 0.13, 0.16), 0.45, metal=0.85, scale=10, bump=0.25),
    "leather": textured_mat("Leather", (0.05, 0.03, 0.02), (0.13, 0.08, 0.05), 0.85, scale=12, bump=0.35),
    "cloak": textured_mat("Cloak", (0.02, 0.015, 0.03), (0.06, 0.04, 0.09), 0.95, scale=8, bump=0.3),
    "gold": principled("GoldTrim", (0.45, 0.30, 0.08), 0.35, 0.95),
    "eye": principled("MonsterEye", (0.2, 0.02, 0.0), 0.25, 0, emission=(1.0, 0.25, 0.02), e_strength=6.0),
    "rune": principled("RuneGlow", (0.0, 0.1, 0.15), 0.3, 0, emission=(0.1, 0.7, 1.0), e_strength=4.0),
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
vol.inputs["Density"].default_value = 0.016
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
                0.09, MAT["bark"], root, taper=0.3)
    for i in range(2):
        ellipsoid("Canopy", (random.uniform(-0.9, 0.9), random.uniform(-0.9, 0.9), 5.4 + i * 0.95),
                  (2.3 - i * 0.5, 2.3 - i * 0.5, 1.05), MAT["canopy"], root, subdiv=0, noise_amp=0.35)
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
for x, y, s in [(-6.5, 3, 1.5), (7, 5, 1.4), (-8, -3, 1.3), (8.5, -2, 1.6), (-5, 10, 1.6), (6, 12, 1.5)]:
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
    if math.hypot(x, y - 2) < 3.2:
        continue
    s = random.uniform(0.25, 1.3)
    ellipsoid("Rock", (x, y, s * 0.25), (s, s * random.uniform(0.7, 1), s * 0.65),
              MAT["rock"], subdiv=1, rot=(0, 0, random.uniform(0, 6.28)), noise_amp=0.22)
for i in range(80):
    x, y = random.uniform(-14, 14), random.uniform(-9, 18)
    cone("GrassTuft", (x, y, 0.16), random.uniform(0.10, 0.2), random.uniform(0.3, 0.55),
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

# ---------- HUNTER ----------
hunter = empty("HunterRoot", (0, 0, 0))
hips = empty("Hips", (0, 0, 1.02), hunter)
# legs (pivots at hip/knee)
leg_pivots = {}
for side, sx in [("L", -0.16), ("R", 0.16)]:
    hip = empty(f"Hip{side}", (sx, 0, 1.0), hunter)
    capsule(f"Thigh{side}", (0, 0, 0), (0, 0.02, -0.46), 0.105, MAT["leather"], hip, taper=0.8)
    ellipsoid(f"Knee{side}", (0, 0.05, -0.48), (0.10, 0.09, 0.11), MAT["steel"], hip)
    knee = empty(f"KneeP{side}", (0, 0, -0.48), hip)
    capsule(f"Greave{side}", (0, 0, 0), (0, -0.02, -0.44), 0.085, MAT["darksteel"], knee, taper=0.75)
    box(f"Boot{side}", (0, 0.09, -0.50), (0.085, 0.17, 0.06), MAT["leather"], knee, bevel=0.03)
    leg_pivots[side] = (hip, knee)
# torso cuirass
torso = empty("Torso", (0, 0, 1.02), hunter)
lathe("Cuirass", [(0.01, -0.06), (0.21, -0.02), (0.235, 0.18), (0.27, 0.38), (0.25, 0.55), (0.16, 0.68), (0.09, 0.72)],
      MAT["steel"], torso, scale_xy=(1.18, 0.82))
lathe("Faulds", [(0.24, 0.06), (0.28, -0.06), (0.31, -0.18)], MAT["darksteel"], torso, scale_xy=(1.15, 0.85))
box("ChestRidge", (0, 0.20, 0.40), (0.035, 0.05, 0.26), MAT["gold"], torso, bevel=0.015)
ellipsoid("Gem", (0, 0.235, 0.52), (0.045, 0.03, 0.06), MAT["rune"], torso)
# belt + pouches
lathe("Belt", [(0.235, 0.02), (0.24, 0.10)], MAT["leather"], torso, scale_xy=(1.16, 0.84))
box("Pouch", (-0.26, 0.05, -0.02), (0.07, 0.05, 0.10), MAT["leather"], torso)
# pauldrons + arms
arm_pivots = {}
for side, sx in [("L", -0.34), ("R", 0.34)]:
    for i in range(3):
        ellipsoid(f"Pauldron{side}{i}", (sx * (1 + i * 0.10), 0, 1.66 - i * 0.09),
                  (0.17 - i * 0.02, 0.17 - i * 0.02, 0.11), MAT["steel"] if i < 2 else MAT["darksteel"], hunter)
    cone(f"PauldronSpike{side}", (sx * 1.25, 0, 1.82), 0.035, 0.22, MAT["bone"], hunter,
         rot=(0, D(35) * (1 if sx > 0 else -1), 0))
    sh = empty(f"Shoulder{side}", (sx, 0, 1.60), hunter)
    capsule(f"UpperArm{side}", (0, 0, 0), (sx * 0.25, 0.02, -0.34), 0.085, MAT["leather"], sh, taper=0.85)
    el = empty(f"Elbow{side}", (sx * 0.25, 0.02, -0.34), sh)
    capsule(f"Vambrace{side}", (0, 0, 0), (0, 0.05, -0.32), 0.075, MAT["darksteel"], el, taper=0.8)
    ellipsoid(f"Gauntlet{side}", (0, 0.06, -0.38), (0.07, 0.08, 0.10), MAT["steel"], el)
    arm_pivots[side] = (sh, el)
# head / helmet
head = empty("HunterHead", (0, 0, 1.78), hunter)
ellipsoid("Helmet", (0, -0.01, 0.10), (0.135, 0.15, 0.17), MAT["steel"], head)
box("Visor", (0, 0.125, 0.08), (0.10, 0.045, 0.09), MAT["darksteel"], head, bevel=0.02)
box("EyeSlit", (0, 0.165, 0.11), (0.075, 0.012, 0.014), MAT["rune"], head, bevel=0.004)
cone("HelmCrest", (0, -0.03, 0.34), 0.05, 0.34, MAT["cloak"], head, rot=(D(18), 0, 0))
for sx in (-1, 1):
    cone("HelmHorn", (sx * 0.16, -0.02, 0.22), 0.035, 0.34, MAT["bone"], head,
         rot=(D(-12), D(48) * sx, 0), bend=0.5)
lathe("Gorget", [(0.17, -0.10), (0.13, 0.0)], MAT["darksteel"], head, scale_xy=(1.1, 0.9))
# cloak (animated plane)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -0.24, 1.18))
cloak = bpy.context.active_object
cloak.name = "Cloak"
cloak.scale = (0.34, 0.72, 1)
cloak.rotation_euler = (D(78), 0, 0)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.subdivide(number_cuts=8)
bpy.ops.object.mode_set(mode="OBJECT")
wave = cloak.modifiers.new("Wave", "WAVE")
wave.height = 0.06
wave.width = 0.5
wave.speed = 0.35
solid = cloak.modifiers.new("Solidify", "SOLIDIFY")
solid.thickness = 0.012
finish(cloak, MAT["cloak"], hunter)
# greatsword in right hand
sword = empty("Sword", (0, 0.06, -0.38), arm_pivots["R"][1])
capsule("Grip", (0, 0, -0.10), (0, 0, 0.16), 0.028, MAT["leather"], sword)
box("Crossguard", (0, 0, 0.18), (0.19, 0.03, 0.035), MAT["gold"], sword, bevel=0.012)
ellipsoid("Pommel", (0, 0, -0.14), (0.045, 0.045, 0.045), MAT["rune"], sword)
# blade: tapered custom mesh
bv = [(-0.055, -0.014, 0.20), (0.055, -0.014, 0.20), (0.055, 0.014, 0.20), (-0.055, 0.014, 0.20),
      (-0.042, -0.010, 1.45), (0.042, -0.010, 1.45), (0.042, 0.010, 1.45), (-0.042, 0.010, 1.45),
      (0, 0, 1.72)]
bf = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 8), (5, 6, 8), (6, 7, 8), (7, 4, 8), (0, 3, 2, 1)]
bmesh_data = bpy.data.meshes.new("Blade")
bmesh_data.from_pydata(bv, [], bf)
bmesh_data.update()
blade = bpy.data.objects.new("Blade", bmesh_data)
scene.collection.objects.link(blade)
finish(blade, MAT["steel"], sword, smooth=False)
box("FullerGlow", (0, 0.016, 0.85), (0.012, 0.004, 0.62), MAT["rune"], sword, bevel=0.002)
# lantern on belt (left)
lantern = empty("Lantern", (-0.30, 0.10, 0.92), hunter)
box("LanternFrame", (0, 0, 0), (0.055, 0.055, 0.085), MAT["darksteel"], lantern, bevel=0.01)
ellipsoid("LanternCore", (0, 0, 0), (0.038, 0.038, 0.058), MAT["lantern"], lantern)

# ---------- MONSTER ----------
monster = empty("MonsterRoot", (2.0, 17.0, 0))
monster.rotation_euler = (0, 0, D(180))  # face -Y toward hunter/camera
body = empty("MonsterBody", (0, 0, 2.35), monster)
ellipsoid("BodyMain", (0, -0.3, 0), (1.05, 1.95, 1.0), MAT["scales"], body, noise_amp=0.10)
ellipsoid("Chest", (0, 1.15, -0.12), (1.12, 1.05, 1.08), MAT["scales"], body, noise_amp=0.08)
ellipsoid("Belly", (0, 0.55, -0.72), (0.88, 1.55, 0.62), MAT["belly"], body)
ellipsoid("HipsM", (0, -1.75, 0.12), (0.95, 0.95, 0.92), MAT["scales"], body, noise_amp=0.08)
# dorsal spikes + plates
for i in range(9):
    y = 1.7 - i * 0.52
    h = 0.85 - abs(i - 3) * 0.09
    cone("DorsalSpike", (0, y, 0.95 + h * 0.32), 0.15, h, MAT["bone"], body, rot=(D(-24), 0, 0), bend=0.35)
for sx in (-1, 1):
    for i in range(4):
        ellipsoid("SidePlate", (sx * 1.02, 1.2 - i * 0.75, 0.35 - i * 0.06),
                  (0.16, 0.42, 0.5), MAT["hide"], body, rot=(0, D(18) * sx, 0))
# neck + head
neck = empty("Neck", (0, 1.95, 0.35), body)
capsule("NeckSeg", (0, 0, 0), (0, 0.95, 0.75), 0.62, MAT["scales"], neck, taper=0.78)
for i in range(3):
    cone("NeckSpike", (0, 0.25 + i * 0.35, 0.55 + i * 0.28), 0.11, 0.55, MAT["bone"], neck, rot=(D(-30), 0, 0))
mhead = empty("MonsterHead", (0, 1.05, 0.88), neck)
mhead.scale = (1.28, 1.28, 1.28)
ellipsoid("Skull", (0, 0.1, 0.12), (0.52, 0.72, 0.48), MAT["scales"], mhead, noise_amp=0.05)
ellipsoid("Snout", (0, 0.78, -0.02), (0.38, 0.55, 0.30), MAT["hide"], mhead, noise_amp=0.04)
ellipsoid("BrowL", (-0.30, 0.42, 0.34), (0.24, 0.30, 0.16), MAT["hide"], mhead)
ellipsoid("BrowR", (0.30, 0.42, 0.34), (0.24, 0.30, 0.16), MAT["hide"], mhead)
for sx in (-1, 1):
    ellipsoid("Eye", (sx * 0.30, 0.55, 0.22), (0.085, 0.085, 0.085), MAT["eye"], mhead, subdiv=1)
    cone("HeadHorn", (sx * 0.38, -0.28, 0.52), 0.13, 1.25, MAT["bone"], mhead,
         rot=(D(-52), D(24) * sx, 0), bend=0.55)
    cone("CheekSpike", (sx * 0.52, 0.05, -0.05), 0.07, 0.55, MAT["bone"], mhead,
         rot=(D(-15), D(75) * sx, 0))
    cone("NoseHorn", (sx * 0.14, 1.12, 0.22), 0.06, 0.42, MAT["bone"], mhead, rot=(D(38), 0, 0))
    # ear fin
    ellipsoid("EarFin", (sx * 0.55, -0.18, 0.28), (0.05, 0.34, 0.30), MAT["hide"], mhead, rot=(0, D(30) * sx, 0))
# upper teeth
for i in range(9):
    x = -0.30 + i * 0.075
    cone("ToothU", (x, 1.08 - abs(x) * 0.35, -0.30), 0.032, random.uniform(0.16, 0.30),
         MAT["bone"], mhead, rot=(D(180), 0, 0))
for sx in (-1, 1):
    cone("FangU", (sx * 0.33, 0.95, -0.38), 0.055, 0.52, MAT["bone"], mhead, rot=(D(180), 0, 0))
# jaw
jaw = empty("Jaw", (0, 0.05, -0.28), mhead)
ellipsoid("JawMesh", (0, 0.62, -0.10), (0.34, 0.68, 0.20), MAT["hide"], jaw)
ellipsoid("Tongue", (0, 0.62, 0.02), (0.22, 0.55, 0.08), MAT["tongue"], jaw)
ellipsoid("MouthIn", (0, 0.35, 0.05), (0.30, 0.45, 0.16), MAT["mouth"], jaw)
for i in range(8):
    x = -0.26 + i * 0.075
    cone("ToothL", (x, 1.05 - abs(x) * 0.3, 0.02), 0.028, random.uniform(0.12, 0.22), MAT["bone"], jaw)
for sx in (-1, 1):
    cone("FangL", (sx * 0.30, 0.92, 0.08), 0.05, 0.44, MAT["bone"], jaw)
    cone("JawSpike", (sx * 0.34, 0.15, -0.18), 0.06, 0.4, MAT["bone"], jaw, rot=(D(140), D(30) * sx, 0))
# legs
mleg_pivots = {}
for name, sx, sy in [("FL", -0.85, 1.35), ("FR", 0.85, 1.35), ("BL", -0.88, -1.65), ("BR", 0.88, -1.65)]:
    hip = empty(f"MHip{name}", (sx, sy, -0.55), body)
    capsule(f"MThigh{name}", (0, 0, 0), (sx * 0.12, 0.05, -1.05), 0.42, MAT["scales"], hip, taper=0.72)
    knee = empty(f"MKnee{name}", (sx * 0.12, 0.05, -1.05), hip)
    capsule(f"MShin{name}", (0, 0, 0), (0, -0.08, -0.85), 0.27, MAT["hide"], knee, taper=0.8)
    ellipsoid(f"MPaw{name}", (0, 0.14, -0.92), (0.34, 0.46, 0.20), MAT["hide"], knee)
    for ci in range(4):
        cone(f"Claw{name}", (-0.24 + ci * 0.16, 0.55, -0.98), 0.055, 0.42, MAT["bone"], knee,
             rot=(D(102), 0, 0), bend=0.4)
    for si in range(3):
        cone(f"LegSpike{name}", (sx * 0.30, -0.1 - si * 0.1, -0.3 - si * 0.35), 0.07, 0.4,
             MAT["bone"], hip, rot=(D(-35), D(45) * (1 if sx > 0 else -1), 0))
    mleg_pivots[name] = (hip, knee)
# tail (segmented, animated root)
tail = empty("Tail", (0, -2.45, 0.25), body)
prev, pos = tail, Vector((0, 0, 0))
for i in range(7):
    r = 0.52 - i * 0.065
    seg = empty(f"TailSeg{i}", (0, -0.85, 0.10 if i < 3 else -0.05), prev)
    capsule(f"TailMesh{i}", (0, 0.15, 0), (0, -0.85, 0.08), r, MAT["scales"], seg, taper=0.82)
    cone(f"TailSpike{i}", (0, -0.45, r * 0.95), 0.09, 0.5 - i * 0.045, MAT["bone"], seg, rot=(D(-28), 0, 0))
    prev = seg
cone("TailBlade", (0, -1.15, 0), 0.16, 0.95, MAT["bone"], prev, rot=(D(-95), 0, 0), bend=0.4)
for sx in (-1, 1):
    cone("TailFin", (sx * 0.3, -0.8, 0), 0.10, 0.7, MAT["hide"], prev, rot=(D(-80), D(50) * sx, 0))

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

moon = light("Moon", "SUN", (0, 0, 20), 3.6, (0.55, 0.70, 1.0), rot=(D(52), D(18), D(-35)))
moon.data.angle = D(2.5)
rim = light("RimSpot", "SPOT", (6, 16, 9), 1600, (0.45, 0.65, 1.0))
rim.data.spot_size = D(50)
rim.data.spot_blend = 0.6
rim_target = empty("RimTarget", (0, 4, 2))
tc = rim.constraints.new("TRACK_TO")
tc.target = rim_target
tc.track_axis, tc.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
lantern_light = light("LanternLight", "POINT", (0, 0, 0), 30, (1.0, 0.58, 0.22), parent=lantern)
lantern_light.data.shadow_soft_size = 0.12
sword_light = light("SwordLight", "POINT", (0, 0, 0.9), 0, (0.25, 0.75, 1.0), parent=sword)
eye_light = light("EyeGlow", "POINT", (0, 0.8, 0.25), 6, (1.0, 0.3, 0.05), parent=mhead)
fill = light("Fill", "POINT", (-8, -8, 6), 260, (0.35, 0.45, 0.7))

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
# Hunter: enters frame, watches, dodges roll, rises, raises glowing sword
key(hunter, 1, loc=(-1.6, -2.2, 0), rot=(0, 0, D(168)))
key(hunter, 48, loc=(-0.4, -0.6, 0), rot=(0, 0, D(178)))
key(hunter, 96, loc=(0, 0, 0), rot=(0, 0, D(182)))
key(hunter, 150, loc=(0, 0.2, 0), rot=(0, 0, D(185)))
key(hunter, 166, loc=(-0.7, -0.3, 0.15), rot=(D(-35), 0, D(215)))
key(hunter, 184, loc=(-2.1, -0.9, 0.35), rot=(D(-160), 0, D(240)))
key(hunter, 202, loc=(-2.7, -1.2, 0.1), rot=(D(-330), 0, D(195)))
key(hunter, 222, loc=(-2.7, -1.1, 0), rot=(D(-360), 0, D(188)))
key(hunter, 288, loc=(-2.4, -0.6, 0), rot=(D(-360), 0, D(192)))
key(hunter, 360, loc=(-2.2, -0.2, 0), rot=(D(-360), 0, D(196)))
# hunter legs: walk then brace
for f in range(1, 60, 12):
    swing = D(26) if (f // 12) % 2 == 0 else D(-26)
    key(leg_pivots["L"][0], f, rot=(swing, 0, 0))
    key(leg_pivots["R"][0], f, rot=(-swing, 0, 0))
for side in "LR":
    key(leg_pivots[side][0], 72, rot=(D(6) if side == "L" else D(-10), 0, 0))
    key(leg_pivots[side][1], 72, rot=(D(-8), 0, 0))
    key(leg_pivots[side][0], 150, rot=(D(14) if side == "L" else D(-16), 0, 0))
    key(leg_pivots[side][1], 150, rot=(D(-18), 0, 0))
    key(leg_pivots[side][0], 240, rot=(D(18) if side == "L" else D(-20), 0, 0))
    key(leg_pivots[side][1], 240, rot=(D(-22), 0, 0))
    key(leg_pivots[side][0], 360, rot=(D(20) if side == "L" else D(-24), 0, 0))
    key(leg_pivots[side][1], 360, rot=(D(-26), 0, 0))
# hunter arms / sword
shR, elR = arm_pivots["R"]
shL, elL = arm_pivots["L"]
key(shR, 1, rot=(D(-8), 0, D(-6))); key(elR, 1, rot=(D(-18), 0, 0))
key(shR, 96, rot=(D(-28), 0, D(-14))); key(elR, 96, rot=(D(-42), 0, 0))
key(shR, 150, rot=(D(-55), 0, D(-20))); key(elR, 150, rot=(D(-70), 0, 0))
key(shR, 202, rot=(D(-95), 0, D(-30))); key(elR, 202, rot=(D(-35), 0, 0))
key(shR, 288, rot=(D(-125), 0, D(-18))); key(elR, 288, rot=(D(-48), 0, 0))
key(shR, 336, rot=(D(-168), 0, D(-8))); key(elR, 336, rot=(D(-22), 0, 0))
key(shR, 360, rot=(D(-176), 0, D(-5))); key(elR, 360, rot=(D(-14), 0, 0))
key(shL, 1, rot=(D(6), 0, D(8))); key(elL, 1, rot=(D(-14), 0, 0))
key(shL, 150, rot=(D(-35), 0, D(22))); key(elL, 150, rot=(D(-55), 0, 0))
key(shL, 288, rot=(D(-70), 0, D(28))); key(elL, 288, rot=(D(-80), 0, 0))
key(shL, 360, rot=(D(-95), 0, D(20))); key(elL, 360, rot=(D(-95), 0, 0))
key(head, 1, rot=(D(-4), 0, D(-14)))
key(head, 72, rot=(D(-14), 0, D(4)))
key(head, 150, rot=(D(-20), 0, 0))
key(head, 240, rot=(D(-16), 0, D(-6)))
key(head, 360, rot=(D(-22), 0, 0))
key(torso, 1, rot=(D(3), 0, 0)); key(torso, 96, rot=(D(-3), 0, D(4)))
key(torso, 150, rot=(D(9), 0, D(-8))); key(torso, 288, rot=(D(-5), 0, D(10)))
key(torso, 360, rot=(D(-9), 0, D(14)))
# sword glow ramps for finale
for f, e in [(1, 0), (264, 0), (312, 26), (360, 55)]:
    sword_light.data.energy = e
    sword_light.data.keyframe_insert("energy", frame=f)
for f in range(1, 361, 18):
    lantern_light.data.energy = 29 + random.uniform(-6, 6)
    lantern_light.data.keyframe_insert("energy", frame=f)

# Monster: approach through trees, reveal roar, lunge/claw, recoil, final roar
key(monster, 1, loc=(2.6, 19.0, 0), rot=(0, 0, D(186)))
key(monster, 48, loc=(2.2, 14.5, 0), rot=(0, 0, D(183)))
key(monster, 78, loc=(1.8, 10.5, 0), rot=(0, 0, D(180)))
key(monster, 120, loc=(1.5, 8.6, 0), rot=(0, 0, D(178)))
key(monster, 150, loc=(1.2, 7.6, 0), rot=(0, 0, D(176)))
key(monster, 168, loc=(0.5, 4.4, 0.25), rot=(D(-4), 0, D(172)))
key(monster, 186, loc=(0.2, 3.6, 0), rot=(D(3), 0, D(170)))
key(monster, 228, loc=(1.4, 5.2, 0), rot=(0, 0, D(158)))
key(monster, 288, loc=(3.0, 6.4, 0), rot=(0, 0, D(150)))
key(monster, 360, loc=(3.4, 6.0, 0), rot=(0, 0, D(146)))
# body bob / breathing / weight shifts
for f, z, rx in [(1, 2.35, 0), (36, 2.48, 2), (72, 2.35, 0), (108, 2.55, -3), (144, 2.42, 2),
                 (168, 2.75, -6), (188, 2.25, 5), (228, 2.45, -2), (288, 2.60, -4), (330, 2.85, -7), (360, 2.70, -5)]:
    key(body, f, loc=(0, 0, z), rot=(D(rx), 0, 0))
# neck/head/jaw: sniff, roar reveal, bite lunge, second roar, final roar
for f, rx in [(1, 14), (48, 8), (78, -6), (104, -26), (132, -18), (150, 10), (168, 26), (190, 16),
              (228, -8), (252, -24), (288, -12), (326, -30), (360, -24)]:
    key(neck, f, rot=(D(rx), 0, 0))
for f, rx, rz in [(1, 6, -8), (72, -4, 6), (104, -20, 0), (144, -8, -10), (168, 14, 12),
                  (210, 2, -14), (252, -18, 8), (320, -24, 0), (360, -18, -6)]:
    key(mhead, f, rot=(D(rx), 0, D(rz)))
for f, rx in [(1, 4), (72, 8), (92, 16), (108, 44), (128, 38), (146, 10), (164, 34), (182, 6),
              (228, 12), (252, 40), (276, 14), (318, 20), (338, 48), (360, 42)]:
    key(jaw, f, rot=(D(rx), 0, 0))
# monster legs: walk cycle, brace, claw swipe (FR), recoil
for f in range(1, 160, 12):
    phase = (f // 12) % 2 == 0
    key(mleg_pivots["FL"][0], f, rot=(D(20) if phase else D(-20), 0, 0))
    key(mleg_pivots["BR"][0], f, rot=(D(20) if phase else D(-20), 0, 0))
    key(mleg_pivots["FR"][0], f, rot=(D(-20) if phase else D(20), 0, 0))
    key(mleg_pivots["BL"][0], f, rot=(D(-20) if phase else D(20), 0, 0))
for name in mleg_pivots:
    key(mleg_pivots[name][0], 168, rot=(D(10), 0, 0))
    key(mleg_pivots[name][1], 168, rot=(D(-14), 0, 0))
    key(mleg_pivots[name][0], 240, rot=(D(-6), 0, 0))
    key(mleg_pivots[name][1], 240, rot=(D(-10), 0, 0))
    key(mleg_pivots[name][0], 360, rot=(D(8), 0, 0))
    key(mleg_pivots[name][1], 360, rot=(D(-16), 0, 0))
# front-right claw swipe through hunter's position
key(mleg_pivots["FR"][0], 156, rot=(D(-38), 0, D(-12)))
key(mleg_pivots["FR"][1], 156, rot=(D(-52), 0, 0))
key(mleg_pivots["FR"][0], 170, rot=(D(42), 0, D(16)))
key(mleg_pivots["FR"][1], 170, rot=(D(6), 0, 0))
key(mleg_pivots["FR"][0], 196, rot=(D(18), 0, D(6)))
key(mleg_pivots["FR"][1], 196, rot=(D(-22), 0, 0))
# tail sway
for f in range(1, 361, 30):
    key(tail, f, rot=(0, 0, D(14) if (f // 30) % 2 == 0 else D(-14)))
# eye glow pulse
for f, e in [(1, 3), (96, 9), (168, 14), (252, 11), (360, 16)]:
    eye_light.data.energy = e
    eye_light.data.keyframe_insert("energy", frame=f)

# Camera: one continuous choreographed move with impact shake
cam_keys = [
    (1, (-8.5, -12.5, 3.4), (0.5, 4, 2.0), 16),
    (48, (-6.0, -9.5, 2.4), (0.2, 3, 1.8), 12),
    (84, (-4.6, -7.6, 1.9), (1.0, 6, 2.6), 10),
    (120, (-3.6, -6.4, 1.7), (1.5, 7.5, 3.2), 11),
    (150, (-3.2, -5.8, 1.6), (0.8, 5.5, 2.8), 9),
    (170, (-3.9, -5.2, 1.35), (0.0, 3.4, 2.2), 8),
    (196, (-5.2, -5.6, 1.5), (-0.8, 3.2, 2.0), 9),
    (240, (-6.4, -6.6, 1.8), (0.4, 4.4, 2.6), 11),
    (300, (-5.6, -7.4, 1.35), (0.2, 4.6, 2.8), 10),
    (360, (-5.0, -8.2, 1.15), (0.4, 4.8, 3.0), 11),
]
for f, loc, tgt, focus in cam_keys:
    key(cam, f, loc=loc)
    key(cam_target, f, loc=tgt)
    cam_data.dof.focus_distance = focus
    cam_data.dof.keyframe_insert("focus_distance", frame=f)
# impact shake around claw strike + tree fall
for f in range(166, 196, 3):
    amp = 0.09 * (1 - (f - 166) / 34)
    scene.frame_set(f)
    base = cam.location.copy()
    cam.location = base + Vector((random.uniform(-amp, amp), random.uniform(-amp, amp), random.uniform(-amp, amp)))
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
