import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import mido

from chiptunesak import midi


class TestTrackTools(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.input = Path(self.temp.name) / 'input.mid'
        self.output = Path(self.temp.name) / 'output.mid'
        song = mido.MidiFile(ticks_per_beat=480)
        song.tracks.append(mido.MidiTrack([
            mido.MetaMessage('track_name', name='Track tools test'),
            mido.MetaMessage('time_signature', numerator=4, denominator=4),
            mido.MetaMessage('set_tempo', tempo=500000),
        ]))
        for channel, name in enumerate(('Lead', 'Bass', 'Harmony')):
            track = mido.MidiTrack([
                mido.MetaMessage('track_name', name=name),
                mido.Message('program_change', channel=channel, program=channel),
            ])
            for i in range(8):
                track.append(mido.Message('note_on', channel=channel,
                                          note=60 + channel + i % 3,
                                          velocity=90, time=13 if i == 0 else 15))
                track.append(mido.Message('note_off', channel=channel,
                                          note=60 + channel + i % 3, time=225))
            song.tracks.append(track)
        song.save(str(self.input))

    def run_tool(self, module, *args):
        env = os.environ.copy()
        env.pop('PYTHONPATH', None)
        return subprocess.run([sys.executable, '-B', '-m', module,
                               str(self.input), *map(str, args)],
                              cwd=str(Path(__file__).resolve().parents[1]),
                              env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True)

    def track_state(self, track):
        return (track.name, track.channel,
                [(n.start_time, n.duration, n.note_num, n.velocity) for n in track.notes],
                track.program_changes)

    def test_quantization_changes_only_selected_track(self):
        for selector in ('1', 'Bass'):
            selected = 0 if selector == '1' else 1
            for option in (('-a',), ('-q', '8'), ('-q', '8.'), ('-q', '8-3'), ('-c', '240')):
                with self.subTest(selector=selector, option=option):
                    original = midi.MIDI().to_chirp(str(self.input))
                    expected = midi.MIDI().to_chirp(str(self.input))
                    track = expected.tracks[selected]
                    if option == ('-a',):
                        track.quantize(*track.estimate_quantization())
                    else:
                        # Use the same grid as ChirpSong.quantize_from_note_name.
                        ticks = {'8.': 120, '8-3': 80}.get(option[1], 240)
                        track.quantize(ticks, ticks)
                    self.assertNotEqual(self.track_state(track),
                                        self.track_state(original.tracks[selected]))
                    result = self.run_tool('tools.trackEdit', self.output, selector, *option)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    actual = midi.MIDI().to_chirp(str(self.output))
                    self.assertEqual([self.track_state(t) for t in actual.tracks],
                                     [self.track_state(t) for t in expected.tracks])

    def test_type_two_reports_an_error_without_writing_output(self):
        song = mido.MidiFile(type=2)
        song.add_track()
        song.save(str(self.input))
        result = self.run_tool('tools.midiTransform', self.output)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn('MIDI type 2', result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        self.assertFalse(self.output.exists())

    def test_invalid_tracks_do_not_write_output(self):
        for selector in ('0', '-1', '4', 'Missing'):
            with self.subTest(selector=selector):
                result = self.run_tool('tools.trackEdit', self.output, selector, '-c', '240')
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(self.output.exists())
                self.assertNotIn('Traceback', result.stderr)

    def test_c128_instruments_change_generated_program(self):
        default_output = Path(self.temp.name) / 'default.bas'
        custom_output = Path(self.temp.name) / 'custom.bas'
        result = self.run_tool('tools.midiToC128Basic', default_output)
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.run_tool('tools.midiToC128Basic', custom_output,
                               '-i', 'Piano', 'Flute', 'Guitar')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('v1t0v2t0v3t0', default_output.read_text())
        self.assertIn('v1t0v2t4v3t5', custom_output.read_text())
        self.assertNotEqual(default_output.read_text(), custom_output.read_text())


if __name__ == '__main__':
    unittest.main()
