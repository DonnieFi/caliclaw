"""Build Pocket CaliClaw v2 and its optional bridge coupon with CadQuery 2.7.

The origin is on the bed directly below the body centre. The face looks
towards -Y, the fan is on +Y, and all dimensions are in millimetres.
Derived from donniefi's Pocket v1 design. See the accompanying BSD license.
"""
import argparse
from math import sqrt
from pathlib import Path

import cadquery as cq

NAME = "CaliClaw_Pocket_v2"
COUPON = "CaliClaw_Belly_Check_v2"

# The body and the arm roots share their X and Y dimensions. To change their
# interface, edit body() and pincer() together.
EYE_CENTRES = (-5, 5)
EYE_SIZE = 3
EYE_DEPTH = 1.2
BRIDGE_SPAN = 6
BELLY_Z = 3
TOE_GAP = 8
WINDOW_DEPTH = 7


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY", origin=(x0, y0, z0)).box(
        x1 - x0, y1 - y0, z1 - z0, centered=False
    )


def front(points, y0, y1):
    """Profile seen from the face. The normal to XZ points towards -Y."""
    return cq.Workplane("XZ", origin=(0, y1, 0)).polyline(points).close().extrude(y1 - y0)


def plan(points, height):
    return cq.Workplane("XY").polyline(points).close().extrude(height)


def clipped(x0, x1, y0, y1, c):
    """Rectangle with cropped corners. The flats are the measuring surfaces."""
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c),
            (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


def planar_loft(*rings):
    """Join equal-sided sections with planar faces, including in the STEP file."""
    def face(points):
        return cq.Face.makeFromWires(cq.Wire.makePolygon(points, close=True))

    levels = [[(x, y, z) for x, y in profile] for z, profile in rings]
    faces = [face(levels[0][::-1]), face(levels[-1])]
    for lower, upper in zip(levels, levels[1:]):
        for i in range(len(lower)):
            faces.append(face([lower[i-1], lower[i], upper[i], upper[i-1]]))
    solid = cq.Solid.makeSolid(cq.Shell.makeShell(faces))
    return cq.Workplane(obj=solid)


def body():
    shell = planar_loft(
        (3, clipped(-8.8, 8.8, -6.8, 6.8, .6)),
        (4.4, clipped(-10, 10, -8, 8, 1.4)),
        (27.8, clipped(-10, 10, -8, 8, 1.4)),
        (29, clipped(-8.8, 8.8, -6.8, 6.8, .6)),
    )
    half = EYE_SIZE / 2
    for x in EYE_CENTRES:
        shell = shell.cut(box(x - half, x + half, -9, -8 + EYE_DEPTH, 19, 19 + EYE_SIZE))
    smile = [(-2.4, 18), (2.4, 18), (2.4, 16.6), (1.2, 15.4),
             (-1.2, 15.4), (-2.4, 16.6)]
    return shell.cut(front(smile, -9, -6.8))


def feet():
    # The inset midsole and the rear web link every toe to the tail on layer one.
    sole = plan(clipped(-8.8, 8.8, -6.8, 7.8, .6), 3.4)
    inner = TOE_GAP / 2
    toe = planar_loft(
        (0, clipped(inner, 12, -9.6, -1.6, 1.2)),
        (1, clipped(inner, 12, -9.6, -1.6, 1.2)),
        (3.6, clipped(inner, 10.2, -8.4, -2.6, 1)),
    )
    for part in (toe, toe.mirror("XZ")):
        sole = sole.union(part).union(part.mirror("YZ"))
    # 8 mm entry, 1 mm lead-ins and a 6 mm bridge 3 mm above the bed.
    half = BRIDGE_SPAN / 2
    start = BELLY_Z - (inner - half)
    if not (0 < half < inner and 0 < start < BELLY_Z <= 3):
        raise ValueError("The 45 degree lead-ins must fit under the body.")
    window = [(-inner, -1), (inner, -1), (inner, start),
              (half, BELLY_Z), (-half, BELLY_Z), (-inner, start)]
    # The 6.8 mm offset is the flat front of the sole. Snap the back wall
    # to six decimal places to avoid roundoff changing triangle order.
    return sole.cut(front(window, -11, round(WINDOW_DEPTH - 6.8, 6)))


def pincer():
    # Lower arm has a true 45 degree outer face. Each finger grows from the palm.
    arm = front([(8, 6.6), (10, 6.6), (16.2, 12.8), (16.2, 14.2),
                 (12, 15.8), (10, 13.8), (8, 13.8)], -6.6, -1)
    # From wrist around the long outer hook, into the notch, then back
    # along the short jaw. Opposing 45 degree tip faces leave ~2.4 mm.
    outline = [
        (12.4, 11.8), (15, 11.8), (22, 18.8), (22, 22.8),
        (21, 25.0), (18.2, 27.8), (16.6, 27.8), (15.4, 26.6),
        (15.4, 25.6), (18.0, 23), (18.4, 21.8), (18.4, 19.8),
        (17.4, 18.8), (16.0, 18.8), (15.0, 19.8), (15.8, 21),
        (15.8, 21.8), (14.6, 23), (13.4, 23), (11.6, 21.2),
        (11.6, 14.4),
    ]
    palm = front(outline, -10, -3)
    palm = palm.faces("|Y").edges().chamfer(.6)
    # Take material off the back at the tips so the notch reads at an angle.
    taper = (cq.Workplane("YZ").polyline([(-3, 18), (-.2, 18),
                (-.2, 30), (-6, 30)]).close().extrude(25))
    palm = palm.cut(taper)
    # Project the palm towards the viewer without a horizontal shelf below it.
    relief = (cq.Workplane("YZ").polyline([(-11, 10), (-6.4, 10),
                (-6.4, 11.8), (-11, 16.8)]).close().extrude(25))
    # Limit x-y as the wrist grows out and forward. The meeting line of
    # two 45 degree planes would otherwise move diagonally by 0.28 mm
    # in a 0.20 mm layer. This third plane gives the palm a broad facet.
    diagonal = cq.Plane(origin=(0, 0, 0), xDir=(1, -1, 0), normal=(-1, -1, 0))
    limit = [(9.8 / sqrt(2), 0), (40, 0), (40, 30), (39.8 / sqrt(2), 30)]
    corner = cq.Workplane(diagonal).polyline(limit).close().extrude(32, both=True)
    return arm.union(palm.cut(relief).cut(corner))


def tail():
    # Heights descend by 3 mm. Keep real flats on the four shell segments.
    result = None
    for y0, y1, w, z in [(6.6, 12, 12, 13), (11, 16, 10, 10),
                         (15, 20, 8, 7), (19, 23, 6, 4)]:
        step = plan(clipped(-w / 2, w / 2, y0, y1, .6), z)
        step = step.faces(">Z").edges().chamfer(.4)
        result = step if result is None else result.union(step)
    fan = plan([(-3, 21), (3, 21), (7.8, 24.2), (8.2, 26.4),
                (7.4, 27.2), (4.4, 27.2), (3.8, 24.6), (2.6, 24.6), (2.2, 28),
                (-2.2, 28), (-2.6, 24.6), (-3.8, 24.6), (-4.4, 27.2), (-7.4, 27.2),
                (-8.2, 26.4), (-7.8, 24.2)], 2.4)
    return result.union(fan.faces(">Z").edges().chamfer(.4))


def make():
    claw = pincer()
    return body().union(feet()).union(claw).union(claw.mirror("YZ")).union(tail()).clean()


def coupon(model):
    """Crop the actual front feet and bridge, retaining the rear crossbar."""
    return model.intersect(box(-14, 14, -12, 3.6, -1, 4.8)).clean()


def validate_cad(part):
    if len(part.solids().vals()) != 1 or not part.val().isValid():
        raise ValueError("Expected one valid solid")
    if abs(part.val().BoundingBox().zmin) > 1e-5:
        raise ValueError("Part is off the build plate")


def export(directory):
    directory.mkdir(exist_ok=True, parents=True)
    model = make()
    check = coupon(model)
    for name, part in [(NAME, model), (COUPON, check)]:
        validate_cad(part)
        path = directory / (name + ".stl")
        cq.exporters.export(part, str(path), tolerance=.01, angularTolerance=.1)
        print(f"{path.name}   {part.val().Volume():.3f} mm³")
    step = directory / (NAME + ".step")
    cq.exporters.export(model, str(step))
    restored = cq.importers.importStep(str(step))
    validate_cad(restored)
    if abs(restored.val().Volume() - model.val().Volume()) > .01:
        raise ValueError("The STEP round trip changed the volume")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=Path("out"))
    export(parser.parse_args().output)
