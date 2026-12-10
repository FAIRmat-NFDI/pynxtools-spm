# Scan region in JPK `.jpk`

How a JPK `.jpk` image file states the scanned area, and how the reader turns it
into NeXus under [the scan region convention](../scan-region-conventions.md).

## Raw keys

The keys are TIFF tags of page 0. Their names come from Gwyddion's
[`jpk.h`](https://github.com/christian-sahlmann/gwyddion/blob/master/modules/file/jpk.h){:target="_blank" rel="noopener"}.

| Raw key | Meaning | How the reader uses it |
|---|---|---|
| `Grid_x0`, `Grid_y0` | Lower-left corner of the scan frame | Shifted to the centre: `scan_offset_value_x`, `_y` |
| `Grid_uLength`, `Grid_vLength` | Width and height | `scan_range_x`, `_y` |
| tags `0x8046`, `0x8047` | Pixels per line, number of lines (`Grid_iLength`, `Grid_jLength` in third-party readers) | `scan_points_x`, `_y` |
| `Motion` | `topDown` or `bottomUp`, the slow direction | Sign of the slow axis |
| `Grid_Theta` | Rotation of the frame, in radians | `scan_angle_x`; not applied to the data, a warning when not 0 |
| `Grid_Reflect` | The frame is mirrored along y | Changes the offset; a warning when set |

The offset is the centre of the frame:

```text
offset = corner + length / 2
start  = offset - length / 2
end    = offset + length / 2
```

In the test file `Grid_x0 = Grid_y0 = -12.5 µm` and both lengths are 25 µm, so the
frame runs from -12.5 µm to 12.5 µm around the centre 0.

## Image orientation

The file stores the row at the grid origin first, which is the bottom row.
gwyddionpy turns it upside down
([`jpkscan.c`](https://github.com/christian-sahlmann/gwyddion/blob/master/modules/file/jpkscan.c){:target="_blank" rel="noopener"}:
TIFF row `j` goes to row `height - 1 - j`), so the reader flips the image once
more to put the bottom row first.

Trace and retrace images are stored in the same left-to-right order, so the
retrace needs no extra flip. On the test file the two height images correlate
with 0.99 as stored and with -0.95 when one is mirrored.

## Scan direction

The file holds both trace and retrace, so the fast axis stays a bare `X`. The
slow axis comes from `Motion`: `topDown` gives `-Y`, `bottomUp` gives `+Y`, and
any other value a bare `Y` with a warning.

## Evidence

No JPK document defining the `Grid_*` tags was found. The corner reading is
graded **vendor file content**: the file also records where the tip started
the scan, and that point is the bottom-left pixel of the frame.

| Key | Value in the test file | Compared with the grid |
|---|---|---|
| `xy-scanner.tip-scanner.start-position.x` | -12.500 µm | `Grid_x0`, the left edge |
| `xy-scanner.tip-scanner.start-position.y` | -12.451 µm | `Grid_y0` + 48.8 nm, half a pixel (25 µm / 256 / 2) |

If `Grid_x0`, `Grid_y0` were the centre, the tip would start in the middle of
the frame. Gwyddion only stores `Grid_x0`, `Grid_y0` as metadata named
"Origin X" and "Origin Y"; it does not place the image with them.

The file stores no unit for `Grid_Theta`, and Gwyddion does not read it. It is
written in radians, as [MechScape](https://github.com/wc-xie/MechScape/blob/main/src/mechscape/io/jpk.py){:target="_blank" rel="noopener"} and [AFM-Dashboard](https://github.com/PranavSudersan/AFM-Dashboard/blob/master/afm_read.py){:target="_blank" rel="noopener"} read it. Both test files have `-0.0`, so
the unit can't be checked on data.

The pixel counts follow [AFMReader](https://github.com/AFM-SPM/AFMReader/blob/main/AFMReader/default_config.yaml){:target="_blank" rel="noopener"}, [pNanoLocz](https://github.com/Heath-AFM-Lab/pNanoLocz/blob/main/src/utils/file_reader/read_jpk.py){:target="_blank" rel="noopener"} and [AFM-Dashboard](https://github.com/PranavSudersan/AFM-Dashboard/blob/master/afm_read.py){:target="_blank" rel="noopener"}, which all read `0x8046`
as the x (fast) count. Gwyddion does not name these tags.

## Open questions

| Question | What the reader assumes | What would settle it |
|---|---|---|
| Which tag holds the x point count? | `0x8046` is x, `0x8047` is y, as three third-party readers read them. Both test images are square, so this is not checked on data. The `NXdata` axes use the image shape, so they don't depend on it. | A non-square JPK image |
| Is `Grid_Theta` in radians? | Radians, as two third-party readers read it. | A file scanned at a known angle other than 0 |
| Does the slow axis run downwards? | `Motion: topDown` gives `-Y`. But the recorded tip start position (`start-position.y`) is the centre of the __bottom__ row, which points the other way. | A JPK manual page on `Motion`, or a file saved with `bottomUp` |
| How is a reflected grid laid out? | A reflected grid runs downwards from (`Grid_x0`, `Grid_y0`), so the y offset is `Grid_y0 - Grid_vLength / 2`. Gwyddion reads the rows of a reflected file in file order, which fits this. | A file with `Grid_Reflect` set |

## Related pages

- [Scan region, axes and scan direction](../scan-region-conventions.md)
- [Data from JPK instruments](../../reference/jpk.md)
