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

import logging
from collections import defaultdict
from typing import Literal

import pydantic as pdt

import loeric.core.element as le
import loeric.core.paths as lp
from loeric.core.player.inputs.analysers.base import Analyser, AnalyserConfig

logger = logging.getLogger(__name__)


class MIDIAnalyserConfig(AnalyserConfig):
    """Base config for MIDI analysers."""

    pass


class MIDILoggerConfig(MIDIAnalyserConfig):
    """Config for :class:`MIDILogger`. No additional fields."""

    type: Literal["midi_logger"]


class MIDIContourAnalyserConfig(MIDIAnalyserConfig):
    """Config for :class:`MIDIContourAnalyser`.

    :param controls: mapping of control names to MIDI CC numbers (0–127).
    """

    controls: dict[str, int | Literal["pitchwheel"]]
    type: Literal["midi_cc"]

    @pdt.field_validator("controls")
    @classmethod
    def valid_cc_numbers(cls, v: dict[str, int]) -> dict[str, int]:
        """Ensure all CC numbers are in the valid MIDI range.

        :raises ValueError: if any CC number is outside 0–127.
        """
        for n, c in v.items():
            if type(c) is str:
                invalid = c != "pitchwheel"
            else:
                invalid = c < 0 or c > 127
            if invalid:
                raise ValueError(
                    f"Control values must be 'pitchwheel' or numbers in range in 0–127, got: '{c}'"
                )

        return v


class MIDINoteAnalyserConfig(MIDIAnalyserConfig):
    """Config for :class:`MIDINoteAnalyser`."""

    type: Literal["midi_notes"]
    controls: dict[str, Literal["note"] | Literal["velocity"]]
    responsiveness: float


class MIDIAnalyser(Analyser):
    """Base class for MIDI analysis functions.

    Subclasses implement :meth:`update` to process incoming MIDI messages
    and accumulate :class:`~loeric.core.element.LOERICElement` events.
    """

    config_class = MIDIAnalyserConfig

    def __init__(self, **kwargs):
        """Initialise the MIDI analyser."""
        super().__init__(**kwargs)
        self._control_events: list[le.LOERICElement] = []

    def update(self, message):
        """Process an incoming MIDI message.

        Events are added to ``self._control_events`` and returned by :meth:`get`.

        :param message: incoming MIDI message.
        """
        pass

    def get(self) -> list[le.LOERICElement]:
        """Return the most recently produced control events.

        :return: list of :class:`~loeric.core.element.LOERICElement`.
        """
        return self._control_events


class MIDILogger(MIDIAnalyser):
    """MIDI analyser that logs all incoming messages.

    Produces no control events — used for debugging.
    """

    config_class = MIDILoggerConfig

    def update(self, message):
        """Log the incoming MIDI message.

        :param message: the message to log.
        """
        if not self._active:
            return
        logger.info(f"{message}")


@lp.expose("_controls", "controls")
class MIDIContourAnalyser(MIDIAnalyser):
    """MIDI analyser that maps CC messages to named contour values.

    Filters non-CC messages. Normalises CC values from [0, 127] to [0, 1]
    and emits :class:`~loeric.core.element.ContourValue` events.
    """

    config_class = MIDIContourAnalyserConfig

    def __init__(self, controls: dict[str, int], **kwargs):
        """Initialise the MIDI contour analyser.

        :param controls: mapping of control names to MIDI CC numbers.
        :param kwargs: forwarded to :class:`MIDIAnalyser`.
        """
        super().__init__(**kwargs)
        self._controls = controls

    def update(self, message):
        """Map an incoming CC message to contour events.

        :param message: the MIDI message to process.
        """
        if not self._active:
            return

        if message.type == "pitchwheel" or message.is_cc():

            events = []
            for name, control in self._controls.items():
                value = None
                if message.type == "pitchwheel" and control == "pitchwheel":
                    value = (message.pitch + 8192) / 16384
                elif message.is_cc() and message.control == control:
                    value = message.value / 127.0

                if value is not None:
                    event = le.ContourValue(name=name, value=value)
                    events.append(event)
                    logger.info(f"{event.name}: {event.value:.2f}")

            if events:
                self._control_events = events


@lp.expose("_controls", "controls")
@lp.expose("_responsiveness", "responsiveness")
class MIDINoteAnalyser(MIDIAnalyser):
    """MIDI analyser that maps note attributes to named contour values.

    Filters non-note on messages.

    and emits :class:`~loeric.core.element.ContourValue` events.
    """

    config_class = MIDINoteAnalyserConfig

    def __init__(self, controls: dict[str, int], responsiveness: float, **kwargs):
        """Initialise the MIDI contour analyser.

        :param controls: mapping of control names to MIDI note attributes.
        :param kwargs: forwarded to :class:`MIDIAnalyser`.
        """
        super().__init__(**kwargs)
        self._controls = controls
        self._responsiveness = responsiveness

        self._values = defaultdict(float)

    def update(self, message):
        """Map incoming note on messages to contour events.

        :param message: the MIDI message to process.
        """
        if not self._active:
            return
        if message.type not in ["note_on"]:
            return

        for attr in ["note", "velocity"]:
            value = getattr(message, attr)
            if self._values.get(attr) is None:
                self._values[attr] = value
            else:
                self._values[attr] *= 1 - self._responsiveness
                self._values[attr] += self._responsiveness * value

        events = []
        for name, attr in self._controls.items():
            event = le.ContourValue(
                name=name,
                value=self._values[attr] / 127,
            )
            events.append(event)
            logger.info(f"{event.name}: {event.value:.2f}")

        if events:
            self._control_events = events
