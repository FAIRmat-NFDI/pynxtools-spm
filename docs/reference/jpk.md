# Data from JPK instruments

The reader converts JPK AFM image scans (`.jpk`) into the
[NXafm](https://fairmat-nfdi.github.io/nexus_definitions/classes/contributed_definitions/NXafm.html){:target="_blank" rel="noopener"}
application definition. JPK instruments (e.g. the __NanoWizard__ series) are now sold by Bruker
as "Bruker JPK".

## Supported formats and versions

| Technique | Extension | Software | Tested versions | Formatter | Default config |
| --- | --- | --- | --- | --- | --- |
| `AFM` | `.jpk` | JPK SPM software (read with [gwyddionpy](https://pypi.org/project/gwyddionpy/){:target="_blank" rel="noopener"}) | `6.4.22`, `6.1.176` (NanoWizard 3) | `JpkJpkAFM` | `configs/jpk/jpk_jpk_afm.json` |

If no config file is passed on the command line, the default config shipped with the package
is used.

Force files (`.jpk-force`, `.jpk-force-map`, `.jpk-qi-data`) are not supported. They are ZIP
archives with a different layout.

The reader knows from the file extension which parser to use, so the ELN does not need to
say anything about the software. Each `.jpk` file also stores the version of its file format, e.g.
`6.4.22`, and the reader reads it from the file.

You can still give `vendor: jpk` and the version as `model` under
`INSTRUMENT[instrument]/software` in the ELN file. In that case, the reader checks them against
the file. If they do not match, the reader logs a warning. The conversion still works, and the ELN
values are written to the NeXus file as you gave them.

## `.jpk` data (AFM)

A `.jpk` image file is a TIFF file:

- __Page 0__ is a small preview image. Its tags hold the scan settings: start and end time,
  scan frame, feedback mode, set point and gains.
- __Pages 1 to N__ hold one channel each, in one scan direction, e.g. `Height` and
  `Height (retrace)`.

The images are read with [gwyddionpy](https://pypi.org/project/gwyddionpy/){:target="_blank" rel="noopener"}
(the `jpkscan` importer of [Gwyddion](http://gwyddion.net/){:target="_blank" rel="noopener"}).
The JPK settings sit in private TIFF tags, which the parser reads with
[tifffile](https://pypi.org/project/tifffile/){:target="_blank" rel="noopener"}, because gwyddionpy
keeps only a short summary of them. Both happen in
[`src/pynxtools_spm/parsers/jpk_jpk.py`](https://github.com/FAIRmat-NFDI/pynxtools-spm/blob/main/src/pynxtools_spm/parsers/jpk_jpk.py){:target="_blank" rel="noopener"}
(class `JpkJpk`).

Try it with the files in the
[GitHub folder](https://github.com/FAIRmat-NFDI/pynxtools-spm/tree/main/tests/data/jpk/afm/jpk_descrb_nx_dt_down){:target="_blank" rel="noopener"}.

```console
pynx convert --nxdl NXafm --reader spm --output output.nxs eln_data.yaml save-2024.07.26-17.06.47.452.jpk config.json
```

Without a config file, the default config is used:

```console
pynx convert --nxdl NXafm --reader spm --output output.nxs eln_data.yaml save-2024.07.26-17.06.47.452.jpk
```

The ELN file must set `experiment_technique: AFM`.

### Behaviors specific to the `.jpk` format

!!! note "One `.jpk` file holds many channels and both scan directions"
    Each channel is stored for the trace and the retrace pass, e.g. `/Height/data` and
    `/Height (retrace)/data`. One `.jpk` file is converted into one NeXus file with several
    `NXdata` groups. With the default config these are `height_trace`, `height_retrace`,
    `height_measured_trace`, `height_measured_retrace`, `vertical_deflection_trace`,
    `vertical_deflection_retrace`, `lateral_deflection_trace`, `lateral_deflection_retrace`,
    `error_signal_trace`, `error_signal_retrace`, `cafm_current_trace` and
    `cafm_current_retrace`.

!!! note "Scan speed and scan angle"
    `scan_speed_x` is the tip speed along a line, `2 × Grid_uLength × line rate`. JPK
    defines the line rate as "1/time for both trace and retrace"
    ([NanoWizard User Manual 6.0](https://afmhelp.com/docs/manuals/nanowizard_manual-6.0c.pdf){:target="_blank" rel="noopener"},
    p. 77). The line rate is Gwyddion's "Scan Rate", `Scanrate_Frequency / Scanrate_Dutycycle`
    (0.3 Hz in the test file, so 15 µm/s for a 25 µm frame). `scan_angle_x` comes from
    `Grid_Theta`, in radians. The scan time is not written, because `NXafm` has no field for
    the duration of a mesh scan; `start_time` and `end_time` give it.

!!! note "Calibration slots"
    Each channel stores raw integers and a list of *calibration slots*. A slot turns the raw
    values into one unit: `value = raw * multiplier + offset`. The image is written in the
    default slot of the channel, which gwyddionpy already applies. The slots are kept under
    `/<Channel>/header/Slots/<slot>`.

!!! note "The `/CHANNEL/` placeholder"
    Every channel repeats the same scan settings of page 0. The config reads them through the
    placeholder `/CHANNEL/` (e.g. `/CHANNEL/header/Scan/Grid_uLength`), which the formatter
    replaces with the name of the first channel. See the
    [`.flt` section of the Bruker page](bruker.md#behaviors-specific-to-the-flt-format) for the
    same idea.

!!! note "Start and end time"
    `start_time` and `end_time` come from `StartDate` and `EndDate`, written like
    `2024-07-26 17:06:47.452 CEST`. The zone abbreviation is dropped, because abbreviations are
    not unique; only `UTC` and `GMT` are kept, as `+00:00`. Set the time zone with the
    `timezone` key of the ELN file, e.g. `Europe/Berlin`. A warning is given when that zone has
    a different abbreviation on that date.

!!! note "Scan region, axes and scan direction"
    JPK stores the lower-left corner of the scan frame, and the reader turns it into the centre.
    How the raw keys build the scan region, and how the image orientation and the scan direction
    are decided, is described in
    [Scan region in JPK `.jpk`](../explanation/scan-region/jpk.md).

## Related pages

- [Scan region, axes and scan direction](../explanation/scan-region-conventions.md)
- [Scan region in JPK `.jpk`](../explanation/scan-region/jpk.md)
- [Supported vendor files and formats](../explanation/reader-orchestra.md#supported-vendor-files-and-formats)
- [Work with Reader](../how-to-guides/work-with-reader.md)
- [Use Reader from Command Line](standalone-usage.md)
- [gwyddionpy](https://pypi.org/project/gwyddionpy/){:target="_blank" rel="noopener"}, which reads the `.jpk` images
