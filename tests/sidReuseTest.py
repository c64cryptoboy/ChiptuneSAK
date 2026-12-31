import csv
import os
import tempfile
import unittest
from unittest.mock import patch

from chiptunesak.constants import CONCERT_A, project_to_absolute_path
from chiptunesak.errors import ChiptuneSAKValueError
from chiptunesak.sid import SID, Dump, Row, SidFile


def instrumented_capture(**kwargs):
    dump = Dump()
    dump.sid_file = SidFile()
    dump.sid_file.name = b'Test'
    dump.sid_file.author = b'Test'
    dump.sid_file.released = b'Test'
    dump.arch = 'NTSC-C64'
    dump.tuning = CONCERT_A
    for index in range(int(kwargs['seconds'])):
        row = Row()
        row.null_all()
        row.play_call_num = index
        row.milliframe_num = index * 1000
        if index in (0, 4):
            row.chips[0].channels[0].note = 60 + index
            row.chips[0].channels[0].gate_on = True
        if index == 2:
            row.chips[0].vol = 7
        dump.rows.append(row)
    return dump


class SidReuseTests(unittest.TestCase):
    def setUp(self):
        self.sid = SID()
        self.sid.set_options(sid_in_filename='test.sid', seconds=6, verbose=False,
                             gcf_row_reduce=False)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.csv_filename = os.path.join(self.temp.name, 'capture.csv')

    def csv_rows(self):
        with open(self.csv_filename, newline='') as source:
            return list(csv.reader(source))

    @patch('chiptunesak.sid.SidImport.import_sid', side_effect=instrumented_capture)
    def test_capture_reused_across_conversions(self, importer):
        capture = self.sid.capture()
        self.sid.to_rchirp('test.sid', seconds=6)
        self.sid.to_csv_file(self.csv_filename, seconds=6)
        self.assertEqual(importer.call_count, 1)
        self.assertIs(self.sid.sid_dump, capture)
        self.assertEqual(len(self.csv_rows()), 7)

    def test_capture_options_changed_by_kwargs_or_set_options(self):
        changes = dict(subtune=1, seconds=8, vibrato_cents_margin=20,
                       tuning=442, arch='PAL-C64', create_gate_off_notes=False,
                       assert_gate_on_new_note=False, always_include_freq=True)
        for conversion in ('rchirp', 'csv'):
            for via_set_options in (False, True):
                for option, value in changes.items():
                    with self.subTest(conversion=conversion, set_options=via_set_options,
                                      option=option):
                        sid = SID()
                        sid.set_options(sid_in_filename='test.sid', seconds=6,
                                        gcf_row_reduce=False, verbose=False)
                        with patch('chiptunesak.sid.SidImport.import_sid',
                                   side_effect=instrumented_capture) as importer:
                            old_capture = sid.capture()
                            kwargs = {option: value}
                            if via_set_options:
                                sid.set_options(**kwargs)
                                kwargs = {}
                            if conversion == 'rchirp':
                                sid.to_rchirp('test.sid', **kwargs)
                            else:
                                sid.to_csv_file(self.csv_filename, **kwargs)
                            self.assertEqual(importer.call_count, 2)
                            self.assertIsNot(sid.sid_dump, old_capture)
                            self.assertEqual(sid.get_option(option), value)

    @patch('chiptunesak.sid.SidImport.import_sid', side_effect=instrumented_capture)
    def test_csv_changed_filename_recaptures(self, importer):
        self.sid.capture()
        self.sid.to_csv_file(self.csv_filename, sid_in_filename='other.sid')
        self.assertEqual(importer.call_count, 2)
        self.assertEqual(importer.call_args.kwargs['filename'], 'other.sid')

    @patch('chiptunesak.sid.SidImport.import_sid', side_effect=instrumented_capture)
    def test_reduction_preserves_capture_and_csv_only_activity(self, importer):
        capture = self.sid.capture()
        song = self.sid.to_rchirp('test.sid', gcf_row_reduce=True)
        self.assertEqual(len(song.voices[0].rows), 2)
        self.assertEqual(len(capture.rows), 6)
        self.sid.to_csv_file(self.csv_filename)
        rows = self.csv_rows()
        self.assertEqual([row[0] for row in rows[1:]], ['0', '2', '4'])
        self.assertEqual(rows[2][2], '7')
        self.assertEqual(len(capture.rows), 6)
        self.sid.to_csv_file(self.csv_filename, gcf_row_reduce=False, verbose=True)
        self.assertEqual(len(self.csv_rows()), 7)
        self.assertEqual(importer.call_count, 1)

    @patch('chiptunesak.sid.SidImport.import_sid', side_effect=instrumented_capture)
    def test_unknown_option_rejected_even_with_capture(self, importer):
        self.sid.capture()
        with self.assertRaises(ChiptuneSAKValueError):
            self.sid.to_rchirp('test.sid', unknown_option=True)
        with self.assertRaises(ChiptuneSAKValueError):
            self.sid.to_csv_file(self.csv_filename, unknown_option=True)
        self.assertEqual(importer.call_count, 1)

    def test_same_sid_changed_duration_matches_fresh_capture(self):
        filename = project_to_absolute_path('tests/data/Defender_of_the_Crown.sid')
        self.sid.to_rchirp(filename, seconds=0.2)
        short_rows = len(self.sid.sid_dump.rows)
        self.sid.to_rchirp(filename, seconds=0.4)
        fresh = SID()
        fresh.set_options(sid_in_filename=filename, seconds=0.4, verbose=False)
        expected = fresh.capture()
        self.assertGreater(len(self.sid.sid_dump.rows), short_rows)
        self.assertEqual(len(self.sid.sid_dump.rows), len(expected.rows))
        self.sid.to_csv_file(self.csv_filename, seconds=0.2)
        self.assertEqual(len(self.csv_rows()), short_rows + 1)


if __name__ == '__main__':
    unittest.main()
