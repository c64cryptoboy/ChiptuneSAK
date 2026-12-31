import unittest

from chiptunesak import one_pass_compress, rchirp


class TestTransposition(unittest.TestCase):
    compressors = (one_pass_compress.OnePassGlobal,
                   one_pass_compress.OnePassLeftToRight)

    @staticmethod
    def make_rows():
        # A short scale exercise, repeated unchanged and then shifted both ways.
        exercise = [60, 61, 62, 63]
        notes = (exercise + exercise + [n + 5 for n in exercise]
                 + [n - 5 for n in exercise] + [72])
        return [rchirp.RChirpRow(row_num=i, milliframe_num=i * 1000,
                                 note_num=note, instr_num=1, gate=True,
                                 milliframe_len=1000)
                for i, note in enumerate(notes)]

    def find_repeats(self, compressor):
        rows = self.make_rows()
        compressor.set_options(min_pattern_length=4)
        compressor.used = [False] * len(rows)
        if isinstance(compressor, one_pass_compress.OnePassGlobal):
            repeats = compressor.find_all_repeats(rows)
        else:
            repeats = compressor.find_repeats_starting_at(0, rows)
        return {(r.repeat_start, r.xform.transpose) for r in repeats
                if r.start_row == 0 and r.length >= 4}

    def test_default_preserves_untransposed_repeats(self):
        for compressor_type in self.compressors:
            with self.subTest(compressor=compressor_type.__name__):
                compressor = compressor_type()
                self.assertEqual(self.find_repeats(compressor), {(4, 0)})
                self.assertEqual(compressor.get_option('min_transpose'), 0)
                self.assertEqual(compressor.get_option('max_transpose'), 0)

    def test_documented_bounds_are_inclusive(self):
        for compressor_type in self.compressors:
            for minimum, maximum, expected in (
                    (-5, 5, {(4, 0), (8, 5), (12, -5)}),
                    (-4, 4, {(4, 0)}),
                    (5, 5, {(8, 5)}),
                    (-5, -5, {(12, -5)})):
                with self.subTest(compressor=compressor_type.__name__,
                                  minimum=minimum, maximum=maximum):
                    compressor = compressor_type()
                    compressor.set_options(min_transpose=minimum,
                                           max_transpose=maximum)
                    self.assertEqual(self.find_repeats(compressor), expected)

    def test_disable_transposition_overrides_enabled_bounds(self):
        for compressor_type in self.compressors:
            with self.subTest(compressor=compressor_type.__name__):
                compressor = compressor_type()
                compressor.set_options(min_transpose=-5, max_transpose=5)
                self.assertEqual(self.find_repeats(compressor),
                                 {(4, 0), (8, 5), (12, -5)})
                compressor.disable_transposition()
                self.assertEqual(self.find_repeats(compressor), {(4, 0)})

    def test_compressed_orderlist_and_round_trip(self):
        for compressor_type in self.compressors:
            for enabled in (False, True):
                with self.subTest(compressor=compressor_type.__name__,
                                  enabled=enabled):
                    song = rchirp.RChirpSong()
                    voice = rchirp.RChirpVoice(song)
                    song.voices.append(voice)
                    voice.rows.update({r.row_num: r for r in self.make_rows()})
                    compressor = compressor_type()
                    options = {'min_pattern_length': 4}
                    if enabled:
                        options.update(min_transpose=-5, max_transpose=5)
                    compressor.compress(song, **options)
                    transpositions = {entry.transposition
                                      for entry in voice.orderlist}
                    self.assertEqual(transpositions,
                                     {0, 5, -5} if enabled else {0})
                    self.assertTrue(song.validate_compression())


if __name__ == '__main__':
    unittest.main()
