"""The measure owns the position.  Chirp notes and public start times use song ticks."""
import copy
import unittest

import mido

from chiptunesak import C128Basic, ChirpSong, Lilypond, MIDI, ML64
from chiptunesak.base import (KeySignatureEvent, MeasureMarker, OtherMidiEvent, ProgramEvent,
                              Rest, TempoEvent, TimeSignatureEvent, Triplet)
from chiptunesak.chirp import ChirpTrack, Note
from chiptunesak.constants import project_to_absolute_path
from chiptunesak.errors import ChiptuneSAKContentError
from chiptunesak.key import ChirpKey
from chiptunesak.mchirp import Measure


def make_song(*notes):
    song = ChirpSong()
    song.metadata.ppq = 960
    song.set_time_signature(4, 4)
    song.set_key_signature('C')
    song.set_qpm(120)
    track = ChirpTrack(song)
    song.tracks.append(track)
    track.notes = list(notes)
    song.quantize(80, 80)
    return song


class MeasureTimingTest(unittest.TestCase):
    def test_repeated_phrase(self):
        song = MIDI().to_chirp(project_to_absolute_path('tests/data/twinkle.mid'),
                               quantization='16', polyphony=False)
        score = song.to_mchirp()
        measures = score.tracks[0].measures
        for i in (4, 6):
            bar = measures[i]
            notes = [pair for pair in bar.iter_relative_events() if isinstance(pair.event, Note)]
            self.assertEqual([pair.offset for pair in notes], [0, 960, 1920, 2880])
            self.assertEqual([e.start_time for _, e in notes], [3840 * i + n * 960 for n in range(4)])
            self.assertEqual([tick for tick, e in bar.iter_absolute_events() if isinstance(e, Note)],
                             [e.start_time for e in bar.get_notes()])
        restored = score.to_chirp()
        self.assertEqual(len({n.start_time for n in restored.tracks[0].notes}), 42)
        self.assertEqual(sum(len(t.notes) for t in restored.tracks), 143)

    def test_move_with_metadata(self):
        song = make_song(Note(0, 60, 960), Note(3840, 65, 480, 73))
        song.time_signature_changes.append(TimeSignatureEvent(3840, 3, 4))
        song.key_signature_changes.append(KeySignatureEvent(3840, ChirpKey('D')))
        song.tempo_changes.append(TempoEvent(4320, 90))
        song.tracks[0].program_changes = [ProgramEvent(3840, 7)]
        msg = mido.Message('control_change', control=1, value=80)
        song.tracks[0].other = [OtherMidiEvent(4000, msg)]
        song.other = [OtherMidiEvent(4080, mido.MetaMessage('marker', text='fixed'))]
        score = song.to_mchirp()
        first, bar = score.tracks[0].measures
        self.assertEqual(bar.duration, 2880)
        self.assertFalse(any(isinstance(e, ProgramEvent) for e in first.events))
        expected = [(0, MeasureMarker), (0, TimeSignatureEvent), (0, KeySignatureEvent),
                    (0, ProgramEvent), (0, Note), (160, OtherMidiEvent), (480, TempoEvent), (480, Rest)]
        note = bar.get_notes()[0]
        before = score.to_chirp()
        for start in (3840, 7680, 11520):
            bar.start_time = start
            positions = list(bar.iter_relative_events())
            self.assertEqual(len(positions), len(expected))
            for (offset, event), (want, kind) in zip(positions, expected):
                self.assertEqual(offset, want)
                self.assertIsInstance(event, kind)
                self.assertEqual(event.start_time, start + want)
            self.assertEqual(note.start_time, start)
            self.assertEqual(score.get_time_signature(start), TimeSignatureEvent(start, 3, 4))
            self.assertEqual(score.get_key_signature(start), KeySignatureEvent(start, ChirpKey('D')))
            restored = score.to_chirp()
            self.assertEqual(restored.time_signature_changes[-1], TimeSignatureEvent(start, 3, 4))
            self.assertEqual(restored.key_signature_changes[-1], KeySignatureEvent(start, ChirpKey('D')))
            self.assertEqual(restored.tempo_changes, [TempoEvent(0, 120), TempoEvent(start + 480, 90)])
            self.assertEqual(restored.tracks[0].program_changes, [ProgramEvent(start, 7)])
            self.assertEqual(restored.tracks[0].other, [OtherMidiEvent(start + 160, msg)])
            self.assertEqual(restored.other, song.other)
            self.assertTrue(restored.tracks[0].notes[1].same_event(Note(start, 65, 480, 73)))
        note.velocity = 55
        self.assertEqual(score.to_chirp().tracks[0].notes[1].velocity, 55)
        for original in song, before:
            self.assertTrue(original.tracks[0].notes[1].same_event(Note(3840, 65, 480, 73)))

    def test_triplet_only_final_bar(self):
        # The middle triplet slot sounds.  Both rests use the bar as their origin.
        song = make_song(Note(0, 62, 960), Note(5120, 70, 320, 84))
        song.tempo_changes.append(TempoEvent(5040, 72))
        score = song.to_mchirp()
        first, bar = score.tracks[0].measures
        group, = [e for e in bar.events if isinstance(e, Triplet)]
        self.assertEqual(group.start_time, 4800)
        self.assertEqual([e.start_time for e in group.content], [4800, 5120, 5440])
        group.content = list(group.content)
        bar.start_time = 7680
        self.assertEqual([e.start_time for e in group.content], [8640, 8960, 9280])
        self.assertEqual([off for off, _ in bar.iter_relative_events(expand_triplets=True)],
                         [0, 0, 960, 1200, 1280, 1600, 1920])
        self.assertEqual([t for t, _ in bar.iter_absolute_events(expand_triplets=True)],
                         [7680, 7680, 8640, 8880, 8960, 9280, 9600])
        self.assertTrue(score.to_chirp().tracks[0].notes[-1].same_event(Note(8960, 70, 320, 84)))
        self.assertIn(r'\tuplet 3/2', Lilypond().to_bin(score, format='clip', measures=[bar]))

    def test_unsupported_triplet_export(self):
        score = make_song(Note(0, 62, 960), Note(5120, 70, 320)).to_mchirp()
        for exporter, fmt in ((C128Basic(), 'bas'), (ML64(), 'measures')):
            with self.subTest(fmt=fmt):
                with self.assertRaisesRegex(ChiptuneSAKContentError, 'triplets'):
                    exporter.to_bin(score, format=fmt)

    def test_triplet_grid_starts_at_barline(self):
        song = make_song(Note(1760, 70, 320))
        song.set_time_signature(3, 8)
        bar = song.to_mchirp().tracks[0].measures[1]
        self.assertEqual(bar.start_time, 1440)
        group, = [e for e in bar.events if isinstance(e, Triplet)]
        self.assertEqual(group.start_time, 1440)
        self.assertEqual([e.start_time for e in group.content], [1440, 1760, 2080])

    def test_tie_across_triplet_and_barline(self):
        song = make_song(Note(1920, 64, 320), Note(2560, 65, 1520))
        notes = song.to_mchirp().to_chirp().tracks[0].notes
        self.assertEqual(len(notes), 2)
        self.assertTrue(notes[1].same_event(Note(2560, 65, 1520)))

    def test_trim_partial_ends_note_at_cut(self):
        score = make_song(Note(3600, 65, 480)).to_mchirp(trim_partial=True)
        note, = score.to_chirp().tracks[0].notes
        self.assertTrue(note.same_event(Note(3600, 65, 240)))

    def test_short_song_and_live_edits(self):
        score = make_song(Note(240, 60, 480)).to_mchirp()
        bar, = score.tracks[0].measures
        self.assertEqual(bar.duration, 3840)
        bar.start_time = 3840
        bar.events.insert(1, ProgramEvent(3920, 12))
        bar.events[1:2] = [ProgramEvent(4000, 14)]
        bar.events.sort(key=Measure._sort_order)
        bar.get_notes()[0].start_time = 4160
        other = copy.deepcopy(bar)
        other.start_time = 7680
        self.assertEqual(other.get_notes()[0].start_time, 8000)
        self.assertIn(ProgramEvent(7840, 14), other.events)
        self.assertEqual(bar.get_notes()[0].start_time, 4160)
        self.assertEqual(score.to_chirp().tracks[0].program_changes, [ProgramEvent(4000, 14)])

    def test_move_tied_group(self):
        song = make_song(Note(3600, 65, 4320, 82))
        score = song.to_mchirp()
        for bar in score.tracks[0].measures:
            bar.start_time += 3840
        notes = score.to_chirp().tracks[0].notes
        self.assertEqual(len(notes), 1)
        self.assertTrue(notes[0].same_event(Note(7440, 65, 4320, 82)))
        score.tracks[0].measures.pop()
        with self.assertRaises(ChiptuneSAKContentError):
            score.to_chirp()
