import unittest
from chiptunesak.chirp import Note
from chiptunesak.midi import MIDI
from chiptunesak.constants import project_to_absolute_path

SONG_TEST_SONG = project_to_absolute_path('tests/data/twinkle.mid')


class ChirpConversionTestCase(unittest.TestCase):
    def setUp(self):
        midi = MIDI()
        self.test_song = midi.to_chirp(SONG_TEST_SONG)
        self.test_song.quantize_from_note_name('16')
        self.test_song.remove_polyphony()

    def test_chirp_to_mchirp_to_chirp(self):
        """
        Test round_trip from chirp->mchirp->chirp
        """
        restored = self.test_song.to_mchirp().to_chirp()
        self.assertEqual(len(self.test_song.tracks), len(restored.tracks))
        for before, after in zip(self.test_song.tracks, restored.tracks):
            self.assertEqual(len(before.notes), len(after.notes))
            for a, b in zip(before.notes, after.notes):
                self.assertTrue(a.same_event(b), f'{before.name}: {a} vs {b}')

    def test_rejoin_across_barlines(self):
        self.test_song.tracks = self.test_song.tracks[:1]
        # Start one sixteenth before the barline and continue into the third bar.
        note = Note(3600, 65, 4320, 82)
        self.test_song.tracks[0].notes = [note]
        score = self.test_song.to_mchirp()
        self.assertEqual([m.get_notes()[0].duration for m in score.tracks[0].measures], [240, 3840, 240])
        restored = score.to_chirp().tracks[0].notes
        self.assertEqual(len(restored), 1)
        self.assertFalse(restored[0].tied_from)
        self.assertTrue(note.same_event(restored[0]))

    def test_chirp_to_rchirp_to_chirp(self):
        """
        Test round_trip from chirp->rchirp->chirp
        """
        restored = self.test_song.to_rchirp().to_chirp()
        self.assertEqual(len(self.test_song.tracks), len(restored.tracks))

        # RChirp infers the quarter note.  Use one scale for all three voices
        # so a displaced note or a voice that drifts out of sync fails the test.
        ratio = self.test_song.tracks[0].notes[0].duration / restored.tracks[0].notes[0].duration
        for before, after in zip(self.test_song.tracks, restored.tracks):
            after.scale_ticks(ratio)
            self.assertEqual(before.notes, after.notes)  # Pitch, duration, and count
            for a, b in zip(before.notes, after.notes):
                self.assertTrue(a.same_timing(b), f'{before.name}: {a} vs {b}')
