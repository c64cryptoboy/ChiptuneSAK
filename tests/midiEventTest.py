import os
import tempfile
import unittest

import mido

from chiptunesak.base import KeySignatureEvent, TempoEvent, TimeSignatureEvent
from chiptunesak.chirp import Note
from chiptunesak.key import ChirpKey
from chiptunesak.midi import MIDI


class MidiEventTest(unittest.TestCase):
    global_types = ('set_tempo', 'time_signature', 'key_signature')

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.input_path = os.path.join(self.tempdir.name, 'input.mid')
        self.output_path = os.path.join(self.tempdir.name, 'output.mid')

    def make_song(self, globals_in_note_track):
        midi = mido.MidiFile(type=1, ticks_per_beat=480)
        control = midi.add_track()
        notes = midi.add_track()
        metadata = notes if globals_in_note_track else control
        metadata.extend([
            mido.MetaMessage('set_tempo', tempo=500000),
            mido.MetaMessage('time_signature', numerator=4, denominator=4),
            mido.MetaMessage('key_signature', key='C'),
            mido.MetaMessage('set_tempo', tempo=750000, time=240),
            mido.MetaMessage('time_signature', numerator=3, denominator=4),
            mido.MetaMessage('key_signature', key='G'),
            mido.MetaMessage('marker', text='keep marker', time=30),
        ])
        notes.extend([
            mido.MetaMessage('text', text='keep text', time=15),
            mido.Message('note_on', channel=2, note=60, velocity=90, time=15),
            mido.Message('control_change', channel=2, control=1, value=42, time=30),
            mido.Message('note_off', channel=2, note=60, time=480),
        ])
        midi.save(self.input_path)
        return MIDI().to_chirp(self.input_path)

    def exported_events(self, song):
        MIDI().to_file(song, self.output_path)
        result = []
        for index, track in enumerate(mido.MidiFile(self.output_path).tracks):
            tick = 0
            for msg in track:
                tick += msg.time
                result.append((index, tick, msg))
        return result

    def global_values(self, events):
        return [(index, tick, msg.type,
                 msg.tempo if msg.type == 'set_tempo' else
                 (msg.numerator, msg.denominator) if msg.type == 'time_signature' else msg.key)
                for index, tick, msg in events if msg.type in self.global_types]

    def test_global_events_have_only_one_owner(self):
        song = self.make_song(True)
        self.assertFalse(any(event.msg.type in self.global_types
                             for track in song.tracks for event in track.other))
        self.assertEqual([(e.start_time, e.qpm) for e in song.tempo_changes], [(0, 120), (240, 80)])
        self.assertEqual([(e.start_time, e.num, e.denom) for e in song.time_signature_changes],
                         [(0, 4, 4), (240, 3, 4)])
        self.assertEqual([(e.start_time, e.key.key_name) for e in song.key_signature_changes],
                         [(0, 'C'), (240, 'G')])

    def test_global_round_trip_and_nonzero_edits(self):
        for globals_in_note_track in (False, True):
            with self.subTest(globals_in_note_track=globals_in_note_track):
                song = self.make_song(globals_in_note_track)
                original = self.global_values(self.exported_events(song))
                self.assertEqual(original, [
                    (0, 0, 'key_signature', 'C'),
                    (0, 0, 'time_signature', (4, 4)),
                    (0, 0, 'set_tempo', 500000),
                    (0, 240, 'key_signature', 'G'),
                    (0, 240, 'time_signature', (3, 4)),
                    (0, 240, 'set_tempo', 750000),
                ])
                song.tempo_changes[1] = TempoEvent(300, 60)
                song.time_signature_changes[1] = TimeSignatureEvent(300, 6, 8)
                song.key_signature_changes[1] = KeySignatureEvent(300, ChirpKey('D'))
                events = self.exported_events(song)
                self.assertEqual(self.global_values(events)[3:], [
                    (0, 300, 'key_signature', 'D'),
                    (0, 300, 'time_signature', (6, 8)),
                    (0, 300, 'set_tempo', 1000000),
                ])
                note_offset = 270 if globals_in_note_track else 0
                self.assertIn((1, note_offset + 15, 'text'),
                              [(i, tick, msg.type) for i, tick, msg in events])
                self.assertIn((1 if globals_in_note_track else 0, 270, 'marker'),
                              [(i, tick, msg.type) for i, tick, msg in events])
                self.assertIn((1, note_offset + 60, 42),
                              [(i, tick, msg.value) for i, tick, msg in events
                               if msg.type == 'control_change'])
                reimported = MIDI().to_chirp(self.output_path)
                self.assertEqual(self.global_values(self.exported_events(reimported)),
                                 self.global_values(events))

    def test_global_setters_remove_original_events(self):
        for globals_in_note_track in (False, True):
            with self.subTest(globals_in_note_track=globals_in_note_track):
                song = self.make_song(globals_in_note_track)
                song.set_qpm(60)
                song.set_time_signature(6, 8)
                song.set_key_signature('D')
                self.assertEqual(self.global_values(self.exported_events(song)), [
                    (0, 0, 'key_signature', 'D'),
                    (0, 0, 'time_signature', (6, 8)),
                    (0, 0, 'set_tempo', 1000000),
                ])

    def test_type_one_sysex_preserves_event_and_timing(self):
        midi = mido.MidiFile(type=1, ticks_per_beat=480)
        midi.add_track()
        notes = midi.add_track()
        notes.extend([
            mido.Message('sysex', data=[0x7d, 1], time=10),
            mido.Message('note_on', channel=2, note=60, velocity=90, time=20),
            mido.Message('sysex', data=[0x7d, 2], time=40),
            mido.Message('note_off', channel=2, note=60, time=480),
        ])
        midi.save(self.input_path)
        song = MIDI().to_chirp(self.input_path)
        self.assertEqual(song.tracks[0].channel, 2)
        self.assertEqual([(n.start_time, n.duration) for n in song.tracks[0].notes], [(30, 520)])
        for iteration in range(2):
            events = self.exported_events(song)
            self.assertEqual([(i, tick, tuple(msg.data)) for i, tick, msg in events
                              if msg.type == 'sysex'], [(1, 10, (0x7d, 1)), (1, 70, (0x7d, 2))])
            song = MIDI().to_chirp(self.output_path)
            self.assertEqual(len(song.tracks[0].notes), 1)
            self.assertTrue(Note(30, 60, 520, 90).same_event(song.tracks[0].notes[0]))


if __name__ == '__main__':
    unittest.main()
