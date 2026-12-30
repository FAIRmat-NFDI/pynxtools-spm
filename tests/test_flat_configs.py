#
# Copyright The NOMAD Authors.
#
# This file is part of NOMAD. See https://nomad-lab.eu for further info.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
"""
Each nested config file in configs/ has a flat copy (*.mfr.json) in the
format of the MultiFormatReader. These tests check that the flat copy
gives the same values as the nested file.
"""

import json
from pathlib import Path

import numpy as np
import pytest
from pynxtools.dataconverter.readers.multi.legacy_configs import (
    convert_nested_config,
)
from pynxtools.dataconverter.readers.multi.reader import (
    ParseJsonCallbacks,
    fill_from_config,
)
from pynxtools.dataconverter.template import Template
from pynxtools.testing.config_check import assert_valid_config

from pynxtools_spm.nxformatters.bruker.bruker_flt_afm import BrukerFltAFM
from pynxtools_spm.nxformatters.bruker.bruker_spm_afm import BrukerSpmAFM
from pynxtools_spm.nxformatters.bruker.bruker_txt_afm import BrukerTxtAFM
from pynxtools_spm.nxformatters.helpers import (
    _verify_unit,
    replace_variadic_name_part,
    to_intended_t,
    unit_short,
)
from pynxtools_spm.nxformatters.jpk.jpk_jpk_afm import JpkJpkAFM
from pynxtools_spm.nxformatters.nanonis.nanonis_dat_sts import NanonisDatSTS
from pynxtools_spm.nxformatters.nanonis.nanonis_sxm_afm import NanonisSxmAFM
from pynxtools_spm.nxformatters.nanonis.nanonis_sxm_stm import NanonisSxmSTM
from pynxtools_spm.nxformatters.omicron.omicron_sm4_stm import OmicronSM4STM

CONFIGS = Path(__file__).parent.parent / "src" / "pynxtools_spm" / "configs"
DATA = Path(__file__).parent / "data"

# The flat config files, with the NeXus definition each one is for.
FLAT_CONFIGS = {
    "bruker/bruker_flt_afm.mfr.json": "NXafm",
    "bruker/bruker_spm_afm.mfr.json": "NXafm",
    "bruker/bruker_txt_afm.mfr.json": "NXafm",
    "jpk/jpk_jpk_afm.mfr.json": "NXafm",
    "nanonis/nanonis_dat_generic_sts.mfr.json": "NXsts",
    "nanonis/nanonis_sxm_generic_afm.mfr.json": "NXafm",
    "nanonis/nanonis_sxm_generic_stm.mfr.json": "NXstm",
    "omicron/omicron_sm4_stm.mfr.json": "NXstm",
}

# The class that reads each kind of file, with its flat config file.
FORMATTERS = {
    BrukerFltAFM: "bruker/bruker_flt_afm.mfr.json",
    BrukerSpmAFM: "bruker/bruker_spm_afm.mfr.json",
    BrukerTxtAFM: "bruker/bruker_txt_afm.mfr.json",
    JpkJpkAFM: "jpk/jpk_jpk_afm.mfr.json",
    NanonisSxmAFM: "nanonis/nanonis_sxm_generic_afm.mfr.json",
    NanonisSxmSTM: "nanonis/nanonis_sxm_generic_stm.mfr.json",
    NanonisDatSTS: "nanonis/nanonis_dat_generic_sts.mfr.json",
    OmicronSM4STM: "omicron/omicron_sm4_stm.mfr.json",
}

# The example folders, with the class that reads them. In folders with
# their own config.json, that file is turned into a flat config instead.
EXAMPLES = [
    ("bruker/afm/flt_descrb_nx_dt", BrukerFltAFM),
    ("bruker/afm/flt_dflt_conf", BrukerFltAFM),
    ("bruker/afm/spm_v_9_4_dflt_conf_down", BrukerSpmAFM),
    ("bruker/afm/spm_v_9_4_dflt_conf_up", BrukerSpmAFM),
    ("bruker/afm/txt_dflt_conf", BrukerTxtAFM),
    ("jpk/afm/jpk_descrb_nx_dt_down", JpkJpkAFM),
    ("jpk/afm/jpk_dflt_conf_down", JpkJpkAFM),
    ("nanonis/afm/v_gen_4_descrb_nx_dt_up", NanonisSxmAFM),
    ("nanonis/afm/v_gen_4_dflt_conf_up", NanonisSxmAFM),
    ("nanonis/stm/v_gen_4_descrb_nx_dt_down", NanonisSxmSTM),
    ("nanonis/stm/v_gen_4_descrb_nx_dt_up", NanonisSxmSTM),
    ("nanonis/stm/v_gen_4_dflt_conf_down", NanonisSxmSTM),
    ("nanonis/stm/v_gen_4_dflt_conf_up", NanonisSxmSTM),
    ("nanonis/stm/v_gen_5_descrb_nx_dt_down", NanonisSxmSTM),
    ("nanonis/stm/v_gen_5_dflt_conf_down", NanonisSxmSTM),
    ("nanonis/stm/v_gen_5e_descrb_nx_dt_down", NanonisSxmSTM),
    ("nanonis/sts/v_gen_5_descrb_nx_dt", NanonisDatSTS),
    ("nanonis/sts/v_gen_5e_descrb_nx_dt", NanonisDatSTS),
    ("nanonis/sts/v_gen_5e_dflt_conf", NanonisDatSTS),
    ("omicron/stm/sm4_dflt_conf_down", OmicronSM4STM),
    ("omicron/stm/sm4_dflt_conf_up", OmicronSM4STM),
]


def to_flat(nested: dict) -> dict:
    """Turn a nested config into a flat config, as spm names list items."""
    flat, _ = convert_nested_config(
        nested,
        item_name=lambda key, part: replace_variadic_name_part(key, part_to_embed=part),
    )
    return flat


def read_json(path: Path) -> dict:
    """Read a json file."""
    return json.loads(path.read_text(encoding="utf-8"))


def is_empty(value) -> bool:
    """Check if a value is missing, like the old reader does."""
    return value is None or (isinstance(value, str) and value == "")


def like_old_reader(values: dict) -> dict:
    """Write the values as the old reader does, so they can be compared.

    The old reader writes units in a short form (e.g. "m / V") and leaves
    out units without a dimension (e.g. "V/V"). It also turns a fixed text
    such as "1" into a number. Empty values are left out.
    """
    result = {}
    for key, value in values.items():
        if key.endswith("/@units"):
            value = unit_short(_verify_unit(unit=value))
        elif not isinstance(value, dict):
            value = to_intended_t(value)
        if not is_empty(value):
            result[key] = value
    return result


def same_value(first, second) -> bool:
    """Check that two values are the same. Works for arrays too."""
    if isinstance(first, np.ndarray) or isinstance(second, np.ndarray):
        return np.array_equal(first, second)
    return first == second


@pytest.mark.parametrize("name", FLAT_CONFIGS)
def test_flat_config_is_up_to_date(name):
    """The flat file is what the converter makes from the nested file."""
    nested = read_json(CONFIGS / name.replace(".mfr.json", ".json"))
    assert read_json(CONFIGS / name) == to_flat(nested)


@pytest.mark.parametrize("name", FLAT_CONFIGS)
def test_flat_config_is_valid(name):
    """Every key of the flat file is in the NeXus definition."""
    # The omicron config has one key that is not in NXstm
    # (current_sensor/current_offset_value). This is not new.
    assert_valid_config(
        CONFIGS / name,
        FLAT_CONFIGS[name],
        ignore_undocumented=name.startswith("omicron"),
    )


@pytest.mark.parametrize("folder,formatter_class", EXAMPLES)
def test_flat_config_gives_same_values(folder, formatter_class, monkeypatch):
    """Both config files give the same values for an example file."""
    files = list((DATA / folder).iterdir())
    eln_file = next(f for f in files if f.name == "eln_data.yaml")
    user_config = next((f for f in files if f.name == "config.json"), None)
    raw_file = next(
        f for f in files if f.suffix.lower() not in (".yaml", ".json", ".nxs")
    )
    formatter = formatter_class(
        template=Template(),
        raw_file=str(raw_file),
        eln_file=str(eln_file),
        config_file=str(user_config) if user_config else None,
    )

    # Old way: walk the nested config. Only the plain fields are compared,
    # so the parts written in Python (NXdata groups, scan region, ...) are
    # switched off.
    monkeypatch.setattr(formatter, "_grp_to_func", {})
    monkeypatch.setattr(
        formatter, "_nxdata_grp_from_conf_description", lambda **kwargs: None
    )
    formatter.walk_though_config_nested_dict(formatter.config_dict, "")
    old = {
        key: value for key, value in formatter.template.items() if not is_empty(value)
    }

    # New way: fill the flat config like the MultiFormatReader does.
    if user_config:
        flat = to_flat(read_json(user_config))
    else:
        flat = read_json(CONFIGS / FORMATTERS[formatter_class])
    # FLT and JPK files write the channel name in their paths. The
    # formatter puts it in for the placeholder "/CHANNEL/".
    if hasattr(formatter, "_resolve_channel_placeholder"):
        flat = formatter._resolve_channel_placeholder(flat)
    callbacks = ParseJsonCallbacks(
        attrs_callback=lambda key, path: formatter.raw_data.get(path),
        entry_name="entry",
    )
    new = like_old_reader(
        fill_from_config(flat, ["entry"], callbacks, suppress_warning=True)
    )
    # A fixed unit is also written when its field has no value. The old
    # reader left it out, and pynxtools removes it when it checks the file.
    new = {
        key: value
        for key, value in new.items()
        if not key.endswith("/@units") or key.removesuffix("/@units") in new
    }

    assert sorted(new) == sorted(old)
    for key, value in new.items():
        assert same_value(value, old[key]), key
