# JPK image scans (`.jpk`)

How the reader turns a JPK AFM image scan into an `NXafm` NeXus file, and why
each choice was made.

| Piece | Where |
|---|---|
| Parser | `parsers/jpk_jpk.py`, class `JpkJpk` |
| Formatter | `nxformatters/jpk/jpk_jpk_afm.py`, class `JpkJpkAFM` |
| Row order of images | `nxformatters/jpk/jpk_base.py`, class `JpkBase` |
| Default config | `configs/jpk/jpk_jpk_afm.json` |
| Tests | `tests/data/jpk/afm/` |

Tested with files from JPK SPM software 6.4.22 and 6.1.176 (NanoWizard 3).
Force files (`.jpk-force`, `.jpk-force-map`, `.jpk-qi-data`) are not covered:
they are ZIP archives with a different layout.

## Convert a file

```bash
pynx convert --reader spm --nxdl NXafm <scan>.jpk eln_data.yaml --output <scan>.nxs
```

Add a `config.json` to the inputs to use your own config instead of the default.
The ELN must set `experiment_technique: AFM`, and `Instrument/software/vendor: jpk`.

## The file format

A `.jpk` image file is a TIFF file:

- **Page 0** is a small preview image. Its tags also hold the scan settings:
  start and end time, scan frame, feedback mode, set point and gains.
- **Pages 1 to N** hold one channel each, in one scan direction, e.g.
  `Height` and `Height (retrace)`.
- JPK writes its settings into private TIFF tags (codes 0x8000 and higher).
  The tag names come from Gwyddion's
  [`jpk.h`](https://github.com/christian-sahlmann/gwyddion/blob/master/modules/file/jpk.h).
- Each channel stores raw integers plus a list of *calibration slots*. A slot
  turns the raw values into one unit: `value = raw * multiplier + offset`.
  Each slot applies to the raw values directly, not to the previous slot.

The parser reads the images through `gwyddionpy`, which already applies the
default slot. It reads the TIFF tags with `tifffile`, because `gwyddionpy` keeps
only a short summary of them.

## Scan frame

JPK describes the scan frame as a grid:

| Tag | Meaning |
|---|---|
| `Grid_x0`, `Grid_y0` | the grid origin: the lower-left corner of the frame |
| `Grid_uLength`, `Grid_vLength` | the frame size along x and y |
| `Grid_Theta` | rotation of the frame, in radians |
| `Grid_Reflect` | the frame is mirrored along y (see Q3) |

NeXus wants the **centre** of the frame as the offset, so:

```text
offset = corner + length / 2
start  = offset - length / 2
end    = offset + length / 2
```

Example (test file): `Grid_x0 = Grid_y0 = -12.5 µm` and the lengths are 25 µm,
so the frame runs from -12.5 to 12.5 µm around the centre 0.

`Grid_Theta` is written as `scan_angle_x` in radians, as
[MechScape](https://github.com/wc-xie/MechScape/blob/main/src/mechscape/io/jpk.py)
and [AFM-Dashboard](https://github.com/PranavSudersan/AFM-Dashboard/blob/master/afm_read.py)
read it; the file stores no unit. A rotated frame (`Grid_Theta` not 0) gives a
warning: the rotation is not applied to the data.

## Image orientation

Every NXdata image has row 0 at the **bottom** and column 0 at the **left**
(see "Image orientation convention" in `tests/README.md`).

- The file stores the row at the grid origin first, which is the bottom row.
- `gwyddionpy` turns it upside down to put the top row first
  ([`jpkscan.c`](https://github.com/christian-sahlmann/gwyddion/blob/master/modules/file/jpkscan.c):
  TIFF row `j` goes to row `height - 1 - j`).
- So `JpkBase` flips the `gwyddionpy` image once more (`np.flipud`).

**Trace and retrace** images are stored in the same left-to-right order, so the
retrace needs no extra flip. Checked on the test file: the two height images
match with a correlation of 0.99 as stored and -0.95 when one is mirrored.

The X and Y axes of each NXdata group are the pixel centres of the frame.

## Scan direction

`independent_scan_axes` lists the fast axis first, then the slow axis:

- **Fast axis:** `X`, without a sign, because the file holds both trace and
  retrace.
- **Slow axis:** from the `Motion` tag: `topDown` gives `-Y`, `bottomUp` gives
  `+Y`, anything else a bare `Y` with a warning (see Q2).

## Times

`start_time` and `end_time` come from `StartDate` and `EndDate`. JPK writes them
like `2024-07-26 17:06:47.452 CEST`.

- The zone abbreviation (`CEST`) is dropped, because abbreviations are not
  unique. Only `UTC` and `GMT` are kept, as `+00:00`.
- The time zone comes from `timezone` in the ELN, e.g. `Europe/Berlin`.
- If that zone has a different abbreviation on that date, a warning is given.

Check on the test file: `EndDate - StartDate` is 948 s, about the time the
256 lines of the scan take at its line rate. So the two keys are the start and
end of the scan.

## Other fields

| NeXus field | Raw key | Note |
|---|---|---|
| `identifier_experiment` | `UniqueID` | written as text; the ID looks like a number but the field is text |
| `scan_mode` | `Feedback_Mode` (e.g. `contact`) | the ELN may give the NXafm wording, e.g. `contact mode` |
| `z_controller/set_point` | `Feedback_Setpoint` | in V |
| `z_controller/K_p`, `K_i` | `Feedback_pGain`, `Feedback_iGain` | no unit |
| `mesh_scan/scan_points_x/y` | tags `0x8046`, `0x8047` | see Q1 |
| `mesh_scan/scan_speed_x` | `Scan Rate` (line rate) | tip speed `2 × Grid_uLength × line rate`, in m/s; see below |

**Scan speed.** JPK defines the line rate as "1/time for both trace and
retrace" ([NanoWizard User Manual 6.0](https://afmhelp.com/docs/manuals/nanowizard_manual-6.0c.pdf),
p. 77), so the tip crosses the frame in half a line period:
`scan_speed_x = 2 × Grid_uLength × line rate`. The line rate is Gwyddion's
`Scan Rate`, `Scanrate_Frequency / Scanrate_Dutycycle`
([`jpkscan.c`](https://github.com/christian-sahlmann/gwyddion/blob/master/modules/file/jpkscan.c)).
In the test file: 0.3 Hz, so 15 µm/s for the 25 µm frame.

**Scan time.** Not written: `NXafm` has no field for the duration of a mesh
scan, and `scan_time_start`/`scan_time_end` of `NXspm_scan_control` give
validation warnings. `start_time` and `end_time` give the duration.

The scan header is the same under every channel, so the config reads it
through a `/CHANNEL/` placeholder that the formatter replaces with the first
channel name.

## Open questions

### Q1: Which tag holds the x point count?

The config reads `0x8046` as x and `0x8047` as y, as
[AFMReader](https://github.com/AFM-SPM/AFMReader/blob/main/AFMReader/default_config.yaml),
[pNanoLocz](https://github.com/Heath-AFM-Lab/pNanoLocz/blob/main/src/utils/file_reader/read_jpk.py)
and [AFM-Dashboard](https://github.com/PranavSudersan/AFM-Dashboard/blob/master/afm_read.py)
do (`Grid_iLength`, fast). Gwyddion does not name these tags. Both test images
are square, so this can't be checked on data. The NXdata axes use the image shape, so they don't depend on it.
A non-square JPK image would settle it.

### Q2: Does the slow axis run downwards?

The file says `Motion: topDown`, so the formatter writes `-Y`. But the recorded
tip start position (`start-position.y`) is `Grid_y0` plus half a pixel, the
centre of the **bottom** row, which points the other way. A JPK manual page on
`Motion`, or a file saved with `bottomUp`, would settle it.

### Q3: How is a reflected grid (`Grid_Reflect`) laid out?

Assumed: a reflected grid runs **downwards** from (`Grid_x0`, `Grid_y0`), so
`Grid_y0` is the top edge and the y offset is `Grid_y0 - Grid_vLength / 2`.
Gwyddion reads the rows of a reflected file in file order (top row first),
which fits this reading. The image flip stays the same.

A warning is given for such files. No test file has `Grid_Reflect` set, so a
reflected file would settle it.

## Test data

| Folder | Config |
|---|---|
| `tests/data/jpk/afm/jpk_dflt_conf_down` | the default config of the package |
| `tests/data/jpk/afm/jpk_descrb_nx_dt_down` | the `config.json` in the folder |

Both use `save-2024.07.26-17.06.47.452.jpk` from
[Zenodo record 17350453](https://doi.org/10.5281/zenodo.17350453) (CC BY 4.0).
