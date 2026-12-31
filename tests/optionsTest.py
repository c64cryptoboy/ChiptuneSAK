"""Check option names, deprecated MIDI calls, and effects on actual note data."""

from pathlib import Path
import sys
import tempfile
import unittest
import warnings

import mido

from chiptunesak import (C128Basic, ChirpSong, GoatTracker, Lilypond, MChirpSong, MIDI,
                         ML64, OnePassGlobal, OnePassLeftToRight, RChirpSong, SID)
from chiptunesak.base import ChiptuneSAKIO
from chiptunesak.errors import ChiptuneSAKValueError


class TestMidiOptions(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.filename = str(Path(folder.name) / 'off-grid.mid')
        song = mido.MidiFile(type=1, ticks_per_beat=480)
        track = song.add_track()
        for i in range(8):
            track.append(mido.Message('note_on', note=64, time=127 if i == 0 else 128))
            track.append(mido.Message('note_off', note=64, time=112))
        song.save(self.filename)

    def notes(self, reader, **options):
        song = reader.to_chirp(self.filename, **options)
        return [(n.start_time, n.duration) for n in song.tracks[0].notes]

    def test_default_and_canonical_name(self):
        with warnings.catch_warnings():
            warnings.simplefilter('error', DeprecationWarning)
            self.assertEqual(self.notes(MIDI())[0], (127, 112))
            self.assertEqual(self.notes(MIDI(), quantization='16')[0], (120, 120))

    def test_deprecated_spelling_matches_canonical_notes(self):
        for value in ('16', 'auto'):
            with self.subTest(value=value):
                expected = self.notes(MIDI(), quantization=value)
                self.assertNotEqual(expected, self.notes(MIDI()))
                with self.assertWarnsRegex(DeprecationWarning, 'quantization') as warning:
                    actual = self.notes(MIDI(), quantize=value)
                if sys.version_info >= (3, 12):
                    self.assertEqual(Path(warning.filename).resolve(), Path(__file__).resolve())
                self.assertEqual(actual, expected)

    def test_both_spellings_in_one_call(self):
        reader = MIDI()
        with self.assertWarns(DeprecationWarning):
            self.assertEqual(self.notes(reader, quantize='16', quantization='16')[0], (120, 120))
        for options in (dict(quantize='16', quantization='8'), dict(quantization='8', QUANTIZE='16')):
            with self.assertRaisesRegex(ChiptuneSAKValueError, 'quantiz'):
                self.notes(reader, **options)
        self.assertEqual(self.notes(reader)[0], (120, 120))

    def test_set_options_and_reuse(self):
        reader = MIDI()
        with self.assertWarnsRegex(DeprecationWarning, 'quantization'):
            reader.set_options(Quantize='16')
        self.assertEqual(reader.get_options(), {'quantization': '16'})
        self.assertEqual(self.notes(reader)[0], (120, 120))
        self.assertEqual(self.notes(reader, QUANTIZATION='8')[0], (240, 240))
        with self.assertWarns(DeprecationWarning):
            self.assertEqual(self.notes(reader, quantize='16')[0], (120, 120))
        self.assertEqual(self.notes(reader, quantization=None)[0], (127, 112))

    def test_typo_does_not_apply_other_updates(self):
        reader = MIDI()
        with self.assertRaisesRegex(ChiptuneSAKValueError, 'quantizaton'):
            self.notes(reader, polyphony=False, quantizaton='16')
        self.assertEqual(reader.get_options(), {})


class TestOptionNames(unittest.TestCase):
    def test_builtins_reject_unknown_names_before_updating(self):
        for cls, valid in (
                (ChirpSong, dict(arch='PAL-C64', trim_partial=True)),
                (MChirpSong, {}), (RChirpSong, dict(milliframes_per_quarter=5000)),
                (C128Basic, dict(format='bas')), (SID, dict(seconds=1)),
                (Lilypond, dict(autosort=True)), (ML64, dict(format='compact')),
                (GoatTracker, dict(subtune=1)), (MIDI, dict(keyswitch=False)),
                (OnePassGlobal, dict(min_pattern_length=8)),
                (OnePassLeftToRight, dict(max_transpose=5))):
            with self.subTest(cls=cls.__name__):
                obj = cls()
                before = obj.get_options().copy()
                with self.assertRaisesRegex(ChiptuneSAKValueError, 'bad_name'):
                    obj.set_options(**valid, bad_name=True)
                self.assertEqual(obj.get_options(), before)
                obj.set_options(**valid)
                for name, value in valid.items():
                    self.assertEqual(obj.get_option(name), value)

    def test_invalid_options_leave_existing_files_alone(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'existing'
            for exporter, song in ((GoatTracker(), RChirpSong()), (ML64(), ChirpSong()),
                                   (Lilypond(), MChirpSong()), (C128Basic(), MChirpSong()),
                                   (MIDI(), ChirpSong())):
                with self.subTest(exporter=exporter.cts_type()):
                    path.write_bytes(b'original')
                    with self.assertRaisesRegex(ChiptuneSAKValueError, 'formet'):
                        exporter.to_file(song, str(path), formet='typo')
                    self.assertEqual(path.read_bytes(), b'original')

    def test_c128_format_check(self):
        exporter = C128Basic()
        with self.assertRaises(ChiptuneSAKValueError):
            exporter.set_options(format='typo')
        self.assertEqual(exporter.get_option('format'), 'prg')
        exporter.set_options(FORMAT='ascii')
        self.assertEqual(exporter.get_option('format'), 'bas')

    def test_min_length_is_not_a_compressor_option(self):
        for cls in (OnePassGlobal, OnePassLeftToRight):
            with self.subTest(cls=cls.__name__):
                with self.assertRaisesRegex(ChiptuneSAKValueError, 'min_length'):
                    cls().compress(RChirpSong(), min_length=32)

    def test_extension_can_define_its_own_options(self):
        class CustomExporter(ChiptuneSAKIO):
            pass

        exporter = CustomExporter()
        exporter.set_options(Custom_Name='value')
        self.assertEqual(exporter.get_option('custom_name'), 'value')
