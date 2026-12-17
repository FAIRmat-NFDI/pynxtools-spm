# Use the Reader from the Command Line
`pynxtools-spm` is a tool for converting content from a raw data file and user provided data to the NeXus file according to the NeXus application definitions for SPM techniques.

One can use [NOMAD](https://nomad-lab.eu/) (see how to upload in NOMAD [documentation](../tutorials/use-reader-in-nomad.md)) research data management system (RMD) to upload the raw data files or command in terminal (needs `pynxtools-spm` installed in your local Python environment, see [installation guide](../tutorials/installation.md), or the [Docker image](#run-in-docker)) to convert the raw data files into NeXus file.

For the formats, versions, and default config files of each vendor, see the reference pages [Nanonis](nanonis.md), [Omicron](omicron.md), and [Bruker](bruker.md).

## Convert Data
After installing `pynxtools-spm` package, one can use the command line interface (CLI) to convert the raw data files into NeXus file. (see all available options by `pynx convert --help`).

To convert the raw data files from various techniques, use a command similar to the following -

=== "Python environment"

    ```bash
    $ pynx convert --nxdl NXstm --reader spm --output output_file.nxs <list of the input files>
    ```

=== "Docker"

    ```bash
    $ docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/data" -w /data \
        ghcr.io/fairmat-nfdi/pynxtools-spm:<version> \
        --nxdl NXstm --reader spm --output output_file.nxs <list of the input files>
    ```

    See [Run in Docker](#run-in-docker).

__1.__ Command to convert a STS raw data file into NeXus file
```bash
$ pynx convert --nxdl NXsts --reader spm --output output.nxs eln_data.yaml nanonis_sts_file.dat config.json
```
Download and try with [STS example files](../assets/command_line_examples/sts.zip){:sts} or visit the [GitHub folder](https://github.com/FAIRmat-NFDI/pynxtools-spm/tree/main/tests/data/nanonis/sts/v_gen_5_descrb_nx_dt).

__2.__ Command to convert a STM raw data file into NeXus file
```bash
$ pynx convert --nxdl NXstm --reader spm --output output.nxs eln_data.yaml nanonis_stm_file.sxm config.json
```

Download and try with [STM example files](../assets/command_line_examples/stm.zip){:stm} or visit the [GitHub folder](https://github.com/FAIRmat-NFDI/pynxtools-spm/tree/main/tests/data/nanonis/stm/v_gen_5_descrb_nx_dt_down).

__3.__ Command to convert an Omicron STM raw data file (`.sm4`) into NeXus file
```bash
$ pynx convert --nxdl NXstm --reader spm --output output.nxs eln_data.yaml omicron_stm_file.sm4
```

Download and try with [Omicron STM example files](../assets/command_line_examples/omicron.zip){:omicron} or visit the [GitHub folder](https://github.com/FAIRmat-NFDI/pynxtools-spm/tree/main/tests/data/omicron/stm/sm4_dflt_conf_up). This example uses the default config shipped with the package; pass your own `config.json` as a further input file to override it.

__4.__ Command to convert a Nanonis AFM raw data file (`.sxm`, Nanonis generic version 4) into NeXus file
```bash
$ pynx convert --nxdl NXafm --reader spm --output output.nxs eln_data.yaml nanonis_afm_file.sxm config.json
```

Download and try with [AFM example files](../assets/command_line_examples/afm.zip){:afm} or visit the [GitHub folder](https://github.com/FAIRmat-NFDI/pynxtools-spm/tree/main/tests/data/nanonis/afm/v_gen_4_descrb_nx_dt_up).

__5.__ Command to convert a Bruker AFM raw data file (`.FLT`, written by `SPMLab` version `1.00`) into NeXus file
```bash
$ pynx convert --nxdl NXafm --reader spm --output output.nxs eln_data.yaml bruker_afm_file.FLT config.json
```

Download and try with [Bruker AFM example files](../assets/command_line_examples/bruker_afm.zip){:bruker} or visit the [GitHub folder](https://github.com/FAIRmat-NFDI/pynxtools-spm/tree/main/tests/data/bruker/afm/flt_descrb_nx_dt).

!!! note
    A Bruker `SPMLab` FLT file contains one channel of one scan direction (e.g. `B3320_13_061726074638.SIG_TOPO_FRW.FLT` is the forward height image), so each file is converted into its own NeXus file. The config file may be omitted, in which case the default config `configs/bruker/bruker_flt_afm.json` shipped with the package is used.

__6.__ Command to convert a Bruker NanoScope AFM raw data file (`.spm`, written by `NanoScope` 9.x) into NeXus file
```bash
$ pynx convert --nxdl NXafm --reader spm --output output.nxs eln_data.yaml bruker_afm_file.spm
```

Download the [Bruker NanoScope metadata example](../assets/command_line_examples/bruker_spm.zip){:bruker_spm} or visit the [GitHub folder](https://github.com/FAIRmat-NFDI/pynxtools-spm/tree/main/tests/data/bruker/afm/spm_v_9_4_dflt_conf_down). This example uses the default config `configs/bruker/bruker_spm_afm.json` shipped with the package; pass your own `config.json` as a further input file to override it.

!!! note
    A `.spm` file is dominated by its binary image block (16 MB for the reference file), so the download above contains only the human-readable ASCII header (`VGEP-15m-.0_00000.spm.header.txt`) together with `eln_data.yaml`, as a preview of the metadata the reader sees. Take the complete `.spm` file from the [GitHub folder](https://github.com/FAIRmat-NFDI/pynxtools-spm/tree/main/tests/data/bruker/afm/spm_v_9_4_dflt_conf_down) to run the command above. One `.spm` file holds every channel in both scan directions and is therefore converted into a single NeXus file with several `NXdata` groups.

__7.__ Command to convert a Bruker NanoScope AFM force-curve export (`.spm.txt`) into NeXus file
```bash
$ pynx convert --nxdl NXafm --reader spm --output output.nxs eln_data.yaml bruker_force_curve.spm.txt
```

Download and try with the [Bruker NanoScope force-curve example files](../assets/command_line_examples/bruker_txt.zip){:bruker_txt} or visit the [GitHub folder](https://github.com/FAIRmat-NFDI/pynxtools-spm/tree/main/tests/data/bruker/afm/txt_dflt_conf). This example uses the default config `configs/bruker/bruker_txt_afm.json` shipped with the package; pass your own `config.json` as a further input file to override it.

!!! note
    The `.spm.txt` file is the ASCII export of a force ramp, not of an image: the extend (`_Ex`) and retract (`_Rt`) halves of the ramp become the `NXdata` groups `deflection_extension`, `height_sensor_extension`, `deflection_retrace` and `height_sensor_retrace`. Because the reader dispatches on the file extension, __every__ `.txt` file passed with `experiment_technique: AFM` is routed to this handler.

## Run in Docker { #run-in-docker }

The [Docker](https://docs.docker.com/get-started/) image contains `pynxtools` and `pynxtools-spm`. Its tag is the `pynxtools-spm` version, and `latest` is the newest release:

```bash
docker pull ghcr.io/fairmat-nfdi/pynxtools-spm:<version>
```

To build it from a clone of the repository instead:

```bash
docker build -f docker/Dockerfile \
  --build-arg PYNXTOOLS_SPM_VERSION=<version> -t pynxtools-spm:<version> .
```

The image runs `pynx convert` with the arguments you pass after the image name. So every command on this page works in Docker: drop `pynx convert` and put the rest after the image name.

| Option | Meaning |
|---|---|
| `-v "$PWD:/data" -w /data` | Makes the current folder, with the input files, the working folder in the container |
| `--user "$(id -u):$(id -g)"` | Writes the output file with your user, not with `root` |
| `--rm` | Removes the container after the run |

For example, the STS command in step 1 becomes:

```bash
$ docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/data" -w /data \
    ghcr.io/fairmat-nfdi/pynxtools-spm:<version> \
    --nxdl NXsts --reader spm --output output.nxs eln_data.yaml nanonis_sts_file.dat config.json
```

!!! note
    The input files must be inside the mounted folder; paths outside it do not exist in the container.
