"""The app icon: a hot B, straight from the press.  python icon.py  (writes icon-raw.png)"""
import os, runpy, sys, bpy, math
from mathutils import Vector
sys.argv = ['scene.py', 'x.png', '100', '40', '-build', '-name', 'B']; G = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scene.py')); sc = bpy.context.scene
vs = [v.co for v in G['card'].data.vertices]; G['press'].location.z = 9; G['turn'].rotation_euler.z = 0
co, cam = G['co'], G['cam']; aim = Vector((.02, G['NY'] - .06, .05)); co.location = aim + Vector((0, -1.15, 3.6)); co.rotation_euler = (aim - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.lens = 88; cam.dof.use_dof = False
sc.render.resolution_x = sc.render.resolution_y = 1024; sc.render.resolution_percentage = 100; sc.render.filepath = 'icon-raw.png'; bpy.ops.render.render(write_still=True)
