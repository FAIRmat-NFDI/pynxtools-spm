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
The vendor and the software version are read from the file itself.
The ELN values are only compared with them.
"""

from pathlib import Path

import pytest
from pynxtools import logger as pynx_logger

from pynxtools_spm.parsers import ELN_MODEL_KEY, ELN_VENDOR_KEY, SPMParser
from pynxtools_spm.parsers.bruker_flt import FltBruker
from pynxtools_spm.parsers.bruker_spm import SpmBruker
from pynxtools_spm.parsers.bruker_txt import TxtBruker
from pynxtools_spm.parsers.jpk_jpk import JpkJpk
from pynxtools_spm.parsers.nanonis_dat import DatGenericNanonis
from pynxtools_spm.parsers.nanonis_sxm import SxmGenericNanonis
from pynxtools_spm.parsers.omicron_sm4 import Sm4Omicron

DATA = Path(__file__).parent / "data"
FLT_FILE = DATA / "bruker/afm/flt_dflt_conf/B3320_13_061726074638.SIG_TOPO_FRW.FLT"


@pytest.fixture
def pynx_caplog(caplog):
    """caplog that also sees the pynxtools logger, which does not propagate."""
    pynx_logger.addHandler(caplog.handler)
    try:
        yield caplog
    finally:
        pynx_logger.removeHandler(caplog.handler)


@pytest.mark.parametrize(
    "parser, file, expected",
    [
        pytest.param(
            SxmGenericNanonis,
            "nanonis/stm/v_gen_4_dflt_conf_down/STM_WTip_WSe2-SL445_056.sxm",
            (None, "Generic 4"),
            id="nanonis-sxm",
        ),
        pytest.param(
            DatGenericNanonis,
            "nanonis/sts/v_gen_5e_dflt_conf/STS_nanonis_generic_5e_1.dat",
            (None, "Generic 5e"),
            id="nanonis-dat",
        ),
        pytest.param(
            Sm4Omicron,
            "omicron/stm/sm4_dflt_conf_down/Figure_6c.SM4",
            ("STiMage", "005.004"),
            id="omicron-sm4",
        ),
        pytest.param(FltBruker, FLT_FILE, ("SPMLab", "1.00"), id="bruker-flt"),
        pytest.param(
            SpmBruker,
            "bruker/afm/spm_v_9_4_dflt_conf_down/VGEP-15m-.0_00000.spm",
            ("NanoScope", "9.40"),
            id="bruker-spm",
        ),
        pytest.param(
            TxtBruker,
            "bruker/afm/txt_dflt_conf/SB04-MG1.0_00000.spm.txt",
            ("NanoScope", "9.40"),
            id="bruker-txt",
        ),
        pytest.param(
            JpkJpk,
            "jpk/afm/jpk_dflt_conf_down/save-2024.07.26-17.06.47.452.jpk",
            (None, "6.4.22"),
            id="jpk",
        ),
    ],
)
def test_software_is_read_from_the_file_header(parser, file, expected):
    """Each parser finds the software that wrote its example file."""
    assert parser.detect_software(DATA / file) == expected


def test_file_without_header_gives_no_software(tmp_path):
    """A file that has no header line with a version gives (None, None)."""
    file = tmp_path / "empty.dat"
    file.write_text("no header here\n", encoding="utf-8")
    assert DatGenericNanonis.detect_software(file) == (None, None)


@pytest.mark.parametrize(
    "vendor, model",
    [
        # The spelling of the ELN does not matter.
        pytest.param("Bruker", "SPMLab 1.00", id="name-and-version"),
        pytest.param("bruker", "spmlab", id="name-only"),
        pytest.param("BRUKER", "1.0", id="version-only"),
        # Empty ELN fields are not checked.
        pytest.param("", "", id="empty"),
    ],
)
def test_matching_eln_gives_no_warning(pynx_caplog, vendor, model):
    """The ELN agrees with the file, so nothing is logged."""
    eln = {ELN_VENDOR_KEY: vendor, ELN_MODEL_KEY: model}
    SPMParser().get_raw_data_dict(FLT_FILE, eln=eln)
    assert not [r for r in pynx_caplog.records if "The ELN gives" in r.message]


@pytest.mark.parametrize(
    "vendor, model, expected",
    [
        pytest.param(
            "Nanonis",
            "SPMLab 1.00",
            "The ELN gives the vendor 'Nanonis', but",
            id="other-vendor",
        ),
        pytest.param(
            "Bruker",
            "SPMLab 2.0",
            "was written by 'SPMLab 1.00'",
            id="other-version",
        ),
    ],
)
def test_different_eln_gives_a_warning_but_the_file_is_read(
    pynx_caplog, vendor, model, expected
):
    """A wrong ELN value only gives a warning, and the file is still read."""
    eln = {ELN_VENDOR_KEY: vendor, ELN_MODEL_KEY: model}
    data = SPMParser().get_raw_data_dict(FLT_FILE, eln=eln)
    assert data
    assert any(expected in r.message for r in pynx_caplog.records)


def test_unknown_extension_names_the_supported_ones(tmp_path):
    """A file with an unknown extension gives an error with the known ones."""
    file = tmp_path / "scan.xyz"
    file.write_text("", encoding="utf-8")
    with pytest.raises(KeyError, match="No parser for files ending in '.xyz'"):
        SPMParser().get_raw_data_dict(file, eln={})
