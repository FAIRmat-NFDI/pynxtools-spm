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
from __future__ import annotations

import numpy as np

from pynxtools_spm.nxformatters.base_formatter import SPMformatter


class JpkBase(SPMformatter):
    """Base class for JPK SPM formatters."""

    _grp_to_func = {}

    def rearrange_data_according_to_axes(self, data, is_forward: bool | None = None):
        """Put the origin of an image at its bottom-left corner.

        A JPK '.jpk' file stores the row at the grid origin first: the bottom
        row, or the top row when the 'Grid_Reflect' tag is set. Gwyddion, which
        ``gwyddionpy`` runs, reads TIFF row j into row 'height - 1 - j', or into
        row j for a reflected grid:
        https://github.com/christian-sahlmann/gwyddion/blob/master/modules/file/jpkscan.c

        Gwyddion puts the top row at row 0 in both cases, so the flip is the
        same for a reflected grid. No test file has 'Grid_Reflect' set, so
        this is not checked on data.

        ``is_forward`` is not used: the retrace image is stored in the same x
        order as the trace image, so it needs no lateral flip.
        """
        if not isinstance(data, np.ndarray) or data.ndim != 2:
            return data
        return np.flipud(data)
