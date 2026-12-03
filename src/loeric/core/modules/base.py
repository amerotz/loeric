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
from collections import defaultdict
from functools import cached_property
from typing import Optional

import nanoid as nid
import numpy as np
from pydantic import BaseModel

import loeric.core.element as le
import loeric.core.paths as lp
import logging

logger = logging.getLogger(__name__)


class BaseModuleConfig(BaseModel):
    """Base config for all LOERIC modules.

    :param bypass: deactivate the module without removing it.
    :param tag: tag to apply to all output elements.
    :param required_tags: tags an element must have to be processed.
    """

    order: int = 0
    bypass: bool = False
    tag: Optional[str] = None
    required_tags: Optional[list[str]] = None
    model_config = {"extra": "forbid"}


@lp.expose("_tag", "tag")
@lp.expose("_bypass", "bypass")
@lp.expose("_required_tags", "required_tags")
class LOERICModule:
    """A performance module implementing a series of performance rules."""

    config_class: BaseModuleConfig

    def __init__(
        self,
        type: str,
        bypass: bool = False,
        tag: str = None,
        required_tags: list[str] = None,
        order: int = None,
    ):
        """Process LOERICElements.

        :param bypass: activate or deactivate the module.
        :param tag: apply a tag to the element.
        :param required_tags: tags required for the element to be processed.
        """
        self._signature = nid.generate()
        self._name = "module"
        self._order = order

        self._lookahead_size = 0
        self._lookback_size = 0
        self._window_size = 0

        self._bypass = bypass
        self._tag = tag
        self._required_tags = required_tags
        self._is_online = False

        self._key_signature = None
        self._time_signature = None
        self._tempo = None
        self._is_end_of_score = False

        self._contour_values = defaultdict(float)
        self._required_contours = set()

        self._global_lookahead = 0

    def reset(self):
        """Reset all module attributes."""
        self._key_signature = None
        self._time_signature = None
        self._tempo = None
        self._is_end_of_score = False

    def set_key_signature(self, key: le.KeySignature):
        self._key_signature = key

    def set_time_signature(self, meter: le.TimeSignature):
        self._time_signature = meter

    def set_tempo(self, tempo: le.Tempo):
        self._tempo = tempo

    def set_global_lookahead(self, lookahead: float):
        self._global_lookahead = lookahead

    def process(
        self,
        element: le.LOERICElement,
        window: list[le.LOERICElement] = None,
    ):
        """Process an element (only if not seen by this module already).

        Keep track of time signature, key signature and tempo and
        then call the module-specific processing function.

        :param element: the element to process.
        :param window: an optional window of events in the future.
        """
        if isinstance(element, le.TimeSignature):
            self._time_signature = copy.copy(element)
        elif isinstance(element, le.KeySignature):
            self._key_signature = copy.copy(element)
        elif isinstance(element, le.Tempo):
            self._tempo = copy.copy(element)
        elif isinstance(element, le.ContourValue):
            if element.name in self._required_contours:
                # update contour values
                self._contour_values[element.name] = element.value

        return self._process(element, window)

    def _process(
        self,
        element: le.LOERICElement,
        window: list[le.LOERICElement] = None,
    ):
        """Module-specific process function.

        Override in modules to implement specific behaviors.
        Called by ``module.process()``.
        """
        return [element]

    def __call__(
        self,
        element: le.LOERICElement,
        window: list[le.LOERICElement] = None,
    ):

        # don't accept anything after
        # the first end of score
        if isinstance(element, le.EndOfScore):
            self._is_end_of_score = True

        # if I saw this already, don't run again
        # bypass this module
        if self._bypass:
            logger.debug(f"Module {self._name}::{self._signature} is being bypassed.")
            return [element]
        # is end of score
        elif self._is_end_of_score:
            logger.debug(
                f"Module {self._name}::{self._signature} has reached end of score."
            )
            return [element]
        # already seen by module
        elif element.has_signature(self._signature):
            logger.debug(
                f"Module {self._name}::{self._signature} has already processed {element}."
            )
            return [element]
        # does not have required tags
        elif not self._contains_required_tags(element):
            logger.debug(
                f"Module {self._name}::{self._signature} cannot process {element} because it requires tags {self._required_tags}."
            )
            return [element]

        # process it
        out = self.process(element, window=window)

        # sign it
        for o in out:
            o.add_signature(self._signature, is_online=self._is_online)
            # propagate offline signatures of the original element
            o.copy_offline_signatures(element)
            # tag it
            if self._tag is not None:
                o.add_tag(self._tag)

        return out

    def _contains_required_tags(self, element: le.LOERICElement) -> bool:
        """Check if an element contains all required tags."""
        if self._required_tags is None:
            return True

        return all(element.has_tag(t) for t in self._required_tags)

    @cached_property
    def required_contours(self):
        return self._required_contours

    @cached_property
    def is_online(self):
        return self._is_online

    @cached_property
    def name(self):
        return self._name + "::" + self._signature

    @property
    def lookahead_size(self):
        return self._lookahead_size

    @property
    def window_size(self):
        return self._window_size

    @property
    def _has_all_contours(self):
        """Check if all contours for this module have been acquired and are not nan."""
        # if no contours are required
        if len(self._required_contours) == 0:
            return True

        # have we gotten some value for each contour?
        contours_obtained = self._required_contours <= set(self._contour_values.keys())

        # are the values valid?
        if contours_obtained:
            # are they not nan?
            contours_valid = not np.isnan(
                np.asarray(list(self._contour_values.values()))
            ).any()
            return contours_valid
        else:
            return False
