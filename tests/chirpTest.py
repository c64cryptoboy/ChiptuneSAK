import copy
import unittest

from chiptunesak.midi import MIDI
from chiptunesak import chirp
from chiptunesak.constants import project_to_absolute_path
from chiptunesak.base import TimeSignatureEvent, KeySignatureEvent
from chiptunesak.errors import ChiptuneSAKValueError
from chiptunesak.key import ChirpKey

SONG_TEST_SONG = project_to_absolute_path('tests/data/twinkle.mid')
TRACK_TEST_SONG = project_to_absolute_path('tests/data/BWV_799.mid')


class NoteComparisonTestCase(unittest.TestCase):
    def test_note_comparisons(self):
        note = chirp.Note(240, 60, 480, 90)
        self.assertTrue(note.same_event(copy.copy(note)))
        self.assertTrue(note.same_timing(copy.copy(note)))
        for field, value in (('start_time', 720), ('note_num', 61), ('duration', 240),
                             ('velocity', 80), ('tied_from', True), ('tied_to', True)):
            with self.subTest(field=field):
                other = copy.copy(note)
                setattr(other, field, value)
                self.assertEqual(note == other, field not in ('note_num', 'duration'))
                self.assertEqual(note.same_timing(other), field not in ('start_time', 'duration'))
                self.assertFalse(note.same_event(other))


class SongTestCase(unittest.TestCase):
    def setUp(self):
        midi = MIDI()
        self.test_song = midi.to_chirp(SONG_TEST_SONG)

    def test_notes(self):
        """
        Tests that the total number of notes imported is correct.
        """
        self.assertEqual(sum(len(t.notes) for t in self.test_song.tracks), 143)
        self.assertEqual(max(n.note_num for t in self.test_song.tracks for n in t.notes), 69)
        self.assertEqual(max(n.duration for t in self.test_song.tracks for n in t.notes), 3840)

    def test_tracks(self):
        """
        Tests both the number and the names of extracted tracks
        """
        self.assertTupleEqual(tuple(t.name for t in self.test_song.tracks), ('Lead', 'Counter', 'Bass'))

    def test_quantization_and_polyphony(self):
        """
        Tests the quantization and polyphony functions of the ChirpSong class.
        """
        self.assertFalse(self.test_song.is_quantized())
        self.assertTrue(self.test_song.is_polyphonic())

        ts = copy.deepcopy(self.test_song)
        q_n, q_d = ts.estimate_quantization()
        self.assertEqual(q_n, 480)
        self.assertEqual(q_d, 480)

        ts.quantize(q_n, q_d)
        ts.remove_polyphony()
        self.assertTrue(ts.is_quantized())
        self.assertFalse(ts.is_polyphonic())
        self.assertEqual(ts.qticks_notes, q_n)
        self.assertEqual(ts.qticks_durations, q_d)

    def test_duration_to_note_name(self):
        """
        Test conversion of durations (in ticks) to note names
        """
        ppq = self.test_song.metadata.ppq
        known_good = 'quarter, eighth, eighth triplet, sixteenth, thirty-second, thirty-second triplet, sixty-fourth'
        test_durations = [1, 2, 3, 4, 8, 12, 16]
        test_output = ', '.join(chirp.duration_to_note_name(ppq // n, ppq) for n in test_durations)
        self.assertEqual(test_output, known_good)

    def test_measures(self):
        """
        Tests the measures handling
        """
        self.assertEqual(len(self.test_song.measures_and_beats()), 48)

    def test_modulation(self):
        test_song_mod = copy.deepcopy(self.test_song)
        test_song_mod.modulate(3, 2)

        self.assertEqual(test_song_mod.metadata.time_signature, (0, 12, 8))

        test_song_mod.modulate(2, 3)

        self.assertEqual(test_song_mod.metadata.time_signature, (0, 4, 4))

    def test_transposition(self):
        orig_notes = [n for t in self.test_song.tracks for n in t.notes]
        test_transpose = 7
        test_song_transposed = copy.deepcopy(self.test_song)
        test_song_transposed.transpose(test_transpose)
        test_notes = [n for t in test_song_transposed.tracks for n in t.notes]

        self.assertEqual(len(orig_notes), len(test_notes))
        self.assertTrue(all(n.note_num - o.note_num == test_transpose for o, n in zip(orig_notes, test_notes)))
        self.assertTrue(all(o.same_timing(n) for o, n in zip(orig_notes, test_notes)))

        orig_key_offset = self.test_song.metadata.key_signature.key.key_signature.offset
        test_key_offset = test_song_transposed.metadata.key_signature.key.key_signature.offset

        self.assertTrue((test_key_offset - orig_key_offset) % 12 == test_transpose % 12)


class ActiveSignatureTestCase(unittest.TestCase):
    def setUp(self):
        self.song = chirp.ChirpSong()
        self.song.time_signature_changes = [
            TimeSignatureEvent(0, 4, 4),
            TimeSignatureEvent(960, 3, 4),
            TimeSignatureEvent(1920, 6, 8),
        ]
        self.song.key_signature_changes = [
            KeySignatureEvent(0, ChirpKey('C')),
            KeySignatureEvent(960, ChirpKey('G')),
            KeySignatureEvent(1920, ChirpKey('F')),
        ]

    def test_get_active_time_signature_boundaries(self):
        for tick, index in [(0, 0), (1, 0), (959, 0), (960, 1), (961, 1),
                            (1919, 1), (1920, 2), (1921, 2), (10000, 2)]:
            with self.subTest(tick=tick):
                self.assertIs(self.song.get_active_time_signature(tick),
                              self.song.time_signature_changes[index])

    def test_get_active_key_signature_boundaries(self):
        for tick, index in [(0, 0), (1, 0), (959, 0), (960, 1), (961, 1),
                            (1919, 1), (1920, 2), (1921, 2), (10000, 2)]:
            with self.subTest(tick=tick):
                self.assertIs(self.song.get_active_key_signature(tick),
                              self.song.key_signature_changes[index])

    def test_get_active_signatures_without_starting_event(self):
        for attribute, lookup in [
                ('time_signature_changes', self.song.get_active_time_signature),
                ('key_signature_changes', self.song.get_active_key_signature)]:
            first_event = getattr(self.song, attribute)[0]
            for events in [[], [first_event._replace(start_time=960)]]:
                setattr(self.song, attribute, events)
                for tick in [0, 960, 1920]:
                    with self.subTest(attribute=attribute, events=events, tick=tick):
                        with self.assertRaisesRegex(ChiptuneSAKValueError, '^No starting time signature$'):
                            lookup(tick)

    def test_get_active_signatures_with_single_event(self):
        for attribute, lookup in [
                ('time_signature_changes', self.song.get_active_time_signature),
                ('key_signature_changes', self.song.get_active_key_signature)]:
            first_event = getattr(self.song, attribute)[0]
            setattr(self.song, attribute, [first_event])
            for tick in [0, 1, 960, 1920]:
                with self.subTest(attribute=attribute, tick=tick):
                    self.assertIs(lookup(tick), first_event)


class TrackTestCase(unittest.TestCase):
    def setUp(self):
        midi = MIDI()
        self.test_song = midi.to_chirp(TRACK_TEST_SONG)

    def test_quantization(self):
        for i in range(len(self.test_song.tracks)):
            with self.subTest(i=i):
                qticks = self.test_song.tracks[1].estimate_quantization()
                self.assertEqual(qticks, (120, 120))

    def test_remove_short(self):
        tmp_song = copy.deepcopy(self.test_song)

        test_duration = 120

        tmp_song.quantize(test_duration, test_duration)
        total_notes = sum(len(t.notes) for t in tmp_song.tracks)
        short_notes = sum(1 for t in tmp_song.tracks for n in t.notes if n.duration <= test_duration)
        for t in tmp_song.tracks:
            t.remove_short_notes(test_duration)

        total_notes_test = sum(len(t.notes) for t in tmp_song.tracks)
        self.assertEqual(total_notes_test + short_notes, total_notes)

    def test_set_min_note_length(self):
        tmp_song = copy.deepcopy(self.test_song)

        test_duration = 120

        tmp_song.quantize(test_duration, test_duration)
        total_notes = sum(len(t.notes) for t in tmp_song.tracks)
        short_notes = sum(1 for t in tmp_song.tracks for n in t.notes if n.duration <= test_duration)
        for t in tmp_song.tracks:
            t.set_min_note_len(test_duration * 2)

        total_notes_test = sum(len(t.notes) for t in tmp_song.tracks)
        expected_lost = short_notes // 2  # In this piece, the short notes come in pairs
        self.assertEqual(total_notes_test + expected_lost, total_notes)


if __name__ == '__main__':
    unittest.main(failfast=False)
