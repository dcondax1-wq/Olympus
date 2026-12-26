"""Heating and air: one house, cut open, rendered twice (a cold night and a hot afternoon). The thermostat on the page blends the two."""
import json, math, random
from bl import *

out = outdir()
W, H = (600, 540) if fast() else (1300, 1170)
reset(W, H, 48 if fast() else 150, transparent=True)
bpy.context.scene.view_settings.look = "AgX - Medium High Contrast"
bpy.context.scene.view_settings.exposure = .3
wall = mat("wall", "#e9edf0", .8)
floor = mat("floor", "#c9b8a8", .6, noise=.1, scale=3)
slab = mat("slab", "#aeb8bf", .9)
roof = mat("roof", "#39444c", .8, noise=.2, scale=6)
ductm = mat("duct", "#c3ccd2", .3, .85)
white = mat("white", "#f6f7f8", .5)
soft = mat("soft", "#8fa3b1", .9)
dark = mat("dark", "#2b343a", .5)
wood = mat("wood", "#a5785a", .55, noise=.12, scale=5)
green = mat("green", "#5d8a68", .9)
glass = mat("glass", "#cfe4ee", .1, 0, coat=1)
D = 2.5                                                                  # depth of the house; the front is open
def room(x0, x1, z0, z1):
    t = .09
    box("back", (x1 - x0, t, z1 - z0), ((x0 + x1) / 2, D, (z0 + z1) / 2), wall, 0)
    box("flo", (x1 - x0, D, t), ((x0 + x1) / 2, D / 2, z0), floor, 0)
rooms = {"Living room": (-3, .3, 0, 2.1), "Kitchen": (.3, 3, 0, 2.1), "Bedroom": (-3, -.7, 2.35, 4.3), "Bath": (-.7, .7, 2.35, 4.3), "Office": (.7, 3, 2.35, 4.3), "Basement": (-3, 3, -1.75, -.25)}
for n, r in rooms.items():
    room(*r)
box("slab", (6.3, D + .2, .16), (0, D / 2, -1.84), slab, .02)
for x in (-3.05, 3.05):
    box("side", (.12, D + .1, 6.1), (x, D / 2, 1.27), white, .01)
for x, z0, z1 in ((.3, 0, 2.1), (-.7, 2.35, 4.3), (.7, 2.35, 4.3)):
    box("part", (.09, D, z1 - z0), (x, D / 2, (z0 + z1) / 2), white, .01)
box("ceil1", (6, D, .2), (0, D / 2, 2.22), white, .01)
box("ceil0", (6, D, .2), (0, D / 2, -.14), white, .01)
# the roof: two slopes with an open gable
for s in (-1, 1):
    L = 3.75
    a = math.radians(31)
    box("roof", (L, D + .5, .15), (s * (L / 2 * math.cos(a) - .02), D / 2, 6.24 - L / 2 * math.sin(a)), roof, .02, (0, s * a, 0))
box("ceil2", (6, D, .12), (0, D / 2, 4.36), white, .01)
v = [(-3.0, D, 4.4), (3.0, D, 4.4), (0, D, 6.18)]
mesh("gable", v, [(0, 1, 2)], wall)
box("chim", (.42, .5, 1.1), (1.75, 1.7, 5.75), mat("brick", "#8d5a50", .9, noise=.2, scale=12), .02)
# ducts: a trunk under the floor, risers, boots
trunk = [box("trunk", (5.0, .42, .26), (0, 1.25, -.44), ductm, .03)]
R = .11
def pipe(x, z0, z1, y=2.2):
    lathe("riser", [(0, z0), (R, z0), (R, z1), (0, z1)], ductm, 32, "z", (x, y, 0))
for x, z1 in ((-2.75, 2.5), (.52, 2.5), (2.75, 2.5)):
    pipe(x, -.4, z1)
vents = {"Living room": (-1.6, .06), "Kitchen": (1.5, .06), "Bedroom": (-2.75, 2.5), "Bath": (.52, 2.5), "Office": (2.75, 2.5), "Basement": (-1.2, -.6)}
for n, (x, z) in vents.items():
    if z < 0:
        box("boot", (.5, .3, .12), (x, 1.25, -.62), dark, .02)
    elif z < 1:
        box("grille", (.55, .22, .03), (x, .5, z), dark, .005)
    else:
        box("boot", (.34, .3, .2), (x, 2.15, z + .02), ductm, .02)
# basement: furnace, water heater, shelf; outside: condenser
box("furnace", (.85, .8, 1.15), (.55, 1.3, -1.12), white, .03)
box("fpanel", (.62, .02, .42), (.55, .89, -1.3), dark, .01)
box("flogo", (.2, .02, .07), (.55, .89, -.78), dark, .01)
box("plenum", (.6, .5, .3), (.55, 1.3, -.5), ductm, .02)
lathe("tank", [(0, -1.7), (.3, -1.7), (.32, -1.66), (.32, -.75), (.28, -.68), (0, -.68)], white, 64, "z", (1.85, 1.5, 0))
box("shelf", (1.2, .4, .05), (-2.2, 2.1, -1.1), wood)
for i, c in enumerate((soft, dark, wood)):
    box("bx", (.28, .3, .24), (-2.6 + i * .38, 2.1, -.95), c, .02)
box("cond", (.95, .95, .95), (4.05, 1.2, -.05), white, .05)
for i in range(9):
    box("fin", (.80, .02, .04), (4.05, .72, -.4 + i * .085), dark, .004)
lathe("fan", [(0, .43), (.36, .43), (.36, .46), (0, .46)], dark, 48, "z", (4.05, 1.2, 0))
box("ground", (2.0, D, .12), (4.1, D / 2, -.6), green, .03)
box("pad", (1.15, 1.15, .1), (4.05, 1.2, -.5), slab, .02)
box("line", (.95, .06, .06), (3.3, 1.5, -.3), dark, .01)
# living: sofa, rug, lamp, picture
box("rug", (1.7, 1.2, .02), (-1.6, 1.3, .06), soft, .01)
box("sofa", (1.55, .7, .3), (-1.65, 1.95, .28), soft, .08)
box("sback", (1.55, .22, .62), (-1.65, 2.25, .5), soft, .08)
for x in (-2.45, -.85):
    box("arm", (.2, .7, .48), (x, 1.95, .34), soft, .07)
box("table", (.7, .42, .05), (-1.5, 1.0, .33), wood)
for x in (-1.78, -1.22):
    box("leg", (.04, .36, .28), (x, 1.0, .18), wood, .005)
box("pic", (.75, .03, .5), (-1.65, 2.43, 1.45), dark, .01)
lathe("lamp", [(0, 1.25), (.2, 1.25), (.13, 1.55), (0, 1.55)], white, 40, "z", (-.25, 2.0, 0))
lathe("lstem", [(0, .05), (.13, .05), (.13, .08), (.015, .09), (.015, 1.3), (0, 1.3)], dark, 24, "z", (-.25, 2.0, 0))
box("thermo", (.16, .03, .16), (.05, 2.44, 1.3), white, .03)
# kitchen
box("cab", (1.9, .6, .85), (1.95, 2.1, .47), white, .02)
box("top", (1.96, .66, .05), (1.95, 2.08, .92), wood, .01)
box("upper", (1.9, .34, .5), (1.95, 2.26, 1.72), white, .02)
box("oven", (.52, .02, .5), (1.55, 1.79, .5), dark, .02)
box("fr", (.5, .02, .01), (2.35, 1.79, .5), dark, 0)
# bedroom
box("bed", (1.25, 1.55, .28), (-1.7, 1.6, 2.6), wood, .03)
box("mat", (1.2, 1.5, .2), (-1.7, 1.58, 2.82), white, .07)
box("quilt", (1.24, .95, .14), (-1.7, 1.28, 2.9), soft, .06)
box("pil", (.85, .3, .16), (-1.7, 2.16, 3.0), white, .07)
box("head", (1.35, .08, .75), (-1.7, 2.4, 3.0), wood, .03)
# bath
lathe("tub", [(0, 2.45), (.34, 2.45), (.46, 2.7), (.5, 2.98), (.45, 2.98), (.4, 2.72), (.3, 2.55), (0, 2.55)], white, 64, "z", (-.12, 1.4, 0), closed=False, caps=False)
box("mir", (.42, .03, .6), (-.1, 2.43, 3.6), glass, .02)
# office
box("desk", (1.15, .55, .05), (1.75, 2.0, 2.98), wood, .01)
for x in (1.22, 2.28):
    box("dl", (.05, .5, .6), (x, 2.0, 2.68), wood, .005)
box("mon", (.62, .04, .38), (1.75, 2.15, 3.3), dark, .01)
box("seat", (.4, .4, .08), (1.75, 1.35, 2.78), soft, .03)
box("sbk", (.38, .06, .45), (1.75, 1.2, 3.05), soft, .03)
lathe("cst", [(0, 2.4), (.2, 2.4), (.03, 2.45), (.03, 2.76), (0, 2.76)], dark, 24, "z", (1.75, 1.35, 0))
# windows on the back wall
for x, z in ((-1.05, 3.55), (2.65, 1.3), (2.55, 3.6)):
    if x == 2.65: continue
    box("win", (.5, .04, .62), (x, 2.44, z), glass, .01)
recalc()
for o in bpy.data.objects:
    if o.name.startswith("gable"):
        pass
cam = camera((-3.4, -21, 6.35), (.86, 1.0, 2.3), ortho=9.75)
lamps = {}
def scene(name, sky, power, key, keyc, inner, innerc, gain):
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o)
    world(sky, power)
    area((-8, -9, 11), (0, 0, 2), 4, key, keyc)
    area((7, -8, 4), (0, 0, 2), 5, key * .3, keyc)
    for n, (x0, x1, z0, z1) in rooms.items():
        k = gain.get(n, 1)
        area(((x0 + x1) / 2, .9, z1 - .2), ((x0 + x1) / 2, 1.3, z0), 1.0, inner * k * (x1 - x0) / 2.6, innerc)
    render(f"{out}/house_{name}.png")
scene("cold", (.45, .62, .85), .30, 520, (.62, .8, 1), 34, (.18, .45, 1), {"Office": 1.7, "Bedroom": 1.4, "Basement": .9})
scene("mild", (.95, .97, 1), .62, 900, (1, .98, .95), 26, (1, .95, .9), {})
scene("hot", (1, .72, .6), .36, 700, (1, .78, .62), 36, (1, .17, .05), {"Office": 1.8, "Bedroom": 1.5, "Basement": .5})
info = {"vents": {n: project((x, .5 if z < 1 and z > 0 else (1.25 if z < 0 else 2.0), z + (.06 if z > 0 else -.1))) for n, (x, z) in vents.items()},
        "rooms": {n: [project((x0, 0, z1)), project((x1, 0, z0))] for n, (x0, x1, z0, z1) in rooms.items()},
        "duct": [project((-2.4, 1.0, -.44)), project((2.4, 1.0, -.44))], "furnace": project((.55, .9, -1.0)), "cond": project((4.05, .7, 0)), "thermo": project((.05, 2.4, 1.3))}
json.dump(info, open(f"{out}/house.json", "w"))
