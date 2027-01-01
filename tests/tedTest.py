"""Synthetic Plus/4 players.  No game files, ROMs, or external emulator required."""

import csv
from fractions import Fraction
from pathlib import Path
import tempfile
import unittest

import mido

from chiptunesak import MIDI, TED
from chiptunesak.errors import ChiptuneSAKContentError, ChiptuneSAKValueError


def notes(track):
    return [(n.start_time, n.note_num, n.duration) for n in track.notes]


class TestTED(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.prg = Path(temp.name) / 'music.prg'

    def player(self, code):
        self.prg.write_bytes(bytes.fromhex('00 10 ' + code))

    def test_ordered_stores_and_inline_stops(self):
        self.player('a9 83 8d 12 ff '     # $1000: initialize high bits, then stop before BRK
                    '00 20 0a 10 00 '     # $1006: JSR $100a, stop at $1009
                    'a9 80 8d 11 ff '     # phase reset
                    'a9 18 8d 11 ff '     # tone 1
                    'ee 0e ff 60')        # increment low byte, RTS
        reader = TED()
        reader.set_options(init_address=0x1000, init_stop=0x1005, play_address=0x1006, play_stop=0x1009)
        capture = reader.capture(self.prg, calls=2)
        self.assertEqual(capture.frames, ((769, 0, 24), (770, 0, 24)))
        self.assertEqual(capture.writes[:4], (
            (-1, 0x1002, 6, 0xff12, 0x83), (0, 0x100c, 12, 0xff11, 128),
            (0, 0x1011, 18, 0xff11, 24), (0, 0x1014, 24, 0xff0e, 1)))
        self.assertEqual(reader.capture(self.prg), capture)  # fresh machine, same settings
        path = self.prg.with_suffix('.csv')
        capture.to_csv_file(path)
        with path.open(newline='') as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], ['call', 'pc', 'cycles', 'address', 'value'])
        self.assertEqual([tuple(map(int, r)) for r in rows[1:]], list(capture.writes))

    def test_held_note_tuning_and_absolute_time(self):
        self.player('a9 03 8d 12 ff a9 18 8d 11 ff 60 60')
        cases = [('NTSC', Fraction(29868, 1789772), 320413, -36),
                 ('PAL', Fraction(35568, 1773447), 385072, -144)]
        for standard, rate, end, wheel in cases:
            with self.subTest(standard=standard):
                cap = TED().capture(self.prg, standard=standard, init_address=0x1000,
                                    play_address=0x100b, calls=1000)
                self.assertEqual(cap.seconds_per_call, rate)
                self.assertEqual(len(cap.writes), 2)
                track, silent = cap.to_chirp().tracks
                self.assertEqual(notes(track), [(0, 69, end)])
                self.assertFalse(silent.notes)
                self.assertEqual([m.pitch for _, m in track.other if m.type == 'pitchwheel'], [wheel])

    def test_attack_store_and_pitch_effect_are_different(self):
        # Assign the same MIDI key twice, then slide it.  Only $100a starts a note.
        self.player('a9 03 8d 12 ff 60 '  # init
                    'e0 02 b0 05 '        # CPX #2 / BCS effect
                    '8e 0e ff 90 05 '     # STX low / BCC done
                    'a9 20 8d 0e ff '     # effect
                    'a9 18 8d 11 ff e8 60')
        cap = TED().capture(self.prg, init_address=0x1000, play_address=0x1006, calls=3)
        self.assertEqual(notes(cap.to_chirp().tracks[0]), [(0, 69, 641), (641, 71, 320)])
        track = cap.to_chirp(note_pcs={0x100a}).tracks[0]
        self.assertEqual(notes(track), [(0, 69, 320), (320, 69, 641)])
        self.assertEqual([(t, m.pitch) for t, m in track.other if m.type == 'pitchwheel'],
                         [(0, -36), (320, 11), (641, 1549)])

    def test_identical_reloads_only_retrigger_with_evidence(self):
        self.player('a9 03 8d 12 ff a9 18 8d 11 ff 60')
        reader = TED()
        song = reader.to_chirp(self.prg, play_address=0x1000, calls=2)
        self.assertEqual(notes(song.tracks[0]), [(0, 69, 641)])
        song = reader.to_chirp(self.prg, note_pcs={0x1002})
        self.assertEqual(notes(song.tracks[0]), [(0, 69, 320), (320, 69, 321)])
        path = self.prg.with_suffix('.mid')
        MIDI().to_file(song, path)
        track = mido.MidiFile(path).tracks[1]
        self.assertEqual([(m.type, m.time) for m in track if m.type.startswith('note_')],
                         [('note_on', 0), ('note_off', 320), ('note_on', 0), ('note_off', 321)])

    def test_control_modes_and_midi(self):
        # Control table: mute, two unison tones, voice 2 noise, tone overrides
        # noise, digital output, then a final rest.  Both high bytes have extra bits.
        self.player('a9 f3 8d 12 ff 8d 10 ff 60 '
                    'bd 11 10 8d 11 ff e8 60 '
                    '30 34 48 6f b8 00')
        song = TED().to_chirp(self.prg, calls=6, init_address=0x1000, play_address=0x1009)
        self.assertEqual([notes(t) for t in song.tracks], [
            [(320, 69, 321)], [(320, 69, 321), (961, 69, 321)], [(641, 38, 320)]])
        path = self.prg.with_suffix('.mid')
        MIDI().to_file(song, path)
        midi = mido.MidiFile(path)
        self.assertEqual((midi.type, midi.ticks_per_beat), (1, 9600))
        self.assertEqual([t.name for t in midi.tracks[1:]],
                         ['TED tone 1', 'TED tone 2', 'TED noise (voice 2)'])
        self.assertEqual([{m.channel for m in t if not m.is_meta} for t in midi.tracks],
                         [set(), {0}, {1}, {9}])
        self.assertEqual([m.tempo for m in midi.tracks[0] if m.type == 'set_tempo'], [500000])
        self.assertEqual([(m.control, m.value) for m in midi.tracks[2] if m.type == 'control_change'],
                         [(101, 0), (100, 0), (6, 12), (38, 0), (101, 127), (100, 127), (11, 64), (11, 127)])
        self.assertAlmostEqual(midi.length, 1922 / 19200)

    def test_reload_wrap_and_constant_output(self):
        self.player('a9 03 8d 12 ff a9 18 8d 11 ff 60 '
                    '8a 09 fe 8d 0e ff e8 60')
        song = TED().to_chirp(self.prg, calls=2, init_address=0x1000, play_address=0x100b)
        self.assertEqual(notes(song.tracks[0]), [(320, 45, 321)])

    def test_refuse_out_of_range_pitches(self):
        self.player('a9 03 8d 12 ff a9 18 8d 11 ff 60 '
                    'bd 13 10 8d 0e ff e8 60 00 90 fd')
        cap = TED().capture(self.prg, calls=3, init_address=0x1000, play_address=0x100b)
        with self.assertRaisesRegex(ChiptuneSAKContentError, 'MIDI range at call 2'):
            cap.to_chirp()
        with self.assertRaisesRegex(ChiptuneSAKContentError, 'bend range at call 1'):
            cap.to_chirp(note_pcs={0x1002})

    def test_execution_boundaries(self):
        self.player('ea 00 4c 02 10 60')  # NOP, BRK, JMP to itself, RTS
        reader = TED()
        reader.capture(self.prg, calls=1, play_address=0x1000, play_stop=0x1001, instruction_limit=1)
        for start, stop, message in ((0x1001, None, 'stopped'), (0x1002, None, 'limit'),
                                     (0x1005, 0x1006, 'before stop')):
            with self.subTest(start=start), self.assertRaisesRegex(ChiptuneSAKContentError, message):
                reader.capture(self.prg, play_address=start, play_stop=stop, instruction_limit=20)

    def test_reject_invalid_input(self):
        for data in (b'', b'\x00\x10', b'\xff\xff\x60\x60'):
            self.prg.write_bytes(data)
            with self.assertRaises(ChiptuneSAKContentError):
                TED().capture(self.prg, calls=1, play_address=0x1000)
        self.player('60')
        for bad in (dict(cals=1), dict(calls=0), dict(play_address=-1), dict(standard='C64'),
                    dict(init_stop=0x1234), dict(instruction_limit=0), dict(play_address=None)):
            with self.subTest(bad=bad), self.assertRaises(ChiptuneSAKValueError):
                TED().capture(self.prg, **dict({'calls': 1, 'play_address': 0x1000}, **bad))
