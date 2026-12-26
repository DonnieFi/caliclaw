# Pocket CaliClaw v2

[Full STL](CaliClaw_Pocket_v2.stl) · [Belly check STL](CaliClaw_Belly_Check_v2.stl) · [Editable STEP](CaliClaw_Pocket_v2.step) · [CadQuery source](build.py)

Each pincer has a long hooked finger and a shorter opposing jaw. The underside of each arm tests a 45° overhang. The belly tests a short bridge between two ledges. That separation makes it easier to tell which feature gave the printer trouble.

[Download the offline review](CaliClaw_Pocket_v2_Review.html?raw=1) and open it in a browser for matched Kessho views and a layer-by-layer comparison. The same file is included in the print pack.

![Pocket v1 and v2 shown in Kessho, with the belly bridge paths below the matching model views](comparison.jpg)

## First print

Use millimetres at 100% and keep the model upright as supplied. Start with your usual PLA temperature and cooling, a 0.4 mm nozzle, 0.20 mm first and subsequent layers, 3 walls, 4 top and 4 bottom layers, 15% infill, and supports off. The comparison used no brim, raft or skirt.

1. **Try the belly check first.** It is the front 24 × 13.2 × 4.8 mm of the model, including the rear wall of the opening. At 0.20 mm, inspect layer 15 for the two ledges and layer 16 for lines crossing left to right. Check the underside for broken strands or droop after the piece cools. Its smaller footprint can change cooling and layer time.
2. **Print the full model.** Look up the outside of the arms for curling. Check for strings between the tips and between each inner jaw and cheek. Compare the small roofs over the eyes with the belly. Inspect the flat tail steps and fan for rough edges or lifting.
3. **Take measurements on the flats.** Place the calipers on the upper body near Z = 25 mm, above the eyes and below the top bevel. Approach the side flats from the rear to clear the claw tips. Confirm any dimensional error on a larger test before changing machine calibration.

## Geometry in millimetres

| Check | Pocket v1 | Pocket v2 |
|---|---:|---:|
| Overall width × depth × height | 36 × 38 × 29 | 44 × 38 × 29 |
| Upper body width × depth | 20 × 16 | 20 × 16 |
| Eye width × height × depth | 3 × 3 × 1.2 | 3 × 3 × 1.2 |
| Front opening at the bed | 10 | 8 |
| Belly underside above bed | 5 | 3 |
| Horizontal belly roof area | 210 mm² | 42 mm² |
| Bed contact | 354 mm² in 3 patches | 537.68 mm² in 1 patch |

The extra 4 mm on each side lets both jaws stand clear of the face. At Y = −6 mm the opposing tips are about 2.4 mm apart diagonally. The inner jaw clears the cheek by 1.6 mm. The four tail steps are 13, 10, 7 and 4 mm tall.

The belly opening narrows from 8 to 6 mm over two 1 mm chamfers starting at Z = 2 mm. The flat ceiling is 6 mm across and 7 mm deep, reducing the horizontal area by 80%. The clear span excludes the extra length the slicer lays down on each ledge.

## Slice comparison

PrusaSlicer 2.9.2 used the same Ender-3 PLA preset and settings above for all three files. Kessho 0.1.0 showed the meshes and the paired toolpaths. Times and material are slicer estimates. **No physical print has been tested.**

| File | First layer over the belly | Time | PLA |
|---|---|---:|---:|
| Pocket v1 | 26 at 5.20 mm · front to back | 59m 44s | 6.58 g |
| Pocket v2 | 16 at 3.20 mm · side to side | 1h 02m 51s | 7.25 g |
| Belly check | 16 at 3.20 mm · side to side | 10m 14s | 1.08 g |

PrusaSlicer flagged floating bridge anchors and low bed adhesion on v1. Neither warning appeared on v2 or the check. Both v2 slices showed 15 long bridge passes spanning the two ledges. Your slicer may pick a different direction. Preview it before printing.

Kessho marked the motion analysis partial because of startup, homing and tool assumptions. It also flagged an unclassified move on v1. Kessho did not accept the `ENDER3BLTOUCH` identifier in CaliClaw’s own profile. A second comparison using that profile directly in PrusaSlicer gave the same stability warnings on v1 and none on either v2 file.

See [verification.json](verification.json) for hashes, geometry checks, slicer settings and parser findings. The pack excludes printer G-code.

## Rebuild or verify

Only the STL is needed to print. For CAD work, import the STEP as one solid or edit [build.py](build.py). The body centre is directly above the origin, the face points towards −Y and the feet sit at Z = 0.

Run these optional commands from this directory with Python 3.12.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python verify.py
python build.py out
python verify.py out
```

[verify.py](verify.py) checks the supplied dimensions, closed meshes, bed contact, bridge areas, jaw gaps, STEP volume and every 0.20 mm section. It compares the cropped test piece with the full model at all 24 layers. These are regression checks for this design. Update the expected measurements if you intentionally change them.

Derived from donniefi’s [Pocket CaliClaw v1](https://www.thingiverse.com/thing:7424671) in the [CaliClaw project](https://github.com/DonnieFi/caliclaw). The original mascot carries the BSD 2-Clause license. The print pack includes the original notice.
