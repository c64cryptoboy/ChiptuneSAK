import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from chiptunesak import MIDI
from chiptunesak.constants import project_to_absolute_path


class FitPPQTestCase(unittest.TestCase):
    def test_mean_error_in_output_ticks(self):
        source = project_to_absolute_path('examples/data/mercantile/betrayalKrondorMercantile.mid')
        song = MIDI().to_chirp(source)
        note_count = sum(len(track.notes) for track in song.tracks)
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run(
                [sys.executable, '-m', 'tools.fitPPQ', '-s', '5.9', source, Path(folder) / 'fit.mid'],
                cwd=project_to_absolute_path('.'), check=True, capture_output=True, text=True)
        match = re.search(r'total error = ([\d.]+) ticks \(([\d.]+) ticks/note', result.stdout)
        self.assertIsNotNone(match, result.stdout)
        total, mean = map(float, match.groups())
        self.assertGreater(total, 0)
        self.assertAlmostEqual(mean, total / note_count, places=2)
