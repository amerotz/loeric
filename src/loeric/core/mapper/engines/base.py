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

import time

import numpy as np

import loeric.core.context as lctx
import loeric.core.element as le
import loeric.core.mapper.parameter as lmp
import loeric.core.mapper.parser.models as lmpm


class LOERICMapperEngine:
    """Process LOERICRuleObjects to implement the Mapper rules.

    The engine behaviour for the object ``SomeObjectName``
    can be defined by overriding the corresponding
    function ``_process_some_object_name``.

    The ``Mapper`` calls ``meth:set`` to set values,
    ``meth:update`` to perform the calculations
    and ``meth:get`` to obtain the resulting values.
    """

    # TODO remove sources and targets
    def __init__(self, sources: list[str], targets: list[str]):

        self._parameters: dict[str, lmp.Parameter] = {}

        self._function_registry = {
            lmpm.MapperRange: self._process_mapper_range,
            lmpm.ContourTarget: self._process_contour_target,
            lmpm.ContourSource: self._process_contour_source,
            lmpm.Constant: self._process_constant,
            lmpm.HumanImpactTarget: self._process_human_impact_target,
            lmpm.ProcessedSource: self._process_processed_source,
            lmpm.MapperSelector: self._process_mapper_selector,
            lmpm.MapperClipper: self._process_mapper_clipper,
            lmpm.MapperRemapper: self._process_mapper_remapper,
            lmpm.MapperModulator: self._process_mapper_modulator,
            lmpm.MapperRouter: self._process_mapper_router,
        }

        self._last_read_timestamp = -1

    def __setitem__(self, key: str, value: float) -> None:
        """Set the control named ``key`` to ``value``."""
        if key not in self._parameters:
            self._parameters[key] = lmp.Parameter(key)
        self._parameters[key].set(value)

    def __getitem__(self, key: str) -> float:
        """Get the value of control named ``key``."""
        return self._parameters[key].get()

    def set(self, inputs: list[le.LOERICElement]):
        """Set input values."""
        for el in inputs:
            if isinstance(el, le.ContourValue):
                self.__setitem__(el.name, el.value)

    def get(self, as_array=False):
        """Get output values.

        If using events (``as_array=False``),
        only return contours that have changed
        since last ``meth:get()`` event.
        """
        params = self._parameters
        values = []
        if as_array:
            values = np.array([params[p].get() for p in params])
        else:
            values = [
                le.ContourValue(
                    name=p, value=params[p].get(), time=lctx.PerformanceClock.now()
                )
                for p in params
                if params[p].has_changed_since(self._last_read_timestamp)
            ]
        self._last_read_timestamp = time.time()
        return values

    def reset(self):
        """Reset all parameters."""
        for p in self._parameters:
            self._parameters[p].reset()

    def _process_mapper_range(self, obj: lmpm.MapperRange):
        pass

    def _process_contour_target(self, obj: lmpm.Target):
        pass

    def _process_contour_source(self, obj: lmpm.ContourSource):
        pass

    def _process_human_impact_target(self, obj: lmpm.HumanImpactTarget):
        pass

    def _process_processed_source(self, obj: lmpm.ProcessedSource):
        pass

    def _process_mapper_selector(self, obj: lmpm.MapperSelector):
        pass

    def _process_mapper_clipper(self, obj: lmpm.MapperClipper):
        pass

    def _process_mapper_remapper(self, obj: lmpm.MapperRemapper):
        pass

    def _process_mapper_modulator(self, obj: lmpm.MapperModulator):
        pass

    def _process_mapper_router(self, obj: lmpm.MapperRouter):
        pass

    def process(self, obj: lmpm.LOERICRuleObject):
        """Process the LOERICRuleObject."""
        if type(obj) in self._function_registry:
            return self._function_registry[type(obj)](obj)
        else:
            raise ValueError(f"Invalid object type {type(obj)}")
