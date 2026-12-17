# Installation

`pynxtools-spm` is a Python package published on [PyPI](https://pypi.org/project/pynxtools-spm/). This tutorial walks you through installing it, either as a standalone package or together with [NOMAD](https://nomad-lab.eu/nomad-lab/).

## Who is this tutorial for?

This tutorial is for anyone who wants to convert Scanning Probe Microscopy (SPM) data into NeXus files with `pynxtools-spm`:

- experimentalists who want to run the reader from the command line on their own STM, STS, or AFM files,
- users of a [NOMAD Oasis](https://nomad-lab.eu/prod/v1/docs/howto/oasis/configure.html) who want the SPM reader available inside their Oasis,
- developers who want to extend the readers with a new vendor file format.

## What should you know before this tutorial?

You should be comfortable with a terminal and with Python virtual environments. If either is new to you, these are good starting points:

- [Python virtual environments](https://realpython.com/python-virtual-environments-a-primer/)
- [Getting started with `pynxtools`, NeXus, and NOMAD](https://fairmat-nfdi.github.io/pynxtools/getting-started.html)
- [Installation guide of `pynxtools`](https://fairmat-nfdi.github.io/pynxtools/tutorial/installation.html)

## What you will know at the end of this tutorial?

You will know

- how to create a virtual environment for `pynxtools-spm`,
- how to install `pynxtools-spm`, either standalone or as a plugin of `pynxtools`,
- how to install `pynxtools-spm` in development (editable) mode,
- how to install `pynxtools-spm` together with NOMAD,
- how to verify that the `spm` reader is available,
- how to use the Docker image instead of a Python environment.

## Steps

### 1. Create and activate a virtual environment

`pynxtools-spm` requires Python `3.11` or newer (tested up to `3.14`); we recommend Python `3.12`. Create a dedicated virtual environment so that the installation does not interfere with other Python projects. We recommend [`uv`](https://docs.astral.sh/uv/getting-started/first-steps/), an extremely fast Python package and project manager, but the [`venv`](https://docs.python.org/3/library/venv.html) module of the standard library works as well.

=== "uv"

    `uv` creates the virtual environment and installs the requested Python version in one step.

    ```bash
    uv venv .venv --python=3.12
    ```

=== "venv"

    Note that the Python version has to be installed beforehand.

    ```bash
    python3 -m venv .venv
    ```

Both commands create the environment in a directory called `.venv`. Activate it:

```bash
source .venv/bin/activate
```

!!! note
    Ensure that the virtual environment is activated in all the following steps.

### 2. Install the `pynxtools-spm` package

Install the latest stable release from PyPI to use `pynxtools-spm` as a standalone package:

=== "uv"

    ```bash
    uv pip install pynxtools-spm
    ```

=== "pip"

    ```bash
    pip install pynxtools-spm
    ```

Alternatively, install it as a plugin of the `pynxtools` package, which pulls in `pynxtools-spm` through the `spm` extra:

=== "uv"

    ```bash
    uv pip install "pynxtools[spm]"
    ```

=== "pip"

    ```bash
    pip install "pynxtools[spm]"
    ```

You can also install the latest _development_ version directly from GitHub:

=== "uv"

    ```bash
    uv pip install git+https://github.com/FAIRmat-NFDI/pynxtools-spm.git
    ```

=== "pip"

    ```bash
    pip install git+https://github.com/FAIRmat-NFDI/pynxtools-spm.git
    ```

!!! note
    Every installation method also installs `pynxtools` as a dependency with a suitable version (`pynxtools>=0.15.0`).

### 3. Install in development mode (optional) { #install-in-development-mode }

To work on the code, e.g. to [extend the readers](../how-to-guides/how-to-extend-readers.md), follow the Setup section of the [Development guide](contributing.md#setup).

### 4. Install `pynxtools-spm` with NOMAD { #install-pynxtools-spm-with-nomad }

This is only needed if you run your own NOMAD Oasis; the central NOMAD service already includes `pynxtools-spm`. See [Install pynxtools-spm in NOMAD](../how-to-guides/install-in-nomad.md).

### 5. Verify the installation

The reader is used through the `pynx convert` command line interface of `pynxtools`. Check that the command is available and that `spm` is listed among the installed readers:

```bash
pynx convert --help
```

The `--reader` option of the printed help lists the installed readers; `spm` must be one of them. A minimal conversion looks like this:

```bash
pynx convert --nxdl NXstm --reader spm --output output.nxs eln_data.yaml nanonis_stm_file.sxm config.json
```

### 6. Use the Docker image instead (optional) { #use-the-docker-image }

If you do not want a Python environment, use the Docker image. See [Run in Docker](../reference/standalone-usage.md#run-in-docker).

## Further reading

- [Use Reader in NOMAD](use-reader-in-nomad.md)
- [Development guide](contributing.md)
- [Use Reader from Command Line](../reference/standalone-usage.md)
- [Work with Reader](../how-to-guides/work-with-reader.md)
- [Supported vendor files and formats](../explanation/reader-orchestra.md#supported-vendor-files-and-formats)
