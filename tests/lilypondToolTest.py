import contextlib
import io
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from chiptunesak import Lilypond, MIDI


TOOL = Path(__file__).resolve().parents[1] / 'tools' / 'midiToLilypond.py'


class TestMidiToLilypondTool(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.fixture = Path(__file__).parent / 'data' / 'BWV_775.mid'

    def copy_midi(self, name):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(str(self.fixture), str(path))
        return path

    def run_tool(self, source, render_error=None, output=None):
        if output is None:
            output = io.StringIO()
        renderer = mock.Mock(side_effect=render_error)
        argv = ['midiToLilypond', str(source), str(self.root / 'output scores')]
        with mock.patch('sys.argv', argv), \
                mock.patch.object(subprocess, 'run', renderer), \
                contextlib.redirect_stdout(output):
            runpy.run_path(str(TOOL), run_name='__main__')
        return renderer, output.getvalue()

    def test_supported_suffixes_and_spaces_preserve_input(self):
        for suffix in ('.mid', '.midi', '.MID', '.MIDI'):
            with self.subTest(suffix=suffix):
                source = self.copy_midi('folder.mid with spaces/score name' + suffix)
                original = source.read_bytes()
                renderer, output = self.run_tool(source)
                score = source.with_suffix('.ly')
                self.assertEqual(source.read_bytes(), original)
                self.assertIn('\\version', score.read_text())
                renderer.assert_called_once_with(
                    ['lilypond', '-o', str(self.root / 'output scores'), str(score)],
                    check=True)
                self.assertIn('done', output)

    def test_other_suffixes_rejected_before_reading_or_writing(self):
        for name in ('score.ly', 'score', 'score.mid.backup'):
            with self.subTest(name=name):
                source = self.copy_midi(name)
                original = source.read_bytes()
                with mock.patch.object(MIDI, 'to_chirp') as reader, \
                        mock.patch.object(Lilypond, 'to_file') as writer, \
                        contextlib.redirect_stderr(io.StringIO()), \
                        self.assertRaises(SystemExit) as error:
                    self.run_tool(source)
                self.assertEqual(error.exception.code, 2)
                reader.assert_not_called()
                writer.assert_not_called()
                self.assertEqual(source.read_bytes(), original)

    def test_existing_output_alias_rejected(self):
        for alias_kind in ('symlink', 'hardlink'):
            with self.subTest(alias_kind=alias_kind):
                source = self.copy_midi(alias_kind + '.midi')
                original = source.read_bytes()
                score = source.with_suffix('.ly')
                if alias_kind == 'symlink':
                    score.symlink_to(source)
                else:
                    os.link(str(source), str(score))
                with mock.patch.object(MIDI, 'to_chirp') as reader, \
                        contextlib.redirect_stderr(io.StringIO()), \
                        self.assertRaises(SystemExit) as error:
                    self.run_tool(source)
                self.assertEqual(error.exception.code, 2)
                reader.assert_not_called()
                self.assertEqual(source.read_bytes(), original)

    def test_renderer_failure_does_not_report_success(self):
        source = self.copy_midi('render failure.mid')
        output = io.StringIO()
        with self.assertRaises(subprocess.CalledProcessError):
            self.run_tool(source, subprocess.CalledProcessError(1, 'lilypond'), output)
        self.assertNotIn('done', output.getvalue())
        self.assertEqual(source.read_bytes(), self.fixture.read_bytes())


if __name__ == '__main__':
    unittest.main()
