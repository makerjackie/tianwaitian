"""Photograph the production set at native UHD. No previous frames or resizing."""
from pathlib import Path
import bpy
r=Path(bpy.data.filepath).parent
(r/'posters').mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
s.render.resolution_x=3840;s.render.resolution_y=2160;s.render.resolution_percentage=100
s.render.use_motion_blur=False
s.eevee.taa_render_samples=32
# Keep the production froxel count per view, with more subpixel samples.
s.eevee.volumetric_tile_size='8'
s.render.use_overwrite=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=16
for f in [1,118,250,344,405,535,681,720]:
    s.frame_set(f)
    s.render.filepath=str(r/'posters'/f'{f:04d}.png')
    bpy.ops.render.render(write_still=True)
