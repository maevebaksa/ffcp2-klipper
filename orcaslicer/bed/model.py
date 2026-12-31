"""Display model in millimetres, centered on the shared print rectangle (X114 Y74).
Approximate plate outline, modeled trim and knobs. This is not a manufacturing drawing.
Run with CadQuery 2.7.0 to regenerate the STL.
"""
from pathlib import Path
from math import cos, sin, pi
import cadquery as cq


def slab(w, h, z, thickness, r, bevel):
    plate = cq.Workplane("XY", origin=(0, 0, z)).rect(w, h).extrude(thickness)
    return plate.edges("|Z").fillet(r).edges("not |Z").chamfer(bevel)


def disk(x, y, z, radius, height):
    return cq.Workplane('XY', origin=(x, y, z)).circle(radius).extrude(height)


# Top of the STL at zero, texture flush with the print plane in the slicer.
sheet = slab(230, 151, -0.9, 0.9, 3, 0.20)
carrier = slab(231, 154, -4.9, 3.9, 4, 0.45)
heater = slab(217, 141, -6.6, 1.6, 5, 0.32)
# Small recessed socket heads and grip details outside the printable rectangle.
sockets = [(x, y) for x in (-107, 107) for y in (-66, 66)]
sheet = sheet.faces(">Z").workplane().pushPoints(sockets).circle(3.55).cutThruAll()
grooves = [(x, i * 4) for x in (-107, 107) for i in range(-3, 4)]
sheet = sheet.faces(">Z").workplane().pushPoints(grooves).slot2D(8, 1.6, 0).cutBlind(-0.55)
pieces = [sheet, carrier, heater]
for x, y in sockets:
    cap = disk(x, y, -0.95, 3.2, 0.85).edges(">Z").chamfer(0.30)
    cap = cap.faces(">Z").workplane(centerOption="CenterOfMass").polygon(6, 3.1).cutBlind(-0.5)
    pieces.append(cap)

# Three leveling screw locations from printer_hw.cfg, relative to the shared center.
for x, y in [(-2, -66), (-62, 69), (48, 69)]:
    pieces.append(disk(x, y, -12.2, 3.7, 5.5))
    rim = []
    for i in range(80):
        radius = (7.6, 8.0, 8.0, 7.6)[i % 4]
        angle = 2 * pi * i / 80
        rim.append((x + radius * cos(angle), y + radius * sin(angle)))
    grip = cq.Workplane('XY', origin=(0, 0, -15.5)).polyline(rim).close().extrude(3.2)
    pieces.extend([grip, disk(x, y, -16.6, 5.2, 1).edges("<Z").chamfer(0.35)])

assembly = cq.Compound.makeCompound([piece.val() for piece in pieces])
assembly.exportStl(str(Path(__file__).with_name("FFCP2.stl")), tolerance=0.08, angularTolerance=0.28)
