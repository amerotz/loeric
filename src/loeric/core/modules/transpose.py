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
from typing import Literal

import loeric.core.element as le
import loeric.core.modules.base as lmb
import loeric.core.paths as lp


class TransposeModuleConfig(lmb.BaseModuleConfig):
    """Config for :class:`TransposeModule`.

    :param steps: number of semitones to transpose (may be fractional).
    """

    steps: float = 0.0
    diatonic: bool = False
    type: Literal["transpose"]


@lp.expose("_steps", "steps")
@lp.expose("_diatonic", "diatonic")
class TransposeModule(lmb.LOERICModule):

    config_class = TransposeModuleConfig

    def __init__(self, steps: float, diatonic: bool, **kwargs):
        super().__init__(**kwargs)

        self._name = "transpose"

        self._steps = steps
        self._diatonic = diatonic

        self._last_steps_value = steps
        self._send_key = False

    def _process(
        self,
        element: le.LOERICElement,
        window: list[le.LOERICElement] = None,
    ):
        """Transpose notes.

        :param element: the element to process.
        """
        if self._diatonic:
            if isinstance(element, le.Note):
                new_note = self._key_signature.degree_add(element.pitch, self._steps)
                diff = new_note - element.pitch
                element.transpose(diff)

        else:
            if isinstance(element, (le.Note, le.Chord, le.KeySignature)):
                element.transpose(self._steps)

                if isinstance(element, le.KeySignature):
                    self._key_signature.transpose(self._steps)

        out = []
        if self._send_key:
            out.append(copy.copy(self._key_signature))
            self._send_key = False
            print(out)

        out.append(element)
        return out

    def _set_steps(self, value):
        self._steps = value
        self._send_key = True

        # transpose key signature by
        # difference with old value
        # since it was already transposed
        self._key_signature.transpose(self._steps - self._last_steps_value)

        self._last_steps_value = value
