===============
Version History
===============

Release History
---------------

0.7.0 (2027-01-01)
++++++++++++++++++

**Upgrading:** This release requires **Python 3.12 or later**.  Create a new
virtual environment if your current one uses an older Python.  See
:ref:`What do I need to run ChiptuneSAK?` for installation instructions.

If you move measures, set the measure start only once.  Check option names
and replace the deprecated MIDI keyword ``quantize`` with ``quantization``.
Catch library exceptions rather than relying on the converter to end your program.

* Move an MChirp measure by changing its start tick.  Event start times still use song ticks, but the contents move with the measure.  See :ref:`Migrating to Measure-Relative Event Times` for iterator examples and changes to event editing.
* Keep triplet-only final measures, use the last measure's own meter, and handle songs shorter than one measure.  Preserve ties across triplet boundaries and end notes at the cut when trimming a partial measure.
* Report broken ties on conversion to Chirp and unsupported triplets in C128 BASIC and ML64 measure exports.  Export LilyPond clips without changing the source measure.
* Reject unknown option names on built-in classes.  The old MIDI keyword ``quantize`` now applies the requested grid and emits a deprecation warning.  Use ``quantization`` instead.
* Catch library errors with ``ChiptuneSAKException`` instead of ``SystemExit`` for unsupported MIDI input, compression order list mismatches, and invalid emulator byte writes.  See :ref:`Handling Errors` for migration examples.
* Compare note timing with ``same_timing()`` or all six note fields with ``same_event()``.  The ``==`` operator still compares pitch and duration.
* Clear the outgoing tie when MChirp rejoins the last fragment of a note during conversion to Chirp.
* Capture Plus/4 TED music from self-contained PRG routines and convert it to Chirp or a register-write CSV.
* Install the GoatTracker instruments with the library and honor custom instrument directories.
* Keep tempo and signature edits on MIDI export, and handle SysEx in Type 1 note tracks.
* Apply key and time signatures at their change ticks.  Report the mean error per note in fitPPQ.
* Stop a SID import if initialization or a single play call does not finish within 1,048,576 instructions.  The importer raises ``ChiptuneSAKContentError`` instead of running indefinitely.
* Refresh SID captures when capture options change.  Keep the full capture for subsequent conversions.
* Honor the compression setting that disables transposition.
* Fix selected-track quantization and C128 instrument selection.  Protect MIDI input when generating LilyPond scores.
* Limit the clean target to generated files and update broken reference links.

0.6.0 (2020-08-28)
++++++++++++++++++

Initial release at CRX 2020

Development History
-------------------

0.5.2 (2020-07-21)
++++++++++++++++++
* SID arpeggio extraction option

0.5.1 (2020-07-17)
++++++++++++++++++
* SID multispeed extraction

0.5.0 (2020-06-29)
++++++++++++++++++
* SID extraction

0.4.0 (2020-06-27)
++++++++++++++++++
* Package

0.3.2 (2020-06-22)
++++++++++++++++++
* New triplet parsing

* Expanded examples

* Frequency conversion functions added

0.3.1 (2020-06-07)
++++++++++++++++++
* Improved documentation

* SID header parsing

0.3.0 (2020-05-12)
++++++++++++++++++

* new interfaces for intermediate representations, I/O, and compression

* new class hierarchy with reflection and options

0.2.9 (2020-05-05)
++++++++++++++++++

* full conversion between intermediate representations

* new options architecture

0.2.8 (2020-04-30)
++++++++++++++++++

* Full GoatTracker instrument support

* GoatTracker instruments added

0.2.7 (2020-04-25)
++++++++++++++++++

* 6502 simulation

0.2.6 (2020-04-15)
++++++++++++++++++

* 6-voice stereo GoatTracker export

* Chirp to RChirp

0.2.5 (2020-04-04)
++++++++++++++++++

* one pass loop-based compression

0.2.4 (2020-03-20)
++++++++++++++++++

* RChirp 3-voice export to GoatTracker .sng files

* import GoatTracker to RChirp

0.2.3 (2020-03-15)
++++++++++++++++++

* RChirp to Chirp conversion

0.2.2 (2020-03-05)
++++++++++++++++++

* RChirp

0.2.1 (2020-02-27)
++++++++++++++++++

* Triplets in MChirp

0.2.0 (2020-02-24)
++++++++++++++++++

* FitPPQ algorithm to fit untethered MIDI

* Many new Chirp transformations

* Key signatures

* Major refactoring of MChirp and Chirp

* Import / Export to GoatTracker sng format

0.1.5 (2020-02-12)
++++++++++++++++++

* C128 BASIC export

* Lilypond export

0.1.4 (2020-01-15)
++++++++++++++++++

* ML64 export

0.1.3 (2020-01-07)
++++++++++++++++++

* Quantization to note names

0.1.2 (2019-12-28)
++++++++++++++++++

* Duration quantization algorithm

0.1.1 (2019-12-28)
++++++++++++++++++

* Initial commit

