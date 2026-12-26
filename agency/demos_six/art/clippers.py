"""Barber: a pair of clippers from above, blade up. The page moves them with your finger."""
from bl import *

out = outdir()
reset(420, 760, 40 if fast() else 128, transparent=True)
bpy.context.scene.view_settings.look = "AgX - Medium High Contrast"
bpy.context.scene.view_settings.exposure = .3
world((.9, .95, 1), .35)
black = mat("black", "#17181b", .32, 0, coat=.7)
red = mat("red", "#d3202a", .25, 0, coat=1)
steel = mat("steel", "#cfd5d9", .2, 1)
dsteel = mat("dsteel", "#8f989d", .3, 1)
prof = [(0, -3.6), (.42, -3.58), (.62, -3.3), (.68, -2.4), (.70, -1.2), (.78, .2), (.86, 1.1), (.86, 1.5), (0, 1.5)]
b = lathe("body", prof, black, 128, "z")
b.rotation_euler = (math.radians(-90), 0, 0)
b.scale = (1.12, .62, 1)
r = lathe("ring", [(.70, .62), (.845, .62), (.865, .84), (.70, .84)], red, 128, "z", closed=True)
r.rotation_euler, r.scale = (math.radians(-90), 0, 0), (1.13, .66, 1)
box("base", (1.9, .85, .2), (0, 1.75, .16), dsteel, .05)
box("blade", (2.05, .62, .1), (0, 2.08, .32), steel, .02)
for i in range(23):
    box("tooth", (.052, .42, .07), (-.96 + i * .0873, 2.52, .30), steel, .012)
    if i < 21:
        box("tooth2", (.05, .3, .05), (-.87 + i * .0873, 2.42, .38), dsteel, .01)
for x in (-.55, .55):
    lathe("screw", [(0, .36), (.11, .36), (.11, .42), (.09, .44), (0, .44)], dsteel, 40, "z", (x, 1.98, 0))
box("switch", (.26, .7, .12), (0, -.35, .47), red, .05)
for i in range(6):
    box("grip", (.9 - i * .05, .045, .03), (0, -1.5 - i * .22, .43), mat("g", "#2b2d31", .6), .01)
v = lathe("cable", [(0, -4.6), (.09, -4.6), (.12, -3.55), (0, -3.5)], black, 40, "z")
v.rotation_euler = (math.radians(-90), 0, 0)
recalc()
camera((0, -.75, 20), (0, -.7499, 0), ortho=7.5)
area((-5, 5, 7), (0, 0, 0), 1.6, 760)
area((5, -2, 5), (0, 0, 0), 4, 160, (.8, .9, 1))
render(f"{out}/clippers.png")
