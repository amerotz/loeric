# This file is part of LOERIC.
#
# LOERIC is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# LOERIC is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
# See the GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with LOERIC. If not, see <https://www.gnu.org/licenses/>.

import copy
from typing import Any, Literal

import loeric.core.element as le
import loeric.core.modules as lm
import loeric.core.modules.base as lmb


class GateModuleConfig(lmb.BaseModuleConfig):
    """Config for :class:`GateModule`.

    :param modules: a chain of module configurations.
    """

    module: dict[str, Any]
    bind: str
    threshold: float
    through: bool
    type: Literal["gate"]


class GateModule(lmb.LOERICModule):

    config_class = GateModuleConfig

    def __init__(
        self, module: dict, bind: str, threshold: float, through: bool, **kwargs
    ):
        super().__init__(**kwargs)

        self._name = "gate"

        self._bind = bind
        self._threshold = threshold
        self._through = through

        name = list(module.keys())[0]
        self._module = lm.create_module(name, **module[name])

        self._is_online = self._module.is_online
        self._required_contours = {bind}

    def _process(
        self,
        element: le.LOERICElement,
        window: list[le.LOERICElement] = None,
    ):
        """Execute the module if the contours exceeds the threshold.

        The module always runs on non performable
        events, but its output is only returned if
        the condition is met.
        If the condition is not met, if the module is
        set in through mode, it returns the element;
        otherwise nothing is returned.

        :param element: the element to process.
        """
        el = copy.copy(element)

        # if not performable
        if not element.is_performable:
            # update the module
            out = self._module(el, window)
            # only return if above threshold
            if self._contour_values[self._bind] >= self._threshold:
                return out
        else:
            # only compute and return if above threshold
            if self._contour_values[self._bind] >= self._threshold:
                return self._module(el, window)

        if self._through:
            return [element]

        return []
