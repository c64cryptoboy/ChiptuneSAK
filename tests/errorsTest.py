import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import mido

from chiptunesak import (C128Basic, ChirpSong, GoatTracker, MIDI, OnePassGlobal,
                         OnePassLeftToRight, RChirpSong, rchirp, sid)
from chiptunesak.emulator_6502 import Cpu6502Emulator
from chiptunesak.errors import (ChiptuneSAKException, ChiptuneSAKContentError,
                                ChiptuneSAKIOError, ChiptuneSAKNotImplemented,
                                ChiptuneSAKTypeError, ChiptuneSAKValueError)
from chiptunesak.thin_c64_emulator import ThinC64Emulator


class LibraryErrorTest(unittest.TestCase):
    def test_type_two_does_not_end_a_batch(self):
        reader = MIDI()
        errors = io.StringIO()
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / 'type2.mid')
            song = mido.MidiFile(type=2)
            song.add_track()
            song.save(path)
            with contextlib.redirect_stderr(errors), self.assertRaisesRegex(ChiptuneSAKNotImplemented, 'MIDI type 2'):
                reader.to_chirp(path)
            self.assertEqual(errors.getvalue(), '')
            self.assertTrue(reader.to_chirp(str(Path(__file__).parent / 'data' / 'twinkle.mid')).tracks)

    def test_common_handler_catches_existing_type_and_io_errors(self):
        with self.assertRaises(ChiptuneSAKException) as error:
            GoatTracker().to_rchirp('not-a-song.txt')
        self.assertIsInstance(error.exception, ChiptuneSAKIOError)
        with self.assertRaises(ChiptuneSAKException) as error:
            ChirpSong(ChirpSong())
        self.assertIsInstance(error.exception, ChiptuneSAKTypeError)

    def test_exporters_require_the_right_intermediate_representation(self):
        for exporter in (GoatTracker(), C128Basic()):
            with self.subTest(exporter=exporter), self.assertRaises(ChiptuneSAKTypeError):
                exporter.to_bin(ChirpSong())

    def test_invalid_option_and_chip_count(self):
        with self.assertRaises(ChiptuneSAKValueError):
            GoatTracker().set_options(max_pattern_len=0)
        with self.assertRaises(ChiptuneSAKValueError):
            sid.Row(num_chips=4)

    def test_invalid_byte_does_not_write_memory(self):
        for cpu in (Cpu6502Emulator(), ThinC64Emulator()):
            for value in (-1, 256):
                with self.subTest(cpu=type(cpu).__name__, value=value):
                    with self.assertRaises(ChiptuneSAKValueError):
                        cpu.set_mem(4096, value)
                    self.assertEqual(cpu.memory[4096], 0)
                    self.assertEqual(cpu.mem_usage[4096], 0)

    def test_compressors_report_orderlist_failure(self):
        for compressor in (OnePassGlobal(), OnePassLeftToRight()):
            with self.subTest(compressor=type(compressor).__name__):
                song = RChirpSong()
                voice = rchirp.RChirpVoice(song)
                song.voices.append(voice)
                voice.rows[0] = rchirp.RChirpRow(row_num=0, milliframe_num=0, milliframe_len=1000,
                                                 note_num=60, gate=True)
                compressor.compress(song)
                self.assertTrue(song.compressed)
                # Force a validation failure on a second attempt with the same song.
                with mock.patch.object(compressor, 'validate_orderlist', return_value=False):
                    with self.assertRaisesRegex(ChiptuneSAKContentError, 'Orderlist mismatch'):
                        compressor.compress(song)
                self.assertFalse(song.compressed)
