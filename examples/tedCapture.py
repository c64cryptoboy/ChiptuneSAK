"""Build a tiny NTSC Plus/4 player and capture two tones and a noise passage."""

from pathlib import Path
from tempfile import mkdtemp

from chiptunesak import MIDI, TED


# The play routine runs once per field.  X counts fields and Y selects one
# of eight steps.  The first two steps repeat the melody note deliberately.
player = bytes.fromhex(
    '00 10 '                       # PRG load address $1000
    'a9 03 8d 12 ff 8d 10 ff 60 '  # $1000: set both high pitch registers, RTS
    '8a 29 0f d0 18 '              # $1009: skip table reads unless X is a multiple of 16
    '8a 4a 4a 4a 4a a8 '           # $100e: Y = X / 16
    'b9 28 10 8d 0e ff '           # $1014: melody, store at $1017
    'b9 30 10 8d 0f ff '           # $101a: second voice, store at $101d
    'b9 38 10 8d 11 ff '           # $1020: shared control and volume
    'e8 60 '                       # $1026: INX, RTS
    '55 55 70 80 94 80 70 00 '     # $1028: melody low bytes
    '01 29 50 01 29 01 29 00 '     # $1030: second voice low bytes
    '36 36 56 36 36 36 36 00'      # $1038: noise on step three, rest on step eight
)


if __name__ == '__main__':
    folder = Path(mkdtemp(prefix='ted-', dir='.'))
    prg = folder / 'player.prg'
    prg.write_bytes(player)
    capture = TED().capture(prg, init_address=0x1000, play_address=0x1009, calls=128)
    capture.to_csv_file(folder / 'writes.csv')
    song = capture.to_chirp(note_pcs={0x1017, 0x101d})
    MIDI().to_file(song, folder / 'music.mid')
    for track in song.tracks:
        print(track.name, len(track.notes))
    print('Files:', folder.resolve())
