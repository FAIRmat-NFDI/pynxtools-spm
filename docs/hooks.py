import json
import shutil
from pathlib import Path


# Root path is the path where mkdocs.yaml is located
def copy_config_and_plain_eln():
    # STS
    dst_config = "docs/included_file_content/sts/config.json"
    src_config = (
        "tests/data/nanonis/sts/v_gen_5_descrb_nx_dt/config.json"
    )
    dst_eln = "docs/included_file_content/sts/eln_data.yaml"
    src_eln = "tests/data/nanonis/sts/v_gen_5_descrb_nx_dt/eln_data.yaml"

    dst_path = Path(dst_config)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src_config, dst_config)
    shutil.copy(src_eln, dst_eln)

    # STM
    dst_config = "docs/included_file_content/stm/config.json"
    src_config = (
        "tests/data/nanonis/stm/v_gen_5_descrb_nx_dt_down/config.json"
    )
    dst_eln = "docs/included_file_content/stm/eln_data.yaml"
    src_eln = "tests/data/nanonis/stm/v_gen_5_descrb_nx_dt_down/eln_data.yaml"
    dst_path = Path(dst_config)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src_config, dst_config)
    shutil.copy(src_eln, dst_eln)

    # AFM (Nanonis)
    dst_config = "docs/included_file_content/afm/config.json"
    src_config = (
        "tests/data/nanonis/afm/v_gen_4_descrb_nx_dt_up/config.json"
    )
    dst_eln = "docs/included_file_content/afm/eln_data.yaml"
    src_eln = "tests/data/nanonis/afm/v_gen_4_descrb_nx_dt_up/eln_data.yaml"
    dst_path = Path(dst_config)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src_config, dst_config)
    shutil.copy(src_eln, dst_eln)

    # AFM (Bruker SPMLab FLT)
    dst_config = "docs/included_file_content/bruker_afm/config.json"
    src_config = "tests/data/bruker/afm/flt_descrb_nx_dt/config.json"
    dst_eln = "docs/included_file_content/bruker_afm/eln_data.yaml"
    src_eln = "tests/data/bruker/afm/flt_descrb_nx_dt/eln_data.yaml"
    dst_path = Path(dst_config)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src_config, dst_config)
    shutil.copy(src_eln, dst_eln)

    # AFM (Bruker NanoScope .spm). The test folder runs on the packaged
    # default config, so the config is taken from the package itself.
    dst_config = "docs/included_file_content/bruker_spm_afm/config.json"
    src_config = "src/pynxtools_spm/configs/bruker/bruker_spm_afm.json"
    dst_eln = "docs/included_file_content/bruker_spm_afm/eln_data.yaml"
    src_eln = "tests/data/bruker/afm/spm_v_9_4_dflt_conf_down/eln_data.yaml"
    dst_path = Path(dst_config)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src_config, dst_config)
    shutil.copy(src_eln, dst_eln)

    # AFM force curve (Bruker NanoScope .spm.txt), packaged default config too.
    dst_config = "docs/included_file_content/bruker_txt_afm/config.json"
    src_config = "src/pynxtools_spm/configs/bruker/bruker_txt_afm.json"
    dst_eln = "docs/included_file_content/bruker_txt_afm/eln_data.yaml"
    src_eln = "tests/data/bruker/afm/txt_dflt_conf/eln_data.yaml"
    dst_path = Path(dst_config)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src_config, dst_config)
    shutil.copy(src_eln, dst_eln)

    # AFM (JPK .jpk), packaged default config too.
    dst_config = "docs/included_file_content/jpk_afm/config.json"
    src_config = "src/pynxtools_spm/configs/jpk/jpk_jpk_afm.json"
    dst_eln = "docs/included_file_content/jpk_afm/eln_data.yaml"
    src_eln = "tests/data/jpk/afm/jpk_dflt_conf_down/eln_data.yaml"
    dst_path = Path(dst_config)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src_config, dst_config)
    shutil.copy(src_eln, dst_eln)


def copy_eln_schema():
    # STS
    dst = "docs/included_file_content/sts/sts.scheme.archive.yaml"
    src = "src/pynxtools_spm/nomad/example_uploads/sts/STSExampleWithCustomization/sts.scheme.archive.yaml"
    dst_path = Path(dst)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src, dst)

    # STM
    dst = "docs/included_file_content/stm/stm.scheme.archive.yaml"
    src = "src/pynxtools_spm/nomad/example_uploads/stm/STMExampleWithCustomization/stm.scheme.archive.yaml"
    dst_path = Path(dst)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src, dst)

    # AFM
    dst = "docs/included_file_content/afm/afm.scheme.archive.yaml"
    src = "src/pynxtools_spm/nomad/example_uploads/afm/AFMExampleWithCustomization/afm.scheme.archive.yaml"
    dst_path = Path(dst)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src, dst)


def copy_dat_file_excerpt(src, dst, data_rows=10):
    """Copy a Nanonis `.dat` file, keeping the header and only the first data rows.

    The measurement block of a `.dat` file is thousands of numeric rows long and
    every row has the same shape, so rendering it in full only makes the page
    long. The informative part is the metadata header, the `[DATA]` marker and
    the column names that follow it; the numeric block is therefore cut after
    `data_rows` rows and the number of omitted rows is stated in its place.

    Falls back to a verbatim copy when the file carries no `[DATA]` marker.
    """
    # newline="" keeps the CRLF line endings that Nanonis writes.
    with open(src, encoding="utf-8", newline="") as src_file:
        lines = src_file.readlines()

    data_marker = next(
        (i for i, line in enumerate(lines) if line.strip() == "[DATA]"), None
    )
    if data_marker is None:
        shutil.copy(src, dst)
        return

    # Keep the header, the marker, the column-name line and the first data rows.
    first_data_row = data_marker + 2
    kept = lines[: first_data_row + data_rows]
    omitted = len(lines) - len(kept)

    if omitted > 0:
        line_end = "\r\n" if kept[0].endswith("\r\n") else "\n"
        kept.append(
            f"... {omitted} further data rows are omitted in this documentation "
            f"excerpt; the complete file is in the repository.{line_end}"
        )

    with open(dst, "w", encoding="utf-8", newline="") as dst_file:
        dst_file.writelines(kept)


def copy_miscellaneous_files():
    # STS nanonis dat file, shortened to header + a few data rows
    dst = "docs/included_file_content/sts/Bias-Spectroscopy00015_20230420.dat"
    src = "tests/data/nanonis/sts/v_gen_5_descrb_nx_dt/Bias-Spectroscopy00015_20230420.dat"
    dst_path = Path(dst)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    copy_dat_file_excerpt(src, dst)

    # STS nomad archive file
    dst = "docs/included_file_content/sts/STSExample.archive.json"
    src = "src/pynxtools_spm/nomad/example_uploads/sts/STSExampleWithCustomization/STSExample.archive.json"
    dst_path = Path(dst)
    dst_path.parent.mkdir(parents=True, exist_ok=True)

    # write in proper json with indentation
    with open(src) as src_file:
        content = json.load(src_file)
        dst_path.write_text(json.dumps(content, indent=4))


def _has_content(entry):
    """True for files, and for folders that hold files outside `__pycache__`.

    Leftover folders with only `.pyc` files are not part of the repository.
    """
    if entry.is_file():
        return True
    return any(f.is_file() and "__pycache__" not in f.parts for f in entry.rglob("*"))


def _tree_lines(path, depth, prefix=""):
    """Yield the lines of a `tree`-like listing of `path`, `depth` levels deep."""
    entries = sorted(
        (e for e in path.iterdir() if e.name != "__pycache__" and _has_content(e)),
        key=lambda e: e.name,
    )
    for i, entry in enumerate(entries):
        last = i == len(entries) - 1
        yield f"{prefix}{'└── ' if last else '├── '}{entry.name}"
        if entry.is_dir() and depth > 1:
            yield from _tree_lines(entry, depth - 1, prefix + ("    " if last else "│   "))


def generate_folder_structure():
    """Write the structure of each subpackage, two levels deep, for the docs.

    Built in Python (no `tree` command), so the docs build needs no system tool.
    """
    dst = Path("docs/included_file_content/subpackages_structure")
    dst.mkdir(parents=True, exist_ok=True)
    for name in ("parsers", "nxformatters", "configs", "nomad"):
        package = Path("src/pynxtools_spm") / name
        lines = [f"pynxtools_spm/{name}", *_tree_lines(package, depth=2)]
        (dst / f"{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def copy_hook(*args, **kwargs):
    copy_config_and_plain_eln()
    copy_eln_schema()
    copy_miscellaneous_files()
    generate_folder_structure()
