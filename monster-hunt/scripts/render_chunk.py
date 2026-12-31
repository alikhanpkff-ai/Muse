"""Render FRAME_START..FRAME_END (env) after build_scene.py. Also single test frame via TEST_FRAME."""
import bpy, os, time
scene = bpy.context.scene
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(root, "frames"), exist_ok=True)
test = os.environ.get("TEST_FRAME")
if test:
    for part in test.split(","):
        f = int(part)
        scene.frame_set(f)
        scene.render.filepath = os.path.join(root, "frames", f"test_{f:04d}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"TEST FRAME {f} rendered in {time.time()-t:.1f}s -> {scene.render.filepath}")
else:
    start = int(os.environ.get("FRAME_START", "1"))
    end = int(os.environ.get("FRAME_END", "360"))
    scene.frame_start, scene.frame_end = start, end
    scene.render.filepath = os.path.join(root, "frames", "frame_")
    t = time.time()
    bpy.ops.render.render(animation=True)
    print(f"CHUNK {start}-{end} rendered in {time.time()-t:.1f}s")
