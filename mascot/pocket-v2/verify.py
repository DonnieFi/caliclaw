"""Check the released mesh files, independent of the CAD construction parameters."""
import argparse
import hashlib
import json
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh
from shapely import build_area, get_parts
from shapely.geometry import LineString, MultiLineString, Polygon, box
from shapely.ops import unary_union

from build import COUPON, NAME, validate_cad


def require(ok, message):
    if not ok:
        raise ValueError(message)


def close(actual, expected, message):
    require(np.allclose(actual, expected, atol=1e-4, rtol=0), f"{message} ({actual})")


def section(mesh, coordinate, axis=2):
    """Section the mesh in the other two coordinates, preserving recesses."""
    normal = np.eye(3)[axis]
    lines = trimesh.intersections.mesh_plane(mesh, normal, coordinate * normal)
    edges = np.delete(lines, axis, axis=2).round(5)
    filled = build_area(MultiLineString(edges.tolist()))
    require(not filled.is_empty and filled.is_valid, f"Bad section at {coordinate}")
    return filled


def check(path, full):
    mesh = trimesh.load_mesh(path, process=True)
    size = [44, 38, 29] if full else [24, 13.2, 4.8]
    close(mesh.extents, size, "Size in mm")
    close(mesh.bounds[0, 2], 0, "Bed height")
    require(mesh.is_volume and mesh.is_watertight and mesh.is_winding_consistent,
            "Open mesh, nonpositive volume or reversed face")
    require(len(mesh.split(only_watertight=False)) == 1 and mesh.euler_number == 2,
            "Expected one closed shell without handles")
    require(mesh.unique_faces().all() and mesh.area_faces.min() > 1e-6,
            "Duplicate or degenerate face")

    z = mesh.triangles_center[:, 2]
    downward = mesh.face_normals[:, 2] < -np.sqrt(.5) - 1e-5
    bed = unary_union([Polygon(t[:, :2]) for t in mesh.triangles[downward & (z < 1e-5)]])
    require(bed.geom_type == "Polygon", "Disconnected bed contact")
    close(bed.area, 537.68 if full else 212.16, "Contact area")

    # Only the belly, smile and eyes may exceed a 45 degree overhang.
    expected = {3: 42, 18: 5.76, 22: 7.2} if full else {3: 42}
    roofs = downward & (z > 1e-5)
    close(mesh.face_normals[roofs, 2], -1, "Unexpected steep ramp")
    require(set(np.round(z[roofs], 4)) == set(expected), "Unexpected roof")
    for height, area in expected.items():
        faces = roofs & np.isclose(z, height)
        close(mesh.area_faces[faces].sum(), area, f"Roof area at {height} mm")
        if height == 3:
            tris = mesh.triangles[faces].reshape(-1, 3)
            close(tris.min(axis=0), [-3, -6.8, 3], "Bridge start")
            close(tris.max(axis=0), [3, .2, 3], "Bridge end")

    # Measure the clear opening at a cross section through both front feet.
    front = section(mesh, -6, axis=1)
    for h, half in ((.1, 4), (1.9, 4), (2.5, 3.5), (2.9, 3.1)):
        opening = LineString([(-5, h), (5, h)]).difference(front)
        require(opening.geom_type == "LineString", "Obstruction between the feet")
        close(opening.bounds, [-half, h, half, h], "Belly lead-in")

    count = round(size[2] / .2)
    previous = None
    over = []
    for i in range(count):
        layer = section(mesh, (i + .5) * .2)
        if previous is not None:
            for part in get_parts(layer):
                require(part.intersection(previous).area > 1e-5, f"Floating island at layer {i+1}")
            # At .20 mm, a 45 degree ramp grows .20 mm per layer. Use a
            # .0001 mm tolerance for STL coordinates and polygon rounding.
            extra = layer.difference(previous.buffer(.2001, quad_segs=64))
            if extra.area > 1e-6:
                over.append(i+1)
        if i == 109:
            require(len(get_parts(layer)) == 5, "Expected body and four distinct tips")
        previous = layer
    require(over == [round(h / .2) + 1 for h in expected], f"Check overhangs on layers {over}")
    report = dict(
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(), size_mm=size,
        triangles=len(mesh.faces), volume_mm3=round(float(mesh.volume), 4),
        closed_solids=1, bed_contact_patches=1, bed_area_mm2=round(bed.area, 2),
        sections_at_0_20_mm=count, floating_islands=0, roof_layers=over,
        toe_gap_mm=8, flat_belly_roof_mm2=42, bridge_span_mm=6, belly_z_mm=3,
    )
    if full:
        # Probe between the arms without including either claw in the caliper reading.
        upper = section(mesh, 25.1).intersection(box(-11, -12, 11, 12))
        close(upper.bounds, [-10, -8, 10, 8], "Upper body flats")
        face = section(mesh, -7.5, axis=1)
        eyes = [box(x-1.5, 19, x+1.5, 22) for x in (-5, 5)]
        for x, eye in zip((-5, 5), eyes):
            require(face.intersection(eye).area < 1e-5, "Blocked eye")
            cavity = box(x - 1.5, -8, x + 1.5, -6.8)
            band = box(x - 2, -8, x + 2, -6.3)
            recess = band.difference(section(mesh, 20.5))
            require(cavity.symmetric_difference(recess).area < 1e-5, "Eye width or depth")
        # Compare both jaw cross sections away from their front and back bevels.
        gaps = []
        for lo, hi in ((-23, -11), (11, 23)):
            tips = get_parts(front.intersection(box(lo, 19.5, hi, 29)))
            require(len(tips) == 2, "Fused or missing tip")
            gaps.append(round(tips[0].distance(tips[1]), 4))
        close(gaps, [2.4042, 2.4042], "Opposing tip faces")
        # Each arm grows 1 mm horizontally for 1 mm of height here.
        for h in (8.2, 10.2, 12.2):
            line = front.intersection(LineString([(-23, h), (23, h)]))
            close(line.bounds, [-h-3.4, h, h+3.4, h], "45 degree arms")
        cheek = LineString([(-12, 20.2), (12, 20.2)]).difference(front)
        spaces = sorted((p.bounds for p in get_parts(cheek)))
        close(spaces, [(-11.6, 20.2, -10, 20.2), (10, 20.2, 11.6, 20.2)],
              "Jaw to cheek clearance")
        for y, top in ((10, 13), (14, 10), (18, 7), (21, 4), (26, 2.4)):
            close(section(mesh, y, axis=1).bounds[3], top, "Tail step height")
        report.update(tip_gaps_at_y_minus_6_mm=gaps, body_flats_mm=[20, 16],
                      jaw_to_cheek_mm=1.6, arm_incline_deg=45,
                      tail_plateaus_mm=[13, 10, 7, 4, 2.4])
    return report, mesh


def verify(directory):
    full, model = check(directory / (NAME + ".stl"), True)
    test, coupon = check(directory / (COUPON + ".stl"), False)
    # The test piece must reproduce the front of the same model at every layer.
    for i in range(24):
        height = (i + .5) * .2
        original = section(model, height).intersection(box(-14, -12, 14, 3.6))
        require(original.symmetric_difference(section(coupon, height)).area < .001,
                f"Test piece differs on layer {i+1}")
    step = directory / (NAME + ".step")
    cad = cq.importers.importStep(str(step))
    validate_cad(cad)
    require(abs(cad.val().Volume() - model.volume) < .01, "STL / STEP volume mismatch")
    return {NAME: full, COUPON: test, "step_volume_mm3": round(cad.val().Volume(), 4)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path(__file__).resolve().parent)
    print(json.dumps(verify(parser.parse_args().directory), indent=2))
