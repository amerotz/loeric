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


class SplitterModuleConfig(lmb.BaseModuleConfig):
    """Config for :class:`SplitModule`.

    :param module_a: a module configuration.
    :param module_b: a module configuration.
    """

    module_a: dict[str, Any]
    module_b: dict[str, Any]
    type: Literal["splitter"]


class SplitterModule(lmb.LOERICModule):

    config_class = SplitterModuleConfig

    def __init__(self, module_a: dict, module_b: dict, **kwargs):
        super().__init__(**kwargs)

        self._name = "splitter"

        self._modules = []

        name_a = list(module_a.keys())[0]
        self._module_a = lm.create_module(name_a, **module_a[name_a])

        name_b = list(module_b.keys())[0]
        self._module_b = lm.create_module(name_b, **module_b[name_b])
        self._is_online = self._module_a.is_online or self._module_b.is_online

    def _process(
        self,
        element: le.LOERICElement,
        window: list[le.LOERICElement] = None,
    ):
        """Send the element to both internal modules and return their merged outputs.

        :param element: the element to process.
        """
        ret = []
        # run it through the modules
        element_b = copy.copy(element)
        out_a = self._module_a(element, window)
        out_b = self._module_b(element_b, window)

        # merge the outputs
        ret.extend(out_a)
        ret.extend(out_b)

        return ret
