"""
A parser for JPK image scans (AFM, '.jpk') into a simple dict.
"""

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
import re
from typing import Any

import numpy as np
import tifffile
from gwyddionpy import Channel, GwyData, load
from pynxtools import logger as pynx_logger

import pynxtools_spm.parsers.helpers as phs
from pynxtools_spm.parsers.base_parser import SPMBase
from pynxtools_spm.parsers.helpers import UNIT_TO_SKIP

# A JPK image scan is a TIFF file. Page 0 is a thumbnail that also holds the
# scan settings; every other page is one channel in one scan direction. JPK
# writes its settings into private TIFF tags (codes >= 0x8000).
# Tag names follow Gwyddion's 'modules/file/jpk.h':
# https://github.com/christian-sahlmann/gwyddion/blob/master/modules/file/jpk.h
SCAN_TAGS = {
    0x8000: "FileFormatVersion",
    0x8001: "ProgramVersion",
    0x8002: "SavedByProgram",
    0x8003: "StartDate",
    0x8004: "Name",
    0x8005: "Comment",
    0x8006: "EndDate",
    0x8007: "Sample",
    0x8008: "UniqueID",
    0x8009: "AccountName",
    0x8010: "Cantilever_Comment",
    0x8011: "Cantilever_SpringConst",
    0x8012: "Cantilever_Calibrated",
    0x8013: "Cantilever_Shape",
    0x8014: "Cantilever_Radius",
    0x8015: "ApproachID",
    0x801A: "Approach_PGain",
    0x801B: "Tipsaver_Setpoint",
    0x801C: "Tipsaver_Active",
    0x801D: "Tipsaver_LowerLimit",
    0x8030: "Feedback_Mode",
    0x8031: "Feedback_pGain",
    0x8032: "Feedback_iGain",
    0x8033: "Feedback_Setpoint",
    0x8034: "Feedback_Var1",
    0x8035: "Feedback_Var2",
    0x8036: "Feedback_Var3",
    0x8037: "Feedback_Var4",
    0x8038: "Feedback_Var5",
    0x8039: "Approach_IGain",
    0x8040: "Grid_x0",
    0x8041: "Grid_y0",
    0x8042: "Grid_uLength",
    0x8043: "Grid_vLength",
    0x8044: "Grid_Theta",
    0x8045: "Grid_Reflect",
    0x8048: "Lineend",
    0x8049: "Scanrate_Frequency",
    0x804A: "Scanrate_Dutycycle",
    0x804B: "Motion",
    0x804C: "Scanline_Start",
    0x804D: "Scanline_Size",
}
# The same codes mean other things on a channel page (see jpk.h).
CHANNEL_TAGS = {
    0x8050: "Channel",
    0x8051: "Channel_retrace",
    0x8052: "ChannelFancyName",
    0x8060: "Calibration_age",
    0x8061: "Calibration_operator",
    0x8080: "NrOfSlots",
    0x8081: "DefaultSlot",
}
# Calibration slot n uses the tags 0x8090 + n * 0x30 + offset.
SLOT_BASE = 0x8090
SLOT_STRIDE = 0x30
SLOT_TAGS = {
    0x00: "Slot_Name",
    0x01: "Slot_Type",
    0x02: "Slot_Parent",
    0x10: "Calibration_Name",
    0x11: "Encoder_Name",
    0x12: "Encoder_Unit",
    0x13: "Scaling_Type",
    0x14: "Scaling_Multiply",
    0x15: "Scaling_Offset",
    0x16: "Scaling_Var3",
    0x17: "Scaling_Var4",
    0x18: "Scaling_Var5",
}
# Tags not in jpk.h that hold 'key : value' text (Java properties).
# 0x803E repeats the 'feedback-mode.*' keys of 0x8017 without the prefix.
PROPERTY_TAGS = {
    0x8017: "Scan properties",
    0x803E: "Feedback properties",
    0x8053: "Channel properties",
}
# Codes from here on are channel tags, both on page 0 and on data pages.
FIRST_CHANNEL_CODE = 0x8050
FIRST_PRIVATE_CODE = 0x8000

# A decimal number with an optional sign and exponent, e.g. '-3.5E-6'.
NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
# gwyddionpy writes meta as '<value> <unit>', e.g. '0.300 Hz', '0.898 '.
VALUE_WITH_UNIT = re.compile(rf"^(?P<value>{NUMBER})\s*(?P<unit>\S*)\s*$")
DECIMAL_COMMA = re.compile(r"^[+-]?\d+,\d+$")
# Java properties escapes, e.g. '17\:06' and '6.5 µm'.
UNICODE_ESCAPE = re.compile(r"\\u(?P<code>[0-9a-fA-F]{4})")
CHAR_ESCAPE = re.compile(r"\\(?P<char>.)")
# A line is 'key : value'; the value may be empty. Lines starting with '#' are comments.
PROPERTY_LINE = re.compile(r"^(?P<key>[^#!].*?)\s*(?<!\\)[:=]\s*(?P<value>.*)$")


class JpkJpk(SPMBase):
    """Parser for JPK image scan files
    Techniques:
        AFM

    ``gwyddionpy.load`` returns one channel per data page with its image, its
    physical size and a short meta summary. The TIFF tags are read here too,
    because gwyddionpy keeps only a summary of them and rounds the numbers.
    """

    supported_vendor = "jpk"

    @classmethod
    def detect_software(cls, file_path) -> tuple[str | None, str | None]:
        """Read the file format version, e.g. "6.4.22".

        It is the first private TIFF tag (0x8000) of the first page.
        """
        with tifffile.TiffFile(file_path) as tiff:
            tag = tiff.pages.first.tags.get(FIRST_PRIVATE_CODE)
            version = str(tag.value).strip() if tag is not None else ""
        return None, version or None

    def parse(self) -> dict[str, Any]:
        """Parse the JPK file into a slash separated key-value dict.

        Returns
        -------
        dict
            Flattened dict, e.g.::

                /Height (retrace)/data         : ndarray of shape (256, 256)
                /Height (retrace)/data/@unit   : 'm'
                /Height (retrace)/meta/Scan Rate : 0.3
                /Height (retrace)/meta/Scan Rate/@unit : 'Hz'
                /Height (retrace)/header/Scan/Grid_uLength : 2.5e-05
                /Height (retrace)/header/Scan properties/feedback-mode.name : 'contact'
                /Height (retrace)/header/Channel/DefaultSlot : 'calibrated'
                /Height (retrace)/header/Slots/calibrated/Encoder_Unit : 'm'
                /file_name : 'save-2024.07.26-17.06.47.452.jpk'
        """
        gwy_data: GwyData = load(self.file_path)
        scan_header, channel_headers = self._read_tiff_tags()

        nested_dict: dict[str, Any] = {
            "source_format": gwy_data.source_format,
            "file_name": os.path.basename(self.file_path),
        }
        for channel_name, channel in gwy_data.channels.items():
            channel_dict = self._get_channel_dict(channel)
            header = channel_headers.pop(channel_name, None)
            if header is None:
                pynx_logger.warning(
                    "The JPK channel %r has no matching TIFF page, so its own "
                    "tags (name, units, calibration) are not read. Its image "
                    "and the scan settings are kept.",
                    channel_name,
                )
                header = {}
            # The scan settings of page 0 hold for every channel.
            channel_dict["header"] = {**scan_header, **header}
            nested_dict[channel_name] = channel_dict
        for page_name in channel_headers:
            pynx_logger.warning(
                "The JPK TIFF page %r has no image in the data loaded by "
                "gwyddionpy, so this page is left out.",
                page_name,
            )

        flattened_dict: dict[str, Any] = {}
        phs.nested_path_to_slash_separated_path(nested_dict, flattened_dict)
        return flattened_dict

    def _get_channel_dict(self, channel: Channel) -> dict[str, Any]:
        """Build the nested dict of one gwyddionpy channel."""
        channel_dict: dict[str, Any] = {
            "data": channel.data,
            "data/@unit": channel.si_unit_z,
            "x_real": channel.xreal,
            "x_real/@unit": channel.si_unit_xy,
            "y_real": channel.yreal,
            "y_real/@unit": channel.si_unit_xy,
        }
        meta_dict: dict[str, Any] = {}
        for key, val in channel.meta.items():
            value, unit = _split_value_and_unit(val)
            meta_dict[key] = value
            if unit:
                meta_dict[f"{key}/@unit"] = unit
        channel_dict["meta"] = meta_dict
        return channel_dict

    def _read_tiff_tags(self) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
        """Read the private TIFF tags of all pages.

        Returns the scan sections of page 0 and, per data page, its channel
        sections keyed by the gwyddionpy channel name.
        """
        with tifffile.TiffFile(self.file_path) as tiff:
            # Every page is a TiffPage by default; the check narrows the type.
            pages = [p for p in tiff.pages if isinstance(p, tifffile.TiffPage)]
            scan_header = self._scan_sections(pages[0].tags)
            channel_headers: dict[str, dict[str, Any]] = {}
            for page in pages[1:]:
                header = self._channel_sections(page.tags)
                channel_headers[_gwy_channel_name(header)] = header
        return scan_header, channel_headers

    def _scan_sections(self, tags: tifffile.TiffTags) -> dict[str, Any]:
        """Collect the scan wide tags of page 0 (codes below 0x8050)."""
        sections: dict[str, Any] = {"Scan": {}}
        for tag in tags:
            if not FIRST_PRIVATE_CODE <= tag.code < FIRST_CHANNEL_CODE:
                continue
            if tag.code in PROPERTY_TAGS:
                sections[PROPERTY_TAGS[tag.code]] = self._read_properties(
                    tag.value, PROPERTY_TAGS[tag.code]
                )
                continue
            name = SCAN_TAGS.get(tag.code, f"0x{tag.code:04X}")
            sections["Scan"][name] = _tag_value(tag.value)
        return sections

    def _channel_sections(self, tags: tifffile.TiffTags) -> dict[str, Any]:
        """Collect the channel tags and calibration slots of one data page."""
        channel: dict[str, Any] = {}
        properties: dict[str, Any] = {}
        slots: dict[str, Any] = {}
        n_slots = tags[0x8080].value if 0x8080 in tags else 0
        slot_codes = range(SLOT_BASE, SLOT_BASE + n_slots * SLOT_STRIDE)

        for tag in tags:
            if tag.code < FIRST_CHANNEL_CODE or tag.code in slot_codes:
                continue
            if tag.code in PROPERTY_TAGS:
                properties = self._read_properties(tag.value, PROPERTY_TAGS[tag.code])
                continue
            name = CHANNEL_TAGS.get(tag.code, f"0x{tag.code:04X}")
            channel[name] = _tag_value(tag.value)

        for index in range(n_slots):
            base = SLOT_BASE + index * SLOT_STRIDE
            slot: dict[str, Any] = {}
            for offset in range(SLOT_STRIDE):
                if base + offset not in tags:
                    continue
                name = SLOT_TAGS.get(offset, f"0x{base + offset:04X}")
                slot[name] = _tag_value(tags[base + offset].value)
            # A slot is addressed by its name, e.g. 'DefaultSlot: force'.
            slots[str(slot.get("Slot_Name", index))] = slot

        return {
            "Channel": channel,
            "Channel properties": properties,
            "Slots": slots,
        }

    @staticmethod
    def _read_properties(text: str, section: str) -> dict[str, Any]:
        """Read JPK 'key : value' text (Java properties) into a flat dict.

        Keys keep their dotted form, e.g. 'feedback-mode.name'.
        """
        properties: dict[str, Any] = {}
        for line in text.splitlines():
            match = PROPERTY_LINE.match(line.strip())
            if match is None:
                continue
            key = _unescape(match.group("key"))
            value = _text_value(_unescape(match.group("value")))
            if key in properties:
                pynx_logger.warning(
                    "The JPK header section %r lists the key %r twice, with "
                    "the values %r and %r. The first value is kept.",
                    section,
                    key,
                    properties[key],
                    value,
                )
                continue
            properties[key] = value
        return properties


def _gwy_channel_name(header: dict[str, Any]) -> str:
    """Name a data page as gwyddionpy names its channel.

    gwyddionpy uses the fancy name, plus ' (retrace)' for the retrace page.
    """
    channel = header["Channel"]
    name = str(channel.get("ChannelFancyName", channel.get("Channel", "")))
    if channel.get("Channel_retrace"):
        name = f"{name} (retrace)"
    return name


def _unescape(text: str) -> str:
    """Undo Java properties escapes such as '\\:' and '\\u00B5'."""
    text = UNICODE_ESCAPE.sub(lambda m: chr(int(m.group("code"), 16)), text)
    return CHAR_ESCAPE.sub(lambda m: m.group("char"), text)


def _tag_value(value: Any) -> Any:
    """Return a TIFF tag value as it is stored.

    Number tags are numbers already. Text tags stay text, because they hold
    versions and IDs (e.g. '6.4.22', '1722006407452').
    """
    if isinstance(value, tuple):
        return np.asarray(value)
    if isinstance(value, bytes):
        return value.decode("latin-1")
    return value


def _text_value(text: str) -> Any:
    """Turn number text into a number; several numbers into an array."""
    tokens = text.split()
    if not tokens:
        return text
    numbers = [_to_number(token) for token in tokens]
    if any(number is None for number in numbers):
        return text
    return numbers[0] if len(numbers) == 1 else np.asarray(numbers)


def _to_number(text: str) -> int | float | None:
    """Read one number, also with a decimal comma ('0,01')."""
    if DECIMAL_COMMA.match(text):
        text = text.replace(",", ".")
    if re.fullmatch(r"[+-]?\d+", text):
        # Leading zeros mark an ID (e.g. '007'); a number would lose them.
        if re.fullmatch(r"[+-]?0\d+", text):
            return None
        return int(text)
    if re.fullmatch(NUMBER, text):
        return float(text)
    return None


def _split_value_and_unit(value: Any) -> tuple[Any, str | None]:
    """Split a gwyddionpy meta value such as '0.300 Hz' into (0.3, 'Hz')."""
    if not isinstance(value, str):
        return value, None
    match = VALUE_WITH_UNIT.match(value)
    if match is None:
        return value, None
    number = _to_number(match.group("value"))
    unit = match.group("unit") or None
    if unit is not None and (unit.lower() in UNIT_TO_SKIP or unit.startswith("(")):
        unit = None
    return number, unit
