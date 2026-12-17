"""Executed by headless Blender inside a Hugging Face GPU sandbox."""
import json
import bpy

assert bpy.app.version[:2] == (5, 3), bpy.app.version_string
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "CUDA"
prefs.refresh_devices()
for device in prefs.devices:
    device.use = device.type == "CUDA"
gpus = [device.name for device in prefs.devices if device.use]
if not gpus:
    raise RuntimeError("No CUDA device available to Cycles")

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "GPU"
scene.cycles.samples = 1
scene.cycles.use_denoising = False
scene.render.resolution_x = scene.render.resolution_y = 32
scene.render.resolution_percentage = 100
scene.render.filepath = "/tmp/citadelle-probe.png"
if "FINISHED" not in bpy.ops.render.render(write_still=True):
    raise RuntimeError("GPU smoke render did not finish")
print("CITADELLE_GPU " + json.dumps({"blender": bpy.app.version_string, "devices": gpus}))
