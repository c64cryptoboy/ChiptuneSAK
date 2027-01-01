==========================
Plus/4 TED music capture
==========================

Use :class:`~chiptunesak.ted.TED` to turn a Plus/4 music routine into an editable
Chirp song.  You can inspect the ordered register writes before deciding which
pitch changes represent notes.  Converting the same capture again does not
rerun the player.

Try a complete player
---------------------

From the source checkout, run ``python -m examples.tedCapture``.  No game,
ROM, or external emulator is needed.  The example creates a new directory
containing the PRG, ``writes.csv``, and a Type 1 MIDI file.  Listen for two
attacks on the first melody note, noise in place of the second tone on step
three, and a rest on the last step.  You should get seven melody notes, six
second-voice notes, and one noise event.

.. literalinclude:: ../examples/tedCapture.py
   :language: python

Using another player
--------------------

A PRG has a two-byte little-endian load address, but that address need not be
the music entry point.  Identify the initialization and play routines, verify
that the player runs once per video field, and choose how many calls to capture.
There is no automatic song or loop detection.  Use the actual video standard.
For example, if the routines above ran on PAL instead, one second would
contain fewer calls, and the same register values would sound a little lower.

Try this from the directory containing the example's ``player.prg``:

.. code-block:: python

    from chiptunesak import MIDI, TED

    reader = TED()
    capture = reader.capture("player.prg", standard="PAL", calls=128,
                             init_address=0x1000, play_address=0x1009)
    print(float(len(capture.frames) * capture.seconds_per_call))
    print(capture.frames[0])      # word1, word2, control
    song = capture.to_chirp()    # first pass, without note addresses
    MIDI().to_file(song, "first-pass.mid")

The example addresses belong to this player only.  The emulator starts with
zeroed RAM and registers A, X, and Y.  It loads the PRG and preserves CPU and
memory state between calls.  Use self-contained code that returns with RTS.
For inline code, supply ``init_stop`` or ``play_stop`` to stop **before** a
specific instruction with a balanced stack.  For example, start at a JSR
and stop at the instruction after it to skip a surrounding raster wait.
Do not include code that needs ROM, banking, hardware reads, interrupts, or
a variable-rate timer.  A runaway call raises an error instead of yielding
a partial transcription.

Reading the evidence
--------------------

* ``capture.writes`` and the CSV keep every emulated store to $FF0E through
  $FF12.  Call -1 is initialization.  Play calls start at zero.  The PC is
  the address of the writing instruction.  Cycles are emulated CPU cycles
  since entry, not a measurement of elapsed raster time.
* ``capture.frames`` includes even calls without stores.  The importer uses
  the two ten-bit pitch words and full $FF11 control byte at the **end** of
  each call.  Intermediate resets and rapid volume changes remain in the
  trace, not as separate notes.  Digital samples are not transcribed.
* Without ``note_pcs``, a change of nearest MIDI key starts another note.
  This can split a slide or merge two attacks on the same key.  If you can
  distinguish note assignments from effect updates, pass the **instruction
  addresses** of the note stores, not TED register addresses.  Those stores
  mark attacks.  Other changes bend the held note.  Enabling a silent voice
  still starts a note.  An out-of-range key or bend raises an error.

The two tone tracks use independent channels with a 12-semitone pitch bend
range.  A third track appears only for noise, using a General MIDI snare on
channel 10 as a stand-in for voice 2.  Expression approximates the shared
volume.  The result is not a recording of TED waveforms or phase changes.

The timing model uses the Plus/4 double clock and 114 clocks per line:
1,789,772 Hz and 262 lines for NTSC (default), or 1,773,447 Hz and 312 lines
for PAL.  The importer rounds absolute field boundaries to MIDI ticks.  The
120 QPM tempo and 9,600 ticks per quarter provide a time grid, not an estimate
of the tune's beat.  A conductor marker preserves any final rest.
