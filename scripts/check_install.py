"""Check the installed wheel from a fresh environment outside the checkout."""

from importlib import metadata, util
from pathlib import Path
import sys
import tempfile

import mido

import chiptunesak
from chiptunesak import constants, goat_tracker, midi, rchirp


def check_install():
    distribution = metadata.distribution('chiptunesak')
    assert distribution.version == constants.CHIPTUNESAK_VERSION, (
        distribution.version, constants.CHIPTUNESAK_VERSION)
    assert distribution.metadata['Requires-Python'] == '>=3.12', distribution.metadata['Requires-Python']
    package_path = Path(chiptunesak.__file__).resolve()
    assert Path(sys.prefix).resolve() in package_path.parents, package_path
    assert not any(path.parts[0] == 'tests' for path in distribution.files), (
        'Distribution contains a top-level tests package')
    assert util.find_spec('tests') is None, 'Top-level tests is importable'

    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / 'source.mid'
        exported = Path(directory) / 'exported.mid'
        small_midi = mido.MidiFile(type=1, ticks_per_beat=480)
        track = mido.MidiTrack()
        small_midi.tracks.append(track)
        track.append(mido.Message('note_on', note=60, velocity=80, time=0))
        track.append(mido.Message('note_off', note=60, velocity=0, time=480))
        small_midi.save(str(source))
        converter = midi.MIDI()
        song = converter.to_chirp(str(source))
        converter.to_file(song, str(exported))
        restored = midi.MIDI().to_chirp(str(exported))
        assert mido.MidiFile(str(exported)).type == 1
        assert restored.metadata.ppq == 480
        assert len(restored.tracks) == 1
        notes = restored.tracks[0].notes
        assert [(note.note_num, note.start_time, note.duration, note.velocity)
                for note in notes] == [(60, 0, 480, 80)]

        song.quantize_from_note_name('16')
        score = song.to_mchirp()
        bar, = score.tracks[0].measures
        bar.start_time = 1920
        assert [offset for offset, e in bar.iter_relative_events() if isinstance(e, chiptunesak.chirp.Note)] == [0]
        moved, = score.to_chirp().tracks[0].notes
        assert moved.same_event(chiptunesak.chirp.Note(1920, 60, 480, 80))

    instruments = goat_tracker.get_ins_filenames()
    assert len(instruments) == len(set(instruments)) == 73, instruments
    assert all(name.endswith('.ins') for name in instruments), instruments
    assert 'Bass.ins' in instruments, instruments
    song = rchirp.RChirpSong()
    goat_tracker.add_gt_instrument_to_rchirp(song, 'Bass')
    assert len(song.metadata.extensions['gt.instruments']) == goat_tracker.GT_INSTR_BYTE_LEN
    print('Installed chiptunesak checks passed: version, MIDI, MChirp, 73 instruments, Bass, and no tests package')


if __name__ == '__main__':
    check_install()
