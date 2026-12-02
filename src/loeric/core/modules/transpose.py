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
        self._send_update = False

    def _process(
        self,
        element: le.LOERICElement,
        window: list[le.LOERICElement] = None,
    ):
        """Transpose notes.

        In chromatic mode, notes, chords and key signatures
        are transposed by the number of steps, counted as
        semitones. In diatonic mode, only notes are
        transposed by the number of steps, counted
        as diatonic steps.


        :param element: the element to process.
        """
        if isinstance(element, le.Chord):
            self._current_chord = copy.copy(element)

        out = []
        # TODO implement key and chord
        # diatonic transpose
        # and move existing logic
        # in harmoniser module
        if self._diatonic:
            # in diatonic mode
            # only notes are transposed
            if isinstance(element, le.Note):
                new_note = self._key_signature.degree_add(element.pitch, self._steps)
                diff = new_note - element.pitch
                element.transpose(diff)
            if isinstance(element, le.KeySignature):
                print(element)

        else:
            if isinstance(element, le.Note):
                element.transpose(self._steps)

            elif isinstance(element, le.KeySignature):
                element.transpose(self._steps)
                self._key_signature.transpose(self._steps)

            elif isinstance(element, le.Chord):
                element.transpose(self._steps)
                self._current_chord.transpose(self._steps)

            # in non diatonic mode
            # everything is transposed
            if self._send_update:
                out.append(self._key_signature)
                out.append(self._current_chord)
                self._send_update = False

        out.append(element)

        return out

    def _set_steps(self, value):
        self._steps = value
        self._send_update = True

        # transpose key signature
        # and chords by
        # difference with old value
        # since it was already transposed
        self._key_signature.transpose(self._steps - self._last_steps_value)
        self._current_chord.transpose(self._steps - self._last_steps_value)

        self._last_steps_value = value
