#!/usr/bin/env python3
"""
Choose the appropriate parser based on the file extension and the ELN data.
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

from typing import Union, Any
from collections.abc import Callable, Iterable
from pynxtools_spm.parsers.nanonis_sxm import SxmGenericNanonis
from pynxtools_spm.parsers.nanonis_dat import DatGenericNanonis
from pynxtools_spm.parsers.omicron_sm4 import Sm4Omicron
from pynxtools_spm.parsers.bruker_flt import FltBruker
from pynxtools_spm.parsers.bruker_spm import SpmBruker
from pynxtools_spm.parsers.bruker_txt import TxtBruker
from pynxtools_spm.parsers.jpk_jpk import JpkJpk
import pynxtools_spm.parsers.helpers as phs
import logging
from pathlib import Path, PosixPath
import os

from pynxtools import logger as pynx_logger
from pynxtools.dataconverter.readers.parsers.versioning import normalize_version

from pynxtools_spm.parsers.base_parser import SPMBase

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.DEBUG, format="%(levelname)s - %(message)s")

ELN_VENDOR_KEY = "/ENTRY[entry]/INSTRUMENT[instrument]/software/vendor"
ELN_MODEL_KEY = "/ENTRY[entry]/INSTRUMENT[instrument]/software/model"


def _version_key(text: str) -> tuple[int | str, ...]:
    """Turn a version text into a tuple for comparing.

    Case and separators do not matter, and neither do zeros at the end, e.g.
    "Generic 5e" and "generic5E" give ("GENERIC", 5, "E"), and "1.0" and
    "1.00" both give (1,).
    """
    try:
        parts = list(normalize_version(text))
    except ValueError:
        return ()
    while parts and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def _warn_if_eln_differs(parser: type[SPMBase], file: str | Path, eln: dict) -> None:
    """Warn if the ELN gives another vendor or software than the file itself.

    The parser is chosen by the file extension. The ELN values are still
    written to the NeXus file as they are, so old ELN files keep working.
    """
    file_name = os.path.basename(file)
    vendor = eln.get(ELN_VENDOR_KEY)
    if vendor and str(vendor).replace(" ", "").lower() != parser.supported_vendor:
        pynx_logger.warning(
            f"The ELN gives the vendor {vendor!r}, but {file_name} is read as a "
            f"{parser.supported_vendor} file. The ELN value is written as it is."
        )

    model = eln.get(ELN_MODEL_KEY)
    if not model:
        return
    try:
        name, version = parser.detect_software(file)
    except (OSError, ValueError) as exc:
        logger.debug(f"Could not read the software from {file_name}: {exc}")
        return
    # The ELN may give the name, the version or both, e.g. "SPMLab", "1.00"
    # or "SPMLab 1.00".
    written_by = [
        text
        for text in (name, version, f"{name} {version}" if name and version else None)
        if text
    ]
    if written_by and _version_key(str(model)) not in map(_version_key, written_by):
        pynx_logger.warning(
            f"The ELN gives the software {model!r}, but {file_name} was written by "
            f"{written_by[-1]!r}. The ELN value is written as it is."
        )


class SPMParser:
    """Choose the parser for a raw file and run it.

    The parser is chosen by the file extension. The vendor and the software
    in the ELN are only compared with the file, and a difference gives a
    warning.
    """

    # The parser for each file extension.
    __parser_by_extension: dict[str, type[SPMBase]] = {
        "sxm": SxmGenericNanonis,
        "dat": DatGenericNanonis,
        "sm4": Sm4Omicron,
        "flt": FltBruker,
        "spm": SpmBruker,
        "txt": TxtBruker,
        "jpk": JpkJpk,
    }

    def __get_appropriate_parser(
        self,
        file: str | Path,
        eln: dict | None = {},
        file_ext: str | None = None,
    ) -> Iterable[Callable]:
        """Search for appropriate parser and pass it the reader.

        Parameters
        ----------
        file : Union[str, Path]
            File path to parse.
        eln : Dict
            The flattened ELN. Its vendor and software are compared with the
            file, and a difference gives a warning.
        file_ext : Optional[str], optional
            File extension (e.g. 'sxm'), by default None
        Returns
        -------
            Return Callable function that has capability to run the corresponding parser.
        """
        if file_ext is None:
            if file is None:
                raise ValueError("No file has been provided to parse.")
            else:
                if isinstance(file, PosixPath) and Path.exists(file):
                    file_ext = str(file.absolute()).rsplit(".", 1)[-1]
                elif isinstance(file, str) and os.path.exists(file):
                    file_ext = file.rsplit(".", 1)[-1]
        # Vendors do not agree on the case of the extension, e.g. Bruker writes '.FLT'.
        file_ext = file_ext.lower() if file_ext is not None else None
        try:
            parser = self.__parser_by_extension[file_ext]
        except KeyError as exc:
            raise KeyError(
                f"No parser for files ending in '.{file_ext}'. Supported "
                f"extensions: {list(self.__parser_by_extension)}."
            ) from exc
        _warn_if_eln_differs(parser, file, eln or {})
        return iter([parser])

    def get_raw_data_dict(
        self,
        file: str | Path,
        eln: dict = None,
        file_ext: str | None = None,
    ):
        """Get the raw data from the file."""
        parsers: Iterable[Callable] = self.__get_appropriate_parser(
            file=file, eln=eln or {}, file_ext=file_ext
        )
        raw_data_dict: dict[str, Any] | None = None
        errors: list[str] = []
        last_error: Exception | None = None
        # The same parser class is listed for several software versions, so
        # each class is tried only once.
        for parser in dict.fromkeys(parsers):
            try:
                raw_data_dict = parser(file).parse()
            except Exception as exc:  # the parsers do not declare their errors
                errors.append(f"{parser.__name__}: {type(exc).__name__}: {exc}")
                last_error = exc
                logger.debug(f"{parser.__name__} could not parse {file}: {exc}")
                continue
            if raw_data_dict is not None:
                return raw_data_dict
            errors.append(f"{parser.__name__}: returned no data")
        raise ValueError(
            f"No valid parser found to parse the file: {file}. Tried: "
            + "; ".join(errors)
        ) from last_error

    def parse(self, file):
        return self.get_raw_data_dict(file)


def get_nanonis_sxm_parsed_data(file_path: str):
    """This function is intended to parse the Nanonis SXM file and return the parsed data.

    Parameters
    ----------
    file_path : str
        The path to the Nanonis SXM file.

    Returns
    -------
    Dict
        The parsed data from the Nanonis SXM file.
    """
    return SPMParser().get_raw_data_dict(file_path)


def write_spm_raw_file_data(raw_file, output_file=None):
    """Parse the raw_file into a dictionary with / as the separator for keywords."""

    base_name = os.path.basename(raw_file)
    raw_name = base_name.split(".", 1)[0]
    data_dict = SPMParser().get_raw_data_dict(raw_file)
    if (
        output_file is not None
        and os.path.exists(str(output_file).rsplit("/", 1)[0])
        and output_file.endswith(".txt")
    ):
        temp_file = output_file
    else:
        temp_file = f"{raw_name}.txt"
    with open(temp_file, mode="w", encoding="utf-8") as txt_f:
        for key, val in data_dict.items():
            txt_f.write(f"{key} : {val}\n")
    logging.info(" %s has been created to investigate raw data structure.", temp_file)


def get_nanonis_dat_parsed_data(file_path: str):
    """This function is intended to parse the Nanonis DAT file and return the parsed data.

    Parameters
    ----------
    file_path : str
        The path to the Nanonis DAT file.

    Returns
    -------
    Dict
        The parsed data from the Nanonis DAT file.
    """
    raise NotImplementedError("This function is not implemented yet.")


def get_bruker_flt_parsed_data(file_path: str):
    """This function is intended to parse the Bruker FLT file and return the parsed data.

    Parameters
    ----------
    file_path : str
        The path to the Bruker FLT file.

    Returns
    -------
    Dict
        The parsed data from the Bruker FLT file.
    """
    return SPMParser().get_raw_data_dict(file_path)


def get_bruker_spm_parsed_data(file_path: str):
    """This function is intended to parse the Bruker SPM file and return the parsed data.

    Parameters
    ----------
    file_path : str
        The path to the Bruker SPM file.

    Returns
    -------
    Dict
        The parsed data from the Bruker SPM file.
    """
    raise NotImplementedError("This function is not implemented yet.")


def get_spm_parsed_data(file_path: str):
    """This function is intended to parse the SPM file and return the parsed data.

    Parameters
    ----------
    file_path : str
        The path to the SPM file.

    Returns
    -------
    Dict
        The parsed data from the SPM file.
    """
    raise NotImplementedError("This function is not implemented yet.")
