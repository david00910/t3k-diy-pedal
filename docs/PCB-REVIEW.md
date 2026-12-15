# v1.1 PCB review in the KiCad GUI

The v1.1 parts (C12, C14, C15, C16, R16–R21, JP1, the moved C1) were placed and routed by
script on hand-picked positions and hand-picked track paths; no autorouter was used. From the
command line the board already passes:

- the netlist check (`tools/check_netlist.py`): 0 errors;
- ERC: 0 errors, 0 warnings (with the 6 exclusions inherited from upstream);
- the spec DRC command: exit code 0;
- DRC with `--severity-all --schematic-parity`: 0 violations, 0 unconnected pads and 15 parity
  warnings, every one of them also reported for the upstream board against its own schematic.

What is left for a human: one hardware decision (C5, below), then a look at the board in the GUI,
a parity check with F8 and a DRC run, all on the garage machine. Nothing in the steps below
changes the board unless you decide to.

## 1. Decide C5 before ordering parts

C5 sits under the Daisy Seed (left side, next to C2). The Seed is plugged into tall female headers,
so its bottom is about 10–11 mm above the PCB: 8.5 mm of female header plus the plastic spacer of
the Seed's own pins. The project's 3D model puts it at 10.1 mm.

The 2.2 µF / 63 V film box the spec suggests (WIMA MKS2, 5 mm pitch) is about **13 mm tall**, so it
will not fit under the module. The KiCad 3D view will not warn you: its C5 model is a generic box,
not the real part height.

Measure first: plug the Seed (or any header pair of the same type) into the socket and measure the
gap between the PCB and the module's underside. Then pick one:

| Option | Height | Bass loss into the power amp (R8 100k in parallel) | Notes |
| --- | --- | --- | --- |
| **1 µF Kemet box, the same part as C4 (recommended)** | 10 mm max | 22k load: −0.76 dB at 20 Hz, −0.05 dB at 82 Hz. 10k load: −2.4 dB at 20 Hz, −0.19 dB at 82 Hz | Already in the BOM for C4; upstream used it for C5 too. Fits with about 1 mm to spare. |
| 2.2 µF film, ≤ 10 mm tall, 5 mm pitch | – | 22k: −0.17 dB at 20 Hz | None found at 63 V. Worth a look if you find one. |
| 2.2 µF radial X7R MLCC, 50 V, 5 mm pitch | ~5 mm | same as the film part | Only a few volts across it, so its distortion is negligible, but it is not the film part the spec asks for. |
| WIMA 2.2 µF as specified | ~13 mm | 22k: −0.17 dB at 20 Hz | Only if the measured gap is at least 13.5 mm. |

The low E of a guitar is 82 Hz, so the 1 µF part loses nothing audible with the 22k input
impedance the spec assumes. `hardware/pcb/bom.csv` notes the height limit on the C5 line.

## 2. Install KiCad 10 on the garage machine (Ubuntu 22.04)

The board files are KiCad 10 format; KiCad 6, 7, 8 or 9 cannot open them.

```bash
sudo apt install software-properties-common
sudo add-apt-repository --yes ppa:kicad/kicad-10.0-releases
sudo apt update
sudo apt install kicad kicad-packages3d
kicad-cli version
```

`kicad-cli version` should print 10.0.x. `kicad-packages3d` is the standard 3D model library,
about 3.3 GB installed; without it most parts are missing from the 3D view (the Daisy Seed, jacks,
pots and LEDs come from the repo itself).

If KiCad starts in Hungarian and you want the menu names below to match:
**Preferences → Set Language → English**, then restart KiCad.

## 3. Get the branch

```bash
git clone https://github.com/david00910/t3k-diy-pedal.git
cd t3k-diy-pedal
git checkout v1.1-analog
```

No submodules or extra libraries are needed for the hardware: the symbols, footprints and the
custom 3D models are in `hardware/pcb/`.

## 4. Open the project

1. Start KiCad, then **File → Open Project...** and pick `hardware/pcb/nam-pedal-diy.kicad_pro`.
2. In the project window, double-click `nam-pedal-diy.kicad_pcb` to open the PCB editor.
3. The board title ("T3K DIY Pedal") uses the Helvetica Neue font. If it is not installed, KiCad
   draws it from the copy cached in the file; a warning about the font can be ignored.

## 5. Parity check: Update PCB from Schematic (F8)

This confirms that the board matches the schematic. It should find nothing to change.

1. In the PCB editor: **Tools → Update PCB from Schematic...** (or press **F8**).
2. In the dialog, make sure **Delete footprints with no symbols** is **unchecked** (it would
   delete the logos and the artwork). Leave **Replace footprints with those specified by symbols**
   unchecked as well. Keep the other options at their defaults.
3. Read the message list. Expected:
   - no lines about adding, removing or changing footprints, values or nets;
   - warnings about pins without a pad are fine. They come from jack and switch symbol pins the
     footprints do not have: J2 R/RN/SN, J3 R/RN/SN/TN, J8 pin 3, SW1 MP, SW2 pin 1. Upstream
     has the same ones.
4. Press **Close**, not **Update PCB**.

If the list shows any change, stop and send a screenshot of the dialog.

## 6. Look at the board (2D)

Useful controls:

- **Edit → Find** (Ctrl+F): type a reference such as `C5` to jump to a part.
- The **Appearance** panel on the right, **Layers** tab: the eye icons show and hide layers.
  Hiding F.Cu and B.Cu shows the inner layers (In1.Cu is the GND plane, In2.Cu carries the
  VREF run). **View → Zoom to Fit** (Home) brings the whole board back.
- **Inspect → Measure Tool** (Ctrl+Shift+M) measures distances.
- Hover a track and press **`** (the key left of 1) to highlight its net; **Esc** clears it.

What to check, against the layout guidelines of the spec (section 9.7):

| Guideline | On this board |
| --- | --- |
| U1, C1, R1, R2, C2 near the input jack | J2 (input) is at the left edge. C2 and R1 are close to it, at their upstream spots; R2 is further right. **U1 stays at its upstream spot under the right half of the Seed**: there is no free area near the jack. C1 sits about 6 mm from U1 pin 3, at the op-amp end of the input track. |
| C9 at U1 pin 8 | C9 is right of U1, about 5 mm from pin 8. |
| C15, C16 near R2/R5 | C16 (100n) is next to R2, a few millimetres from R5. **C15 (47µ) is at the top edge**: as an electrolytic it is too tall to go under the Seed. The 100n C16 does the high-frequency decoupling next to the bias resistors. |
| Analog section away from USB/digital | All new parts are on the analog side, as upstream. |
| Continuous GND plane on layer 2 | In1.Cu is solid GND. The long VREF run to R5 goes on In2.Cu so that In1.Cu stays unbroken. Five GND stitching vias were removed where new parts and tracks needed the space. |
| JP1 accessible | JP1 is at the top right, outside the Seed outline, with a "PAD" label. It can be set with the Seed installed. |
| R18 usable as 0 Ω or a wire link; C14 not fitted | R18 is a normal axial footprint; fit a 0 Ω resistor or a wire. C14 has a footprint but is DNP (its value is hidden on the silkscreen, as is C15's). |
| Board shape (1590XX) | Unchanged from upstream. |

Other changes to know about: the C3 callout arrow on the silkscreen was removed to make room for
R19 and C15, and the unused +5V net is gone.

## 7. 3D view

**View → 3D Viewer** (Alt+3). Rotate with the left mouse button, zoom with the wheel. For a nicer
picture: the **Render current view using Raytracing** button in the 3D viewer's toolbar. Check that nothing obviously collides with
the Seed, but remember the C5 caveat from section 1: the 3D model is not the real part height.

## 8. Design Rules Checker

1. **Inspect → Design Rules Checker**.
2. Tick **Test for parity between PCB and schematic** and **Refill all zones before performing
   DRC**.
3. Press **Run DRC**. Expected:
   - **Violations (0)**;
   - **Unconnected Items (0)**;
   - **Schematic Parity (15)**: 2 duplicate footprints and 3 extra footprints (the logos and
     artwork: footprints with no reference or `REF**`), and 10 "no pad" warnings for the jack and switch pins listed in
     section 5. Upstream has the same 15.
4. Close the DRC window. Refilling the zones may mark the board as modified even though nothing
   changed. When you close the PCB editor and KiCad asks to save, choose **Discard Changes** unless
   you edited something on purpose.

If git afterwards shows only `hardware/pcb/nam-pedal-diy.kicad_prl` as changed, that is just the
view state (zoom, visible layers): `git checkout -- hardware/pcb/nam-pedal-diy.kicad_prl`.

## 9. If you change anything

1. Save the board (**File → Save**, Ctrl+S).
2. Run the DRC again (section 8) and the spec's command from the repo root:
   `kicad-cli pcb drc --exit-code-violations -o drc.rpt hardware/pcb/nam-pedal-diy.kicad_pcb`
   (exit code 0 means clean; delete `drc.rpt` afterwards).
3. Regenerate the Gerbers, the drill files and the zip with the commands in `hardware/README.md`
   (the zip holds the 27 files of `hardware/pcb/gerbers/`, flat).
4. Commit with a message saying what moved and why, then push the branch.

## 10. Command-line equivalents

From the repo root, with `kicad-cli` 10 on the PATH:

```bash
# netlist check against the spec
kicad-cli sch export netlist --format kicadsexpr -o /tmp/v11.net hardware/pcb/nam-pedal-diy.kicad_sch
python3 tools/check_netlist.py /tmp/v11.net

# ERC
kicad-cli sch erc --exit-code-violations -o /tmp/erc.rpt hardware/pcb/nam-pedal-diy.kicad_sch

# DRC as the spec runs it, then with every severity and the parity test
kicad-cli pcb drc --exit-code-violations -o /tmp/drc.rpt hardware/pcb/nam-pedal-diy.kicad_pcb
kicad-cli pcb drc --severity-all --schematic-parity -o /tmp/drc-all.rpt hardware/pcb/nam-pedal-diy.kicad_pcb
```

## Why the layout was not redone by hand in the GUI

The spec asks the user to update the PCB in the GUI. Placing eleven parts and routing about twenty
tracks by hand is roughly eighty dialog and mouse steps for someone new to KiCad, with plenty of
room for a misplaced via or a track too close to a pad. The scripted layout already passes DRC and
the parity test, so the GUI steps above are a review: if something looks wrong, move it, then follow
section 9. A full manual re-layout is still possible: delete the new parts' tracks, press F8 to
pull in any missing footprints, place them by the table in section 6 and route with **Route →
Single Track** (X), running DRC after each net.
