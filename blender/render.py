"""Render a contiguous frame range. Preview and production frames never mix."""
import argparse
from pathlib import Path
import sys

import bpy

parser = argparse.ArgumentParser()
parser.add_argument("start", type=int, nargs="?", default=1)
parser.add_argument("end", type=int, nargs="?", default=720)
parser.add_argument("--preview", action="store_true", help="960x540, 8 samples")
parser.add_argument("--overwrite", action="store_true", help="Replace existing PNGs")
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
if not 1 <= args.start <= args.end <= 720:
    parser.error("Frame range must stay within 1..720")
if not bpy.data.filepath:
    parser.error("Open the generated Tianwaitian.blend first")

out = Path(bpy.data.filepath).parent / ("preview" if args.preview else "frames")
out.mkdir(exist_ok=True, parents=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end, scene.frame_step = args.start, args.end, 1
scene.eevee.taa_render_samples = 8 if args.preview else 12
r = scene.render
r.resolution_percentage = 50 if args.preview else 100
r.use_overwrite = args.preview or args.overwrite
r.use_placeholder = False
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGB"
r.image_settings.compression = 12
r.filepath = str(out / "####")
bpy.ops.render.render(animation=True)
