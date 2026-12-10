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

"""Formatter for JPK AFM image data from .jpk files."""

from __future__ import annotations

import re
import zoneinfo
from datetime import datetime
from pathlib import Path

import numpy as np
from pynxtools import logger as pynx_logger
from pynxtools.dataconverter.template import Template

import pynxtools_spm.nxformatters.helpers as fhs
from pynxtools_spm.configs import load_default_config
from pynxtools_spm.nxformatters.helpers import _get_data_unit_and_others, unit_short
from pynxtools_spm.nxformatters.jpk.jpk_base import JpkBase

# Every channel of a .jpk file repeats the scan header, so the config reads it
# through this placeholder, replaced by the first channel name.
CHANNEL_PLACEHOLDER = "/CHANNEL/"

# JPK writes e.g. '2024-07-26 17:06:47.452 CEST'.
JPK_TIMESTAMP = re.compile(
    r"^(?P<date>\d{4}-\d{2}-\d{2})[ T](?P<time>\d{2}:\d{2}:\d{2}(?:\.\d+)?)"
    r"(?:\s+(?P<zone>[A-Za-z]{1,5}))?$"
)

# Slow scan direction from the 'Motion' tag.
MOTION_TO_SLOW_AXIS = {"topdown": "-y", "bottomup": "+y"}


class JpkJpkAFM(JpkBase):
    """Formatter for JPK AFM image data from .jpk files.

    The raw dict holds every channel of the file, and each repeats the scan
    header. The scan region, the scan pattern and the NXdata axes need code,
    because JPK stores the scan frame as a corner plus lengths.
    """

    _grp_to_func: dict[str, str] = {
        "SPM_SCAN_CONTROL[spm_scan_control]": "_construct_nxscan_controllers",
        "start_time": "_set_start_end_time",
        "end_time": "_set_start_end_time",
        "identifier_experiment": "_set_identifier_experiment",
    }
    _axes = ["x", "y", "z"]

    def __init__(
        self,
        template: Template,
        raw_file: str | Path,
        eln_file: str | Path | None = None,
        config_file: str | Path | None = None,
        auxiliary_files: list[str | Path] | None = None,
        entry: str | None = None,
    ):
        super().__init__(
            template, raw_file, eln_file, config_file, auxiliary_files, entry
        )

    def get_nxformatted_template(self):
        self.walk_though_config_nested_dict(self.config_dict, "")
        self._format_template_from_eln()
        self._handle_special_fields()
        return self.template

    # ------------------------------------------------------------------
    # Config loading and channel placeholder
    # ------------------------------------------------------------------

    def _get_conf_dict(self, config_file: str | Path = None):
        config_dict = (
            fhs.read_config_file(config_file)
            if config_file
            else load_default_config(config_type="jpk_jpk_afm")
        )
        return self._resolve_channel_placeholder(config_dict)

    def _get_channel_name(self) -> str | None:
        """Return the first channel that holds image data and a scan header."""
        for key, val in self.raw_data.items():
            if key.endswith("/data") and isinstance(val, np.ndarray):
                channel = key.split("/")[1]
                if f"/{channel}/header/Scan/Grid_uLength" in self.raw_data:
                    return channel
        return None

    def _resolve_channel_placeholder(self, config_dict: dict) -> dict:
        """Replace '/CHANNEL/' in every raw path with a channel prefix.

        Done on the config, not through 'func_on_raw_key', because the base
        ``_nxdata_grp_from_conf_description`` doesn't forward that callable.
        """
        channel = self._get_channel_name()
        if channel is None:
            pynx_logger.warning(
                "No JPK channel with scan settings was found, so the scan "
                "settings (times, scan frame, feedback) are not written. Config "
                "paths with the '%s' placeholder stay unresolved.",
                CHANNEL_PLACEHOLDER,
            )
            return config_dict
        prefix = f"/{channel}/"

        def substitute(node):
            if isinstance(node, dict):
                return {key: substitute(val) for key, val in node.items()}
            if isinstance(node, list):
                return [substitute(item) for item in node]
            if isinstance(node, str):
                return node.replace(CHANNEL_PLACEHOLDER, prefix)
            return node

        return substitute(config_dict)

    def _scan_header_value(self, key: str):
        """Value of a key of the 'Scan' header section, or None."""
        channel = self._get_channel_name()
        if channel is None:
            return None
        return self.raw_data.get(f"/{channel}/header/Scan/{key}")

    # ------------------------------------------------------------------
    # Times (registered in _grp_to_func)
    # ------------------------------------------------------------------

    def _set_start_end_time(self, end_dict: dict, parent_path: str, group_name: str):
        """Write 'StartDate' or 'EndDate' as ISO 8601.

        JPK ends the time with a zone abbreviation (e.g. 'CEST'), which is not
        a unique zone. It is dropped, and the time zone comes from `timezone`
        in the ELN. A warning is given when that zone uses another abbreviation
        at this date. Specific to this reader.
        """
        raw_date, _, _ = _get_data_unit_and_others(
            data_dict=self.raw_data, end_dict=end_dict
        )
        if not isinstance(raw_date, str) or not raw_date.strip():
            return
        match = JPK_TIMESTAMP.match(raw_date.strip())
        if match is None:
            pynx_logger.warning(
                "The JPK time %r is not in the form 'YYYY-MM-DD hh:mm:ss.fff "
                "ZONE', so '%s' is not written.",
                raw_date,
                group_name,
            )
            return

        iso_time = f"{match.group('date')}T{match.group('time')}"
        zone = (match.group("zone") or "").upper()
        if zone in ("UTC", "GMT", "Z"):
            iso_time = f"{iso_time}+00:00"
        elif zone and self.timezone:
            self._check_zone_abbreviation(iso_time, zone)
        self.template[f"{parent_path}/{group_name}"] = iso_time

    def _check_zone_abbreviation(self, iso_time: str, zone: str):
        """Warn when the ELN time zone doesn't match the file's abbreviation."""
        try:
            eln_zone = (
                datetime.fromisoformat(iso_time)
                .replace(tzinfo=zoneinfo.ZoneInfo(self.timezone))
                .tzname()
            )
        except (zoneinfo.ZoneInfoNotFoundError, ValueError):
            return  # The base class warns about an unknown time zone.
        if eln_zone and eln_zone.upper() != zone:
            pynx_logger.warning(
                "The JPK time %s is given in the time zone '%s', but the ELN "
                "time zone '%s' is '%s' on that date. The ELN time zone is "
                "used, so check 'timezone' in the ELN.",
                iso_time,
                zone,
                self.timezone,
                eln_zone,
            )

    def _set_identifier_experiment(
        self, end_dict: dict, parent_path: str, group_name: str
    ):
        """Write 'UniqueID' as text.

        The ID is a long number (e.g. '1722006407452'), which the config walker
        would turn into an integer, but the field is NX_CHAR.
        """
        unique_id, _, _ = _get_data_unit_and_others(
            data_dict=self.raw_data, end_dict=end_dict
        )
        if unique_id in ("", None):
            return
        self.template[f"{parent_path}/{group_name}"] = str(unique_id)

    # ------------------------------------------------------------------
    # Scan control (registered in _grp_to_func)
    # ------------------------------------------------------------------

    def _construct_nxscan_controllers(
        self,
        partial_conf_dict,
        parent_path: str,
        group_name: str = "scan_control",
        **kwarg,
    ):
        scan_region_grp = "scan_region"
        scan_region_dict = partial_conf_dict.get(scan_region_grp)
        if scan_region_dict is not None:
            self.construct_scan_region_grp(
                partial_conf_dict=scan_region_dict,
                parent_path=f"{parent_path}/{group_name}",
                group_name=scan_region_grp,
            )

        scan_pattern_grp = "meshSCAN[mesh_scan]"
        scan_pattern_dict = partial_conf_dict.get(scan_pattern_grp)
        if scan_pattern_dict is not None:
            self.construct_scan_pattern_grp(
                partial_conf_dict=scan_pattern_dict,
                parent_path=f"{parent_path}/{group_name}",
                group_name=scan_pattern_grp,
            )

    def _read_xy_fields(
        self, partial_conf_dict: dict, field_key: str
    ) -> dict[str, tuple]:
        """Read a variadic x/y field pair into ``{'x': (value, unit), ...}``.

        The config is read without changing it, because the walker reads the
        same dicts afterwards.
        """
        values: dict[str, tuple] = {}
        field_list = partial_conf_dict.get(field_key)
        if not (isinstance(field_list, list) and field_list):
            return values
        for item in field_list:
            if not isinstance(item, dict) or not item:
                continue
            key_ext, end_dict = next(iter(item.items()))
            if not isinstance(end_dict, dict):
                continue
            data, unit, _ = _get_data_unit_and_others(
                data_dict=self.raw_data, end_dict=end_dict
            )
            if data in ("", None):
                continue
            axis = key_ext.strip("_").lower()
            if axis in ("x", "y"):
                values[axis] = (data, unit)
        return values

    def construct_scan_region_grp(
        self,
        partial_conf_dict: dict,
        parent_path: str,
        group_name: str = "scan_region",
    ):
        """Write the scan region from 'Grid_x0/y0' and 'Grid_uLength/vLength'.

        'Grid_x0/y0' is the grid origin, the lower-left corner of the scan
        frame, so the offset (the frame centre) is corner + length/2. In one of our
        test files the frame then runs from -12.5 to 12.5 um. A reflected grid
        ('Grid_Reflect') is taken to run downwards from the origin, so there
        the y offset is 'Grid_y0' - length/2. No test file has
        'Grid_Reflect' set, so this is an assumption. Specific to this reader.
        """
        corners = self._read_xy_fields(
            partial_conf_dict, "scan_offset_valueN[scan_offset_value_n]"
        )
        ranges = self._read_xy_fields(partial_conf_dict, "scan_rangeN[scan_range_n]")

        for axis, (scan_range, unit) in ranges.items():
            setattr(self.scan_control, f"{axis}_range", scan_range)
            setattr(self.scan_control, f"{axis}_range_unit", unit)
        reflected = self._is_grid_reflected()
        if reflected:
            pynx_logger.warning(
                "The JPK scan frame is mirrored along y ('Grid_Reflect' is set). "
                "The y offset is taken as 'Grid_y0' - 'Grid_vLength'/2, which is "
                "not yet confirmed with a real file, so check the y positions of "
                "the scan region and the image axes."
            )
        for axis, (corner, unit) in corners.items():
            scan_range = getattr(self.scan_control, f"{axis}_range")
            if scan_range is None:
                continue
            half = -scan_range / 2 if reflected and axis == "y" else scan_range / 2
            setattr(self.scan_control, f"{axis}_offset", corner + half)
            setattr(self.scan_control, f"{axis}_offset_unit", unit)

        theta = self._scan_header_value("Grid_Theta")
        if isinstance(theta, (int, float)) and theta != 0:
            pynx_logger.warning(
                "The JPK scan frame is rotated ('Grid_Theta' = %s). The scan "
                "region and the image axes are written as if it were not rotated.",
                theta,
            )

        self.derive_scan_2d_start_end()
        self.put_scan_2d_region_field_in_template(parent_path, group_name)

    def _is_grid_reflected(self) -> bool:
        """True when the 'Grid_Reflect' tag is set (1, True or 'true')."""
        reflect = self._scan_header_value("Grid_Reflect")
        if isinstance(reflect, str):
            return reflect.strip().lower() in ("1", "true")
        return bool(reflect)

    def construct_scan_pattern_grp(
        self,
        partial_conf_dict: dict,
        parent_path: str,
        group_name: str = "meshSCAN[mesh_scan]",
    ):
        """Write the point counts, step sizes, scan speed and 'independent_scan_axes'.

        The file stores trace and retrace, so the fast axis has no single
        direction ('X'). The slow axis comes from the 'Motion' tag ('topDown'
        -> '-Y'). This is open: the recorded tip start position is the
        bottom row, which points upwards. Tags 0x8046/0x8047 are taken as
        x/y, as AFMReader, pNanoLocz and AFM-Dashboard read them.
        """
        points = self._read_xy_fields(partial_conf_dict, "scan_pointsN[scan_points_n]")
        if not points:
            pynx_logger.warning(
                "The JPK scan point counts were not found, so the scan points "
                "and step sizes are not written. Check the 'scan_pointsN' "
                "entries of the config."
            )
        for axis, (data, _) in points.items():
            setattr(self.scan_control, f"{axis}_points", data)

        motion = str(self._scan_header_value("Motion") or "").strip()
        slow_axis = MOTION_TO_SLOW_AXIS.get(motion.lower(), "y")
        if motion and slow_axis == "y":
            pynx_logger.warning(
                "Unknown JPK 'Motion' value %r (expected 'topDown' or "
                "'bottomUp'), so the slow scan axis is written without a "
                "direction ('Y').",
                motion,
            )
        self.scan_control.fast_axis = "x"
        self.scan_control.slow_axis = slow_axis
        self.put_independent_scan_axes_in_template(parent_path, axes=("x", slow_axis))

        for axis in ("x", "y"):
            scan_range = getattr(self.scan_control, f"{axis}_range")
            n_points = getattr(self.scan_control, f"{axis}_points")
            if scan_range is None or not n_points or int(n_points) < 2:
                continue
            step_key = f"{parent_path}/{group_name}/step_sizeN[step_size_{axis}]"
            # The step is the pixel pitch, so the axis values are pixel centres.
            self.template[step_key] = scan_range / int(n_points)
            self.template[f"{step_key}/@units"] = getattr(
                self.scan_control, f"{axis}_range_unit"
            )

        self._put_scan_speed_in_template(partial_conf_dict, parent_path, group_name)
        self.put_scan_pattern_field_in_template(
            parent_path=parent_path, group_name=group_name
        )

    def _put_scan_speed_in_template(
        self, partial_conf_dict: dict, parent_path: str, group_name: str
    ):
        """Write the tip speed along the fast axis, 'scan_speed_x'.

        JPK's line rate is "1/time for both trace and retrace", so the tip
        covers the frame width in half a line period:
        speed = 2 x 'Grid_uLength' x line rate (NanoWizard User Manual 6.0,
        p. 77, https://afmhelp.com/docs/manuals/nanowizard_manual-6.0c.pdf).
        """
        line_rates = self._read_xy_fields(
            partial_conf_dict, "scan_speedN[scan_speed_n]"
        )
        if "x" not in line_rates:
            return
        line_rate, rate_unit = line_rates["x"]
        scan_range = self.scan_control.x_range
        range_unit = self.scan_control.x_range_unit
        if scan_range is None or not isinstance(line_rate, (int, float)):
            return
        if rate_unit not in ("Hz", "1/s"):
            pynx_logger.warning(
                "The JPK line rate has the unit %r instead of 'Hz', so "
                "'scan_speed_x' is not written.",
                rate_unit,
            )
            return
        speed_key = f"{parent_path}/{group_name}/scan_speedN[scan_speed_x]"
        self.template[speed_key] = 2 * scan_range * line_rate
        self.template[f"{speed_key}/@units"] = f"{range_unit}/s"

    # ------------------------------------------------------------------
    # NXdata axes
    # ------------------------------------------------------------------

    def _nxdata_grp_from_conf_description(
        self,
        partial_conf_dict,
        parent_path: str,
        group_name: str,
        group_index=0,
        is_forward: bool | None = None,
        rearrange_2d_data: bool = True,
    ):
        """Attach X and Y axes (pixel centres) to the NXdata group.

        The config has no axis entries, because JPK stores the scan frame as
        scalars. The axes come from the scan region and the image shape, so
        they don't depend on the x/y order of tags 0x8046/0x8047. Could move to the base class: the Bruker FLT
        formatter has the same code.
        """
        nxdata_group = super()._nxdata_grp_from_conf_description(
            partial_conf_dict,
            parent_path,
            group_name,
            group_index,
            is_forward,
            rearrange_2d_data,
        )
        if nxdata_group is None:
            return None
        if "0" in partial_conf_dict or "1" in partial_conf_dict:
            return nxdata_group

        nxdata_path = f"{parent_path}/{nxdata_group}"
        signal_name = self.template.get(f"{nxdata_path}/@signal")
        if not signal_name:
            return nxdata_group
        signal_data = self.template.get(f"{nxdata_path}/DATA[{signal_name}]")
        if not (isinstance(signal_data, np.ndarray) and signal_data.ndim == 2):
            return nxdata_group

        scan_control = self.scan_control
        if scan_control.x_offset is None or scan_control.y_offset is None:
            pynx_logger.warning(
                "The scan frame of the JPK file is unknown, so the NXdata group "
                "'%s' gets no X and Y axes.",
                nxdata_path,
            )
            return nxdata_group

        # Rows run along y (row 0 at the bottom), columns along x.
        n_y, n_x = signal_data.shape
        scan_control.y_points = n_y
        scan_control.x_points = n_x
        axis_to_data = {
            "Y": self._pixel_centres("y"),
            "X": self._pixel_centres("x"),
        }
        for index, (axis, axis_data) in enumerate(axis_to_data.items()):
            axis_key = f"{nxdata_path}/AXISNAME[{axis}]"
            unit = getattr(scan_control, f"{axis.lower()}_start_unit")
            self.template[axis_key] = axis_data
            self.template[f"{axis_key}/@units"] = unit
            if unit:
                self.template[f"{axis_key}/@long_name"] = f"{axis} ({unit_short(unit)})"
            self.template[f"{nxdata_path}/@AXISNAME_indices[{axis}_indices]"] = index
        self.template[f"{nxdata_path}/@axes"] = list(axis_to_data)
        return nxdata_group
