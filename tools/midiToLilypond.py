import argparse
from pathlib import Path
import subprocess

from chiptunesak import midi
from chiptunesak.errors import ChiptuneSAKException
from chiptunesak.lilypond import Lilypond

"""
Prints a MIDI file to Lilypond sheet music.

NOTE:  You must have lilypond in your path for this script to work.
"""


def main():
    parser = argparse.ArgumentParser(description="Convert song into Lilypond score")
    parser.add_argument('midi_in_file', help='midi filename to import')
    parser.add_argument('out_folder', help='output folder')
    parser.add_argument('-a', '--autosort', action="store_true", help='automatically sort staves by average note')

    args = parser.parse_args()

    midi_path = Path(args.midi_in_file)
    if midi_path.suffix.lower() not in ('.mid', '.midi'):
        parser.error('input filename must have a .mid or .midi suffix')
    ly_path = midi_path.with_suffix('.ly')
    if ly_path.exists() and midi_path.samefile(ly_path):
        parser.error('Lilypond output must not refer to the MIDI input file')

    lp = Lilypond()

    if args.autosort:
        lp.set_options(autosort="True")

    print("Reading %s" % args.midi_in_file)
    chirp_song = midi.MIDI().to_chirp(args.midi_in_file, quantization='auto', polyphony=False)

    print('Converting to measures...')
    mchirp_song = chirp_song.to_mchirp()
    print('Generating lilypond...')
    lp.to_file(mchirp_song, ly_path)

    subprocess.run(['lilypond', '-o', args.out_folder, str(ly_path)], check=True)

    print("\ndone")


if __name__ == '__main__':
    try:
        main()
    except ChiptuneSAKException as error:
        raise SystemExit(str(error)) from None
