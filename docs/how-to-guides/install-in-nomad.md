# Install pynxtools-spm in NOMAD

To use `pynxtools-spm` in [NOMAD](https://nomad-lab.eu/nomad-lab/), install it in the same Python environment as the `nomad-lab` package. NOMAD finds the reader, the **SPM** search app and the three example uploads (STS, STM and AFM) through the package's entry points, so no further configuration is needed.

This is only useful if you run your own [NOMAD Oasis](https://nomad-lab.eu/prod/v1/docs/howto/oasis/configure.html), on your premises or in the cloud. The central NOMAD service already includes `pynxtools-spm`.

## Install with the `nomad` extra

=== "uv"

    ```bash
    uv pip install "pynxtools-spm[nomad]"
    ```

=== "pip"

    ```bash
    pip install "pynxtools-spm[nomad]"
    ```

The `nomad` extra installs `nomad-lab` as well (see the [NOMAD Python library guide](https://nomad-lab.eu/prod/v1/docs/howto/programmatic/pythonlib.html)).

## Related pages

- [Installation](../tutorials/installation.md)
- [Use Reader in NOMAD](../tutorials/use-reader-in-nomad.md)
- [Developing pynxtools-spm as a NOMAD plugin](../tutorials/contributing.md#developing-pynxtools-spm-as-a-nomad-plugin)
