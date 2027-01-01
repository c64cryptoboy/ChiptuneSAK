=========================
Import / Export
=========================

.. contents::

I/O Base Class
-------------------

All import and export of music formats is performed by classes that inherit from the ``chiptunesak.base.ChiptuneSAKIO`` class.

Every I/O class provides the methods below.  An unsupported operation raises
``ChiptuneSAKNotImplemented``.  Check which song representation an exporter
accepts.  For example, C128 BASIC requires MChirp, and GoatTracker requires RChirp.


Import functions
++++++++++++++++

.. autoclass:: chiptunesak.base.ChiptuneSAKIO
    :members: to_chirp, to_rchirp, to_mchirp
    :noindex:

Export functions
++++++++++++++++

.. autoclass:: chiptunesak.base.ChiptuneSAKIO
    :members: to_bin, to_file
    :noindex:


Handling Errors
---------------

A batch importer can skip an unsupported MIDI file and keep going.  Catch
``ChiptuneSAKNotImplemented`` for that case, or ``ChiptuneSAKException`` for
any error defined in ``chiptunesak.errors``.

.. code-block:: python

    from chiptunesak import MIDI
    from chiptunesak.errors import ChiptuneSAKException

    reader = MIDI()
    for filename in ("first.mid", "second.mid"):
        try:
            song = reader.to_chirp(filename)
        except ChiptuneSAKException as error:
            print(f"Skipping {filename}: {error}")
            continue
        print(filename, len(song.tracks))

Python and third-party exceptions still propagate.  For example, handle
``OSError`` separately if you also want to skip missing MIDI files.

**Updating existing code:** If you caught ``SystemExit`` around a library
call, catch the appropriate exception below instead.

===========================================  ==============================
Failure                                      Exception
===========================================  ==============================
MIDI type 2 input                            ``ChiptuneSAKNotImplemented``
Order list mismatch during compression       ``ChiptuneSAKContentError``
Byte outside 0 through 255 in ``set_mem()``  ``ChiptuneSAKValueError``
===========================================  ==============================

Compression changes the song in place.  If it fails, do not export the partial
result.  Start again from the original song.

``ChiptuneSAKTypeError`` and ``ChiptuneSAKIOError`` now inherit from
``ChiptuneSAKException``.  Put specific handlers before the common handler
if you need to distinguish these cases.

The command-line conversion tools print the ChiptuneSAK error to standard
error and exit with status 1.  Python callers decide how to handle the error.

MIDI
----

.. currentmodule:: chiptunesak.midi

.. autoclass:: MIDI
    :members: to_chirp, to_file
    :show-inheritance:
    :noindex:

SID
---

.. currentmodule:: chiptunesak.sid

.. autoclass:: SID
    :members: to_rchirp, to_csv_file
    :show-inheritance:
    :noindex:

Plus/4 TED
----------

See :doc:`ted` for a runnable example and the player requirements.

.. autoclass:: chiptunesak.ted.TED
    :members: capture, to_chirp
    :noindex:

GoatTracker
---------------------

.. currentmodule:: chiptunesak.goat_tracker

.. autoclass:: GoatTracker
    :members: to_rchirp, to_bin, to_file
    :show-inheritance:
    :noindex:

Lilypond
--------

.. currentmodule:: chiptunesak.lilypond

.. autoclass:: Lilypond
    :members: to_bin, to_file
    :show-inheritance:
    :noindex:

C128 BASIC
----------

.. currentmodule:: chiptunesak.c128_basic

.. autoclass:: C128Basic
    :members: to_bin, to_file
    :show-inheritance:
    :noindex:

ML64
----

.. currentmodule:: chiptunesak.ml64

.. autoclass:: ML64
    :members: to_bin, to_file
    :show-inheritance:
    :noindex:
