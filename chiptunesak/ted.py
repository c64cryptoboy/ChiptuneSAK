"""Call a self-contained Plus/4 music player and transcribe its TED register writes."""

import csv
from dataclasses import dataclass
from fractions import Fraction
from math import log2
from pathlib import Path
from typing import NamedTuple, Tuple

import mido

from chiptunesak.base import ChiptuneSAKIO, OtherMidiEvent
from chiptunesak.chirp import ChirpSong, ChirpTrack, Note
from chiptunesak.constants import A4_MIDI_NUM, CONCERT_A
from chiptunesak.emulator_6502 import Cpu6502Emulator
from chiptunesak.errors import ChiptuneSAKContentError, ChiptuneSAKValueError


# Plus/4 double clock (Hz) and lines per field, as in VICE's plus4.h.
_VIDEO = {'NTSC': (1789772, 262), 'PAL': (1773447, 312)}
_PITCH_VOICE = {0xff0e: 1, 0xff12: 1, 0xff0f: 2, 0xff10: 2}
_BEND_RANGE = 12


class TEDWrite(NamedTuple):
    """One emulated store.  Cycles are relative to entry, not raster time."""
    call: int
    pc: int
    cycles: int
    address: int
    value: int


class TEDFrame(NamedTuple):
    """Pitch words and the full control byte at the end of one play call."""
    word1: int
    word2: int
    control: int

    def pitch(self, voice, clock, noise=False):
        """Fractional MIDI pitch, a noise proxy, or None for a silent lane."""
        ctl = self.control
        word = self.word1 if voice == 1 else self.word2
        if ctl & 0x80 or not (ctl & 15) or word == 0x3fe:
            return None  # digital mode, mute, or constant output
        if noise:
            return 38 if (ctl & 0x60) == 0x40 else None  # GM snare
        if not ctl & (0x10 if voice == 1 else 0x20):
            return None
        hz = clock / (16 * (1024 - ((word + 1) & 1023)))
        return A4_MIDI_NUM + 12 * log2(hz / CONCERT_A)


class _TEDPlayer(Cpu6502Emulator):
    def __init__(self, filename):
        super().__init__()
        prg = Path(filename).read_bytes()
        start = int.from_bytes(prg[:2], 'little')
        if len(prg) < 3 or start + len(prg) - 2 > 65536:
            raise ChiptuneSAKContentError('Expected a load-addressed PRG that fits in 64 KiB')
        self.inject_bytes(start, prg[2:])
        # Loading RAM isn't a write to the sound chip.
        self.memory[0xff0e:0xff13] = [0] * 5
        self.init_cpu(start)
        self.writes = []

    def set_mem(self, loc, val):
        super().set_mem(loc, val)
        if 0xff0e <= loc <= 0xff12:
            self.writes.append(TEDWrite(self.call, self.store_pc, self.cpucycles, loc, val))

    def run(self, call, address, stop, limit):
        # Keep RAM, flags, and registers between calls.  Stop before executing
        # the caller's next instruction, or before an outer RTS on an empty stack.
        self.call = call
        self.pc = address
        self.cpucycles = 0
        for executed in range(limit + 1):
            if self.pc == stop and self.sp == 0xff:
                return
            if self.sp == 0xff and self.get_mem(self.pc) == 0x60:
                if stop is None:
                    return
                raise ChiptuneSAKContentError(f'TED call {call} returned before stop ${stop:04x}')
            if executed == limit:
                raise ChiptuneSAKContentError(f'TED call {call} exceeded the instruction limit')
            self.store_pc = self.pc
            if not self.runcpu():
                raise ChiptuneSAKContentError(f'TED call {call} stopped at ${self.store_pc:04x}')

    def frame(self):
        low1, low2, high2, control, high1 = self.memory[0xff0e:0xff13]
        return TEDFrame(low1 | ((high1 & 3) << 8), low2 | ((high2 & 3) << 8), control)


class TED(ChiptuneSAKIO):
    """Run known Plus/4 PRG entry points in flat RAM, once per video field.

    This is not a machine emulator.  The routines must not depend on ROM,
    interrupts, bank switching, hardware timers, or raster polling.
    """
    _option_names = ('standard', 'calls', 'init_address', 'init_stop',
                     'play_address', 'play_stop', 'instruction_limit')

    @classmethod
    def cts_type(cls):
        return 'TED'

    def capture(self, filename, **kwargs):
        """Return a fresh :class:`TEDCapture` with all stores and end-of-call states.

        Supply ``play_address`` and a positive number of ``calls``.  The optional
        ``init_address`` runs once (call -1).  Each entry normally returns with
        RTS.  For inline code, supply an exclusive ``init_stop`` or ``play_stop``.
        ``standard`` is NTSC (default) or PAL.  ``instruction_limit`` defaults
        to 20000 instructions per invocation.  Options persist on this reader.
        """
        self.set_options(**kwargs)
        standard = self.get_option('standard', 'NTSC')
        calls = self.get_option('calls')
        limit = self.get_option('instruction_limit', 20000)
        init = self.get_option('init_address')
        play = self.get_option('play_address')
        init_stop = self.get_option('init_stop')
        play_stop = self.get_option('play_stop')
        if standard not in _VIDEO:
            raise ChiptuneSAKValueError('TED standard must be NTSC or PAL')
        for name, count in (('calls', calls), ('instruction_limit', limit)):
            if type(count) is not int or count < 1:
                raise ChiptuneSAKValueError(f'TED {name} must be a positive integer')
        if play is None or (init is None and init_stop is not None):
            raise ChiptuneSAKValueError('Supply play_address and an init_address if using init_stop')
        for name in ('init_address', 'play_address', 'init_stop', 'play_stop'):
            addr = self.get_option(name)
            if addr is not None and (type(addr) is not int or not 0 <= addr <= 0xffff):
                raise ChiptuneSAKValueError(f'TED {name} must be a 16-bit address')

        cpu = _TEDPlayer(filename)
        if init is not None:
            cpu.run(-1, init, init_stop, limit)
        frames = []
        for call in range(calls):
            cpu.run(call, play, play_stop, limit)
            frames.append(cpu.frame())
        return TEDCapture(standard, tuple(cpu.writes), tuple(frames))

    def to_chirp(self, filename, *, note_pcs=None, **kwargs):
        """Capture a PRG and transcribe it.  See :meth:`TEDCapture.to_chirp` for note detection."""
        return self.capture(filename, **kwargs).to_chirp(note_pcs=note_pcs)


@dataclass(frozen=True)
class TEDCapture:
    """Ordered writes and one state per field, including fields without writes."""
    standard: str
    writes: Tuple[TEDWrite, ...]
    frames: Tuple[TEDFrame, ...]

    @property
    def seconds_per_call(self):
        """Exact duration of one video field as a Fraction."""
        clock, lines = _VIDEO[self.standard]
        return Fraction(114 * lines, clock)

    def to_csv_file(self, filename):
        """Write all stores in execution order, including initialization and repeats."""
        with open(filename, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(TEDWrite._fields)
            writer.writerows(self.writes)

    def to_chirp(self, *, note_pcs=None):
        """Make an editable ChirpSong from the state at the end of each call.

        By default a change of nearest MIDI key starts a new note.  If you know
        which instructions assign notes, pass their pitch-store addresses as
        ``note_pcs``.  These stores then mark attacks (even on the same key);
        other pitch changes bend the held note.  Noise uses a percussion proxy.
        """
        attacks = None
        if note_pcs is not None:
            pcs = set(note_pcs)
            if not pcs or any(type(pc) is not int or not 0 <= pc <= 0xffff for pc in pcs):
                raise ChiptuneSAKValueError('note_pcs must contain 16-bit instruction addresses')
            attacks = {(w.call, _PITCH_VOICE[w.address]) for w in self.writes
                       if w.pc in pcs and w.address in _PITCH_VOICE}

        song = ChirpSong()
        song.metadata.name = f'Plus/4 TED ({self.standard})'
        song.metadata.ppq = song.qticks_notes = song.qticks_durations = 9600
        song.set_qpm(120)
        # Round absolute boundaries, never an individual field length.
        step = self.seconds_per_call * song.metadata.ppq * song.metadata.qpm / 60
        ticks = [round(i * step) for i in range(len(self.frames) + 1)]
        song.other.append(OtherMidiEvent(ticks[-1], mido.MetaMessage('marker', text='End of capture')))
        for voice, channel, name in ((1, 0, 'TED tone 1'), (2, 1, 'TED tone 2'), (2, 9, 'TED noise (voice 2)')):
            track = ChirpTrack(song)
            track.name, track.channel = name, channel
            self._transcribe(track, voice, ticks, attacks)
            if channel != 9 or track.notes:
                song.tracks.append(track)
        return song

    def _transcribe(self, track, voice, ticks, attacks):
        def control(tick, number, value):
            msg = mido.Message('control_change', channel=track.channel, control=number, value=value)
            track.other.append(OtherMidiEvent(tick, msg))

        noise = track.channel == 9
        if not noise:
            track.set_program(80)  # GM square lead
            # RPN 0: pitch bend sensitivity in semitones and cents, then deselect.
            for cc, value in ((101, 0), (100, 0), (6, _BEND_RANGE), (38, 0), (101, 127), (100, 127)):
                control(0, cc, value)

        clock, _ = _VIDEO[self.standard]
        active = bend = volume = None
        for i, frame in enumerate(self.frames):
            pitch = frame.pitch(voice, clock, noise)
            if pitch is None:
                active = None
                continue

            key = round(pitch)
            tick = ticks[i]
            if attacks is None:
                attack = active is None or key != active.note_num
            else:
                attack = active is None or (i, voice) in attacks
            if attack:
                if not 0 <= key <= 127:
                    raise ChiptuneSAKContentError(f'TED voice {voice} outside MIDI range at call {i}')
                active = Note(tick, key, 0)
                track.notes.append(active)
            active.duration = ticks[i + 1] - active.start_time

            level = round(127 * min(frame.control & 15, 8) / 8)
            if level != volume:
                control(tick, 11, level)
                volume = level
            if not noise:
                wheel = round(8192 * (pitch - active.note_num) / _BEND_RANGE)
                if not -8192 <= wheel <= 8191:
                    raise ChiptuneSAKContentError(f'TED voice {voice} exceeds bend range at call {i}')
                if wheel != bend:
                    msg = mido.Message('pitchwheel', channel=track.channel, pitch=wheel)
                    track.other.append(OtherMidiEvent(tick, msg))
                    bend = wheel
