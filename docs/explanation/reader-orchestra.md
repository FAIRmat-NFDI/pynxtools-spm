# SPM Readers

## Scanning Probe Microscopy (SPM)

Scanning Probe Microscopy (SPM) images a material surface at the nanometer or atomic scale with a physical probe. Experiments differ in their environment (e.g. ambient or vacuum), setup, probe–sample interaction, number of probes and actuation modes, to name but a few. This gives many sub-techniques, such as Scanning Tunneling Microscopy (STM), Scanning Tunneling Spectroscopy (STS) and Atomic Force Microscopy (AFM).

Instruments from different companies write their data in different, mostly unstructured, data models and formats. To compare such data, the FAIRmat SPM community has developed [NeXus](https://www.nexusformat.org/) application definitions: [NXspm](https://fairmat-nfdi.github.io/nexus_definitions/classes/contributed_definitions/NXspm.html) as the common base, extended by [NXstm](https://fairmat-nfdi.github.io/nexus_definitions/classes/contributed_definitions/NXstm.html), [NXsts](https://fairmat-nfdi.github.io/nexus_definitions/classes/contributed_definitions/NXsts.html) and [NXafm](https://fairmat-nfdi.github.io/nexus_definitions/classes/contributed_definitions/NXafm.html).

!!! note
    One can use the super application definition [NXspm](https://fairmat-nfdi.github.io/nexus_definitions/classes/contributed_definitions/NXspm.html) for any sub-technique, but the validation of the NeXus data file is not guaranteed.

## The readers

`pynxtools-spm` is a reader plugin of [pynxtools](https://github.com/FAIRmat-NFDI/pynxtools). It contains one reader for each application definition:

| Reader | Application definition |
| --- | --- |
| STS reader | [NXsts](https://fairmat-nfdi.github.io/nexus_definitions/classes/contributed_definitions/NXsts.html) |
| STM reader | [NXstm](https://fairmat-nfdi.github.io/nexus_definitions/classes/contributed_definitions/NXstm.html) |
| AFM reader | [NXafm](https://fairmat-nfdi.github.io/nexus_definitions/classes/contributed_definitions/NXafm.html) |

Each reader turns the data from a raw file, together with the metadata you provide, into a NeXus file. The NeXus file can be stored, searched, analyzed and shared, for example in [NOMAD](https://nomad-lab.eu/nomad-lab/). All readers share a [common structure](./reader-structure.md), so new readers, e.g. for spin-polarized STM, can be added in the same way.

!!! warning
    The config file maps the data model of the raw file to the application definition. Raw files from different vendors or software versions therefore need different config files, and the raw data paths in the config file may need an update for a new type of instrument.

### Supported Vendor Files and Formats
Readers support the following vendor files and formats. The version column refers to the version of the instrument software (or of the file format written by it) that the readers have been tested with; files written by neighboring versions usually work as well, but may need an adapted config file (see the warning above).

| Technique | Vendor | Instrument software (flavor) | Tested version | Extension |
| --- | --- | --- | --- | --- |
| `STS` | [Nanonis](../reference/nanonis.md) | Nanonis SPM control software | Generic 5, Generic 5e | `.dat` |
| `STM` | [Nanonis](../reference/nanonis.md) | Nanonis SPM control software | Generic 5, Generic 5e | `.sxm` |
| `STM` | [Omicron](../reference/omicron.md) | SM4 (read with [gwyddionpy](https://pypi.org/project/gwyddionpy/)) | not version specific | `.sm4` |
| `AFM` | [Nanonis](../reference/nanonis.md) | Nanonis SPM control software | Generic 4 | `.sxm` |
| `AFM` | [Bruker](../reference/bruker.md) | Bruker `SPMLab` (read with [gwyddionpy](https://pypi.org/project/gwyddionpy/)) | `1.00` | `.flt`, written by the instrument as `.FLT` |
| `AFM` | [Bruker](../reference/bruker.md) | Bruker `NanoScope` (read with [gwyddionpy](https://pypi.org/project/gwyddionpy/)) | `9.x` (Dimension Icon) | `.spm` |
| `AFM (force curve)` | [Bruker](../reference/bruker.md) | Bruker `NanoScope` ASCII export | `9.x` (Dimension Icon) | `.spm.txt` |
| `AFM` | [JPK](../reference/jpk.md) | JPK SPM software (read with [gwyddionpy](https://pypi.org/project/gwyddionpy/)) | `6.4.22`, `6.1.176` (NanoWizard 3) | `.jpk` |

The reader chooses the parser by the file extension alone. Every data file also names the software that wrote it and its version, and the reader reads them from the start of the file. If the ELN file gives `software/vendor` or `software/model`, the reader checks them against the file. When they do not match, the reader logs a warning but still converts the file and writes the ELN values as they are. This way, older ELN files keep working.

Each vendor has its own reference page with the supported formats, the default config file, and a runnable conversion command: [Nanonis](../reference/nanonis.md), [Omicron](../reference/omicron.md), [Bruker](../reference/bruker.md), and [JPK](../reference/jpk.md).

The version of a Bruker FLT file is stated in the `[Data Version]` section at the beginning of the file header (`Program=SPMLab` and `Version=1.00`), while the Nanonis generic version denotes the generation of the Nanonis control software, not the `:NANONIS_VERSION:` entry of the file header. The reader compares file extensions case-insensitively, so both `.flt` and `.FLT` are accepted.

The version of a Bruker `NanoScope` file is stated by the `\Version` key at the top of the ASCII header of both `.spm` and `.spm.txt` (`\Version: 0x09400105` in the reference files, i.e. NanoScope 9.x). Note that the two NanoScope formats are not two spellings of the same content: `.spm` is the native binary file of a raster __image__, whereas `.spm.txt` is the ASCII export of a __force ramp__ (force-distance curve) and therefore describes a point measurement rather than a scanned area.

!!! note "One FLT file holds one channel"
    A Bruker `SPMLab` FLT file stores a __single__ channel of a __single__ scan direction, e.g. `B3320_13_061726074638.SIG_TOPO_FRW.FLT` holds the forward (`FRW`) height (`SIG_TOPO`) image, while the backward scan (`BKW`) and the further channels (e.g. `SIG_USER2`) are written as separate files. Therefore one FLT file is converted into one NeXus file, and the channel name of the file (`DataName` in the header, e.g. `Height`) determines the name of the resulting `NXdata` group.

    The FLT header is INI style text, and the image data that follows it is binary. `pynxtools-spm` reads it via the [gwyddionpy](https://pypi.org/project/gwyddionpy/) package (the `spmlabf` importer of [Gwyddion](http://gwyddion.net/)).

!!! note "One `.spm` file holds many channels"
    A Bruker `NanoScope` `.spm` file behaves the other way around: it stores __every__ recorded channel in __both__ scan directions. The parser exposes them as `/<Channel>/forward` and `/<Channel>/backward` (e.g. `/Height_Sensor/forward`, `/Phase/backward`) and lists the available combinations under `/Scan_list`, so one `.spm` file is converted into one NeXus file that contains several `NXdata` groups.

    The `.spm` header is ASCII (the `\Key: value` lines up to `\*File list end`) and the image block that follows it is binary. `pynxtools-spm` reads it via the [gwyddionpy](https://pypi.org/project/gwyddionpy/) package (the `nanoscope` importer of [Gwyddion](http://gwyddion.net/)), the same package it uses for the `.flt` format.

!!! note "A `.spm.txt` file holds one force curve"
    The NanoScope ASCII export stores the extend (`_Ex`) and retract (`_Rt`) halves of a single force ramp as tab-separated columns behind a quoted `"\Key: value"` header. It needs no external reader, and it is curated into a `point_force_scan` group instead of the `mesh_scan` group used for images.

!!! note "One `.jpk` file holds many channels"
    A JPK `.jpk` image file is a TIFF file. Page 0 holds the scan settings, and every further page holds one channel in one scan direction (e.g. `Height` and `Height (retrace)`). One `.jpk` file is converted into one NeXus file with several `NXdata` groups. `pynxtools-spm` reads the images via [gwyddionpy](https://pypi.org/project/gwyddionpy/) and the JPK settings via [tifffile](https://pypi.org/project/tifffile/). JPK force files (`.jpk-force`, `.jpk-force-map`, `.jpk-qi-data`) are not supported.

### Input files

All three readers take the same three input files: a raw data file, a config file and an ELN (Electronic Lab Notebook) file.

#### Raw data file

The raw data file is written by the instrument software, e.g. a `.dat` file for Nanonis STS.

=== "A Nanonis STS Raw Data File (excerpt)"
    <div class="scrollable">
    ```text
    --8<-- "included_file_content/sts/Bias-Spectroscopy00015_20230420.dat"
    ```
    </div>

#### Config file

The config file is a `json` file that maps the data model of the raw file to the application definition (e.g. `NXsts`). First, the parser turns the raw file into a dictionary with slash-separated paths as keys (e.g. `'/Experiment/value': 'bias spectroscopy'`). The config file then says which path fills which NeXus concept. To read and change a config file, see `Config File` in the [Work with Reader](../how-to-guides/work-with-reader.md) guide.

=== "Config File Nanonis (STS)"
    <div class="scrollable">
    ```json
    --8<-- "included_file_content/sts/config.json"
    ```
    </div>
=== "Config File Nanonis (STM)"
    <div class="scrollable">
    ```json
    --8<-- "included_file_content/stm/config.json"
    ```
    </div>
=== "Config File Nanonis (AFM)"
    <div class="scrollable">
    ```json
    --8<-- "included_file_content/afm/config.json"
    ```
    </div>
=== "Config File Bruker (AFM, SPMLab .flt)"
    <div class="scrollable">
    ```json
    --8<-- "included_file_content/bruker_afm/config.json"
    ```
    </div>
=== "Config File Bruker (AFM, NanoScope .spm)"
    <div class="scrollable">
    ```json
    --8<-- "included_file_content/bruker_spm_afm/config.json"
    ```
    </div>
=== "Config File Bruker (AFM force curve, .spm.txt)"
    <div class="scrollable">
    ```json
    --8<-- "included_file_content/bruker_txt_afm/config.json"
    ```
    </div>
=== "Config File JPK (AFM, .jpk)"
    <div class="scrollable">
    ```json
    --8<-- "included_file_content/jpk_afm/config.json"
    ```
    </div>

#### ELN schema file

The ELN schema file is a `yaml` file that describes the metadata of the experiment. It works only in [NOMAD](https://nomad-lab.eu/nomad-lab/). To read and change it, see `ELN Schema File` in the [Work with Reader](../how-to-guides/work-with-reader.md) guide.

=== "ELN Schema File (STS)"
    <div class="scrollable">
    ```yaml
    ---8<-- "included_file_content/sts/sts.scheme.archive.yaml"
    ```
    </div>
=== "ELN Schema File (STM)"
    <div class="scrollable">
    ```yaml
    ---8<-- "included_file_content/stm/stm.scheme.archive.yaml"
    ```
    </div>
=== "ELN Schema File (AFM)"
    <div class="scrollable">
    ```yaml
    ---8<-- "included_file_content/afm/afm.scheme.archive.yaml"
    ```
    </div>

#### ELN YAML file

The ELN YAML file is written by hand and is used to run the reader outside NOMAD, e.g. in a Jupyter notebook or a local Python environment. For details, see `ELN YAML File` in the [Work with Reader](../how-to-guides/work-with-reader.md) guide.

=== "ELN YAML File (STS)"
    <div class="scrollable">
    ```yaml
    --8<-- "included_file_content/sts/eln_data.yaml"
    ```
    </div>
=== "ELN YAML File (STM)"
    <div class="scrollable">
    ```yaml
    --8<-- "included_file_content/stm/eln_data.yaml"
    ```
    </div>
=== "ELN YAML File (AFM, Nanonis)"
    <div class="scrollable">
    ```yaml
    --8<-- "included_file_content/afm/eln_data.yaml"
    ```
    </div>
=== "ELN YAML File (AFM, Bruker SPMLab .flt)"
    <div class="scrollable">
    ```yaml
    --8<-- "included_file_content/bruker_afm/eln_data.yaml"
    ```
    </div>
=== "ELN YAML File (AFM, Bruker NanoScope .spm)"
    <div class="scrollable">
    ```yaml
    --8<-- "included_file_content/bruker_spm_afm/eln_data.yaml"
    ```
    </div>
=== "ELN YAML File (AFM force curve, Bruker .spm.txt)"
    <div class="scrollable">
    ```yaml
    --8<-- "included_file_content/bruker_txt_afm/eln_data.yaml"
    ```
    </div>
=== "ELN YAML File (AFM, JPK .jpk)"
    <div class="scrollable">
    ```yaml
    --8<-- "included_file_content/jpk_afm/eln_data.yaml"
    ```
    </div>
