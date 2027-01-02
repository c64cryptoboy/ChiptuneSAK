===========================
ChiptuneSAK Class Reference
===========================

.. contents::

Intermediate Representation Classes
###################################

Chirp
-----

Note
++++

To convert ``start_time`` and ``duration`` from ticks to quarter notes,
see :ref:`Reading PPQ from a ChirpSong`.
See :ref:`Comparing Notes` for a table of the fields each comparison checks.

.. autoclass:: chiptunesak.chirp.Note
    :members:

ChirpTrack
++++++++++

.. autoclass:: chiptunesak.chirp.ChirpTrack
    :members:

ChirpSong
+++++++++

.. autoclass:: chiptunesak.chirp.ChirpSong
    :members:
    :show-inheritance:

    .. py:attribute:: metadata
        :type: SongMetadata

        Read ``song.metadata.ppq`` to find out how many ticks make up one
        quarter note.  A new song defaults to 960, but MIDI import uses
        the file's PPQ.  See :ref:`MIDI Tempos and PPQ` for the units and
        :ref:`Reading PPQ from a ChirpSong` for a worked example.

        ==================  ============================================
        Field               Meaning
        ==================  ============================================
        ``ppq``             Ticks per quarter note
        ``qpm``             Initial tempo in quarter notes per minute
        ``time_signature``  Initial time signature event
        ``key_signature``   Initial key signature event
        ``name``            Song title
        ``composer``        Composer's name
        ``copyright``       Copyright notice
        ``extensions``      Dictionary for additional song data
        ==================  ============================================

MChirp
------

Rest
++++

.. autoclass:: chiptunesak.base.Rest

Triplet
+++++++

.. autoclass:: chiptunesak.base.Triplet

Measure
+++++++

See :ref:`Migrating to Measure-Relative Event Times` for a comparison of song ticks and offsets, with a worked example.

.. autoclass:: chiptunesak.mchirp.Measure
    :members:

MChirpTrack
+++++++++++

.. autoclass:: chiptunesak.mchirp.MChirpTrack
    :members:

MChirpSong
++++++++++

.. autoclass:: chiptunesak.mchirp.MChirpSong
    :members:
    :show-inheritance:

RChirp
------

RChirpRow
+++++++++

.. autoclass:: chiptunesak.rchirp.RChirpRow
    :members:

RChirpOrderEntry
++++++++++++++++

.. autoclass:: chiptunesak.rchirp.RChirpOrderEntry
    :members:

RChirpOrderList
+++++++++++++++

.. autoclass:: chiptunesak.rchirp.RChirpOrderList
    :members:

RChirpPattern
+++++++++++++

.. autoclass:: chiptunesak.rchirp.RChirpPattern
    :members:

RChirpVoice
+++++++++++

.. autoclass:: chiptunesak.rchirp.RChirpVoice
    :members:

RChirpSong
++++++++++

.. autoclass:: chiptunesak.rchirp.RChirpSong
    :members:
    :show-inheritance:


Input/Output Classes
####################

MIDI Class
----------

.. autoclass:: chiptunesak.midi.MIDI
    :members:
    :show-inheritance:

GoatTracker Class
-----------------

.. autoclass:: chiptunesak.goat_tracker.GoatTracker
    :members:
    :show-inheritance:


SID Class
---------

.. autoclass:: chiptunesak.sid.SID
    :members:
    :show-inheritance:

Plus/4 TED Classes
------------------

.. autoclass:: chiptunesak.ted.TED
    :members:
    :show-inheritance:

.. autoclass:: chiptunesak.ted.TEDCapture
    :members:

Lilypond Class
--------------

.. autoclass:: chiptunesak.lilypond.Lilypond
    :members:
    :show-inheritance:

C128 Basic Class
----------------

.. autoclass:: chiptunesak.c128_basic.C128Basic
    :members:
    :show-inheritance:

ML64 Class
----------

.. autoclass:: chiptunesak.ml64.ML64
    :members:
    :show-inheritance:

Compression Classes
###################

One-Pass Class
--------------

.. autoclass:: chiptunesak.one_pass_compress.OnePass
    :members:
    :show-inheritance:

One-Pass Global Class
+++++++++++++++++++++

.. autoclass:: chiptunesak.one_pass_compress.OnePassGlobal
    :members:
    :show-inheritance:


One-Pass Left-to-Right Class
++++++++++++++++++++++++++++

.. autoclass:: chiptunesak.one_pass_compress.OnePassLeftToRight
    :members:
    :show-inheritance:
