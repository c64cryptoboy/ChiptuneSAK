"""Regression tests for GoatTracker instrument directory handling."""

from pathlib import Path
import tempfile
import unittest
from unittest import mock

from chiptunesak import constants, goat_tracker, rchirp


class TestGoatTrackerPaths(unittest.TestCase):
    def setUp(self):
        self.root = Path(constants.project_to_absolute_path(''))
        self.temp = tempfile.TemporaryDirectory(dir=str(self.root))
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.name = 'UniqueCustomPathInstrument'
        self.instrument = goat_tracker.GtInstrument(
            attack_decay=0x35, sustain_release=0xA6, inst_name='Custom path')
        self.data = b'GTI5' + self.instrument.to_bytes() + b'\x00' * 4
        (self.directory / (self.name + '.ins')).write_bytes(self.data)

    def assert_both_loaders(self, name, expected, **kwargs):
        song = rchirp.RChirpSong()
        goat_tracker.add_gt_instrument_to_rchirp(song, name, **kwargs)
        self.assertEqual(song.metadata.extensions['gt.instruments'], expected)
        parsed = goat_tracker.GTSong()
        parsed.add_gt_instrument_to_parsed_gt(name, **kwargs)
        self.assertEqual(parsed.instruments[-1].to_bytes(), expected)

    def test_custom_absolute_directory_without_trailing_slash(self):
        self.assert_both_loaders(self.name, self.instrument.to_bytes(),
                                 path=str(self.directory))

    def test_custom_project_relative_directory_without_trailing_slash(self):
        self.assert_both_loaders(self.name, self.instrument.to_bytes(),
                                 path=str(self.directory.relative_to(self.root)))

    def test_missing_custom_file_reports_filename(self):
        missing = str(self.directory / 'MissingCustomInstrument.ins')
        for loader in ('rchirp', 'parsed'):
            with self.subTest(loader=loader):
                with self.assertRaises(FileNotFoundError) as caught:
                    if loader == 'rchirp':
                        goat_tracker.add_gt_instrument_to_rchirp(
                            rchirp.RChirpSong(), 'MissingCustomInstrument', path=str(self.directory))
                    else:
                        goat_tracker.GTSong().add_gt_instrument_to_parsed_gt(
                            'MissingCustomInstrument', path=str(self.directory))
                self.assertEqual(caught.exception.filename, missing)

    def test_checkout_defaults_and_enumeration(self):
        resource_root = self.directory / 'no_packaged_instruments'
        resource_root.mkdir()
        with mock.patch.object(goat_tracker, 'files', return_value=resource_root):
            names = goat_tracker.get_ins_filenames()
            self.assertIn('SimpleTriangle.ins', names)
            expected = bytearray(
                (self.root / goat_tracker.DEFAULT_INSTR_PATH / 'SimpleTriangle.ins').read_bytes()[4:29])
            # Loading into empty tables relocates the wavetable pointer to the first row.
            expected[2] = 1
            self.assert_both_loaders('SimpleTriangle', expected)

    def test_packaged_defaults_and_enumeration(self):
        resources = self.directory / 'gtInstruments'
        resources.mkdir()
        (resources / (self.name + '.ins')).write_bytes(self.data)
        (resources / 'ignored.txt').write_text('not an instrument')
        (resources / 'directory.ins').mkdir()
        with mock.patch.object(goat_tracker, 'files', return_value=self.directory) as resource_files:
            with mock.patch.object(constants, 'project_to_absolute_path',
                                   side_effect=AssertionError('checkout fallback used')):
                self.assertEqual(goat_tracker.get_ins_filenames(), [self.name + '.ins'])
                self.assert_both_loaders(self.name, self.instrument.to_bytes())
                self.assert_both_loaders(self.name, self.instrument.to_bytes(),
                                         path=goat_tracker.DEFAULT_INSTR_PATH)
            resource_files.assert_called_with('chiptunesak')


if __name__ == '__main__':
    unittest.main()
