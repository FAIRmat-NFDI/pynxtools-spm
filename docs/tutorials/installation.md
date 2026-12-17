# Installation

`pynxtools-spm` is a Python package on [PyPI](https://pypi.org/project/pynxtools-spm/). You need Python `3.11` or newer (we recommend `3.12`) and a terminal. If virtual environments are new to you, read this [primer on virtual environments](https://realpython.com/python-virtual-environments-a-primer/) first.

## 1. Create and activate a virtual environment

We recommend [`uv`](https://docs.astral.sh/uv/getting-started/first-steps/); the [`venv`](https://docs.python.org/3/library/venv.html) module of Python works as well.

=== "uv"

    ```bash
    uv venv .venv --python=3.12
    ```

=== "venv"

    ```bash
    python3 -m venv .venv
    ```

```bash
source .venv/bin/activate
```

## 2. Install `pynxtools-spm`

=== "uv"

    ```bash
    uv pip install pynxtools-spm
    ```

=== "pip"

    ```bash
    pip install pynxtools-spm
    ```

This also installs a suitable version of `pynxtools`. To get the latest development version instead, install from GitHub: `uv pip install git+https://github.com/FAIRmat-NFDI/pynxtools-spm.git`.

## 3. Check the installation

```bash
pynx convert --help
```

The `--reader` option in the help lists the installed readers; `spm` must be one of them.

## Other ways to install

- With NOMAD: see [Install pynxtools-spm in NOMAD](../how-to-guides/install-in-nomad.md).
- For development: see the [Development guide](contributing.md#setup).
- Without Python: use the Docker image, see [Run in Docker](../reference/standalone-usage.md#run-in-docker).

## Related pages

- [Use Reader in NOMAD](use-reader-in-nomad.md)
- [Use Reader from Command Line](../reference/standalone-usage.md)
- [Work with Reader](../how-to-guides/work-with-reader.md)
- [Supported vendor files and formats](../explanation/reader-orchestra.md#supported-vendor-files-and-formats)
