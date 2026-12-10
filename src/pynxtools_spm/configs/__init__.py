#!/usr/bin/env python3
"""
TODO: Add simple description of the module
"""
# -*- coding: utf-8 -*-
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

import os
import json


pwd = os.path.dirname(__file__)


def load_default_config(config_type):
    """Load the default configuration file for a given config type.

    Note on 'bruker_flt_afm': a FLT file stores a single channel, so every
    raw path is prefixed with the channel group name (e.g. '/Height/data'). The
    config uses the literal placeholder '/CHANNEL/' for that prefix, which
    BrukerFltAFM replaces with the actual channel name in
    '_resolve_channel_placeholder', right after this function returns. The
    substitution happens on the config rather than through the
    'func_on_raw_key' argument of 'walk_though_config_nested_dict', because
    that callable is not forwarded to '_nxdata_grp_from_conf_description' and
    the NXdata signal path would stay unresolved. 'jpk_jpk_afm' uses the
    same placeholder for the scan header, which every channel repeats.
    """

    nanonis_dat_generic_sts = os.path.join(
        pwd, "nanonis", "nanonis_dat_generic_sts.json"
    )
    nanonis_sxm_generic_stm = os.path.join(
        pwd, "nanonis", "nanonis_sxm_generic_stm.json"
    )
    nanonis_sxm_generic_afm = os.path.join(
        pwd, "nanonis", "nanonis_sxm_generic_afm.json"
    )
    omicron_sm4_stm = os.path.join(pwd, "omicron", "omicron_sm4_stm.json")
    bruker_flt_afm = os.path.join(pwd, "bruker", "bruker_flt_afm.json")

    bruker_spm_afm = os.path.join(pwd, "bruker", "bruker_spm_afm.json")
    bruker_txt_afm = os.path.join(pwd, "bruker", "bruker_txt_afm.json")
    jpk_jpk_afm = os.path.join(pwd, "jpk", "jpk_jpk_afm.json")
    config_file = None
    if config_type == "nanonis_dat_generic_sts":
        config_file = nanonis_dat_generic_sts
    elif config_type == "nanonis_sxm_generic_stm":
        config_file = nanonis_sxm_generic_stm
    elif config_type == "nanonis_sxm_generic_afm":
        config_file = nanonis_sxm_generic_afm
    elif config_type == "omicron_sm4_stm":
        config_file = omicron_sm4_stm
    elif config_type == "bruker_flt_afm":
        config_file = bruker_flt_afm
    elif config_type == "bruker_spm_afm":
        config_file = bruker_spm_afm
    elif config_type == "bruker_txt_afm":
        config_file = bruker_txt_afm
    elif config_type == "jpk_jpk_afm":
        config_file = jpk_jpk_afm

    if config_file is not None:
        with open(config_file, encoding="utf-8") as f:
            return json.load(f)

    raise ValueError(f"Unknown config type: {config_type}")
