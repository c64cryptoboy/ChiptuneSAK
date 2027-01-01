=======================================
Introduction
=======================================

.. contents::

ChiptuneSAK
-----------

**C**\ hiptune **S**\ wiss **A**\ rmy **K**\ nife is a Python music processing toolset for note data.  It can transform music originating from (or being imported into) a constrained playback environment.  The goal of ChiptuneSAK is to take some of the tedium out of processing chiptune music.

A typical ChiptuneSAK workflow would consist of these steps:

#. Import note data from a music format

#. Convert data into Chirp (**Ch**\ iptuneSAK **I**\ ntermediate **R**\ e\ **P**\ resentation), which can be processed and transformed in many ways

#. Manipulate or transform the note data

#. Export note data to a (potentially different) music format

The initial focus of ChiptuneSAK is on Commodore music, but the tools can be extended to other “chiptune” platforms.


What can I do with ChiptuneSAK?
+++++++++++++++++++++++++++++++

Our `CRX2020 <http://www.crxevent.com>`_ announcement `slides <https://github.com/c64cryptoboy/ChiptuneSAK/tree/master/docs/crx2020PresentationSlides.pdf>`_ and `presentation <https://www.youtube.com/watch?v=6Pul9pwOtjc>`_ give several examples of the kinds of things you can do with these tools, including:

* Import music from C64 SIDs and turn it into sheet music

*  Perform transformations on music note data, including transposition, tempo changes, separation of chords, trimming, time shifting, quantizing, and metric modulation.

*  Convert music from MS-DOS games into C64 SIDs

*  Automatically generate C128 BASIC music programs


What do I need to run ChiptuneSAK?
++++++++++++++++++++++++++++++++++

ChiptuneSAK 0.7.0 requires **Python 3.12 or later** on Windows, macOS, and
Linux.  If your virtual environment uses an older interpreter, create a new
one with Python 3.12 or later.  To check the interpreter, install the library,
and check the installed version, run:

.. code-block:: console

    $ python --version
    $ python -m pip install "chiptunesak>=0.7.0"
    $ python -c "from importlib.metadata import version; print(version('chiptunesak'))"

The latest manual may describe changes that are not yet on
`PyPI <https://pypi.org/project/chiptunesak/>`_.  If the version you need is
not listed, use a `checkout <https://github.com/c64cryptoboy/ChiptuneSAK>`_
and run ``python -m pip install .`` from the project root.  The library includes
the GoatTracker instruments.  For the examples, test data, and command-line
tools, use the checkout and follow the development instructions in the README.


What are some limitations of ChiptuneSAK?
+++++++++++++++++++++++++++++++++++++++++

ChiptuneSAK is primarily concerned with processing note *content* as opposed to musical *timbre*.  It is *not* a tool for:

*  Editing and tweaking instruments or particular sounds

*  Processing waveform music, such as MP3 or WAV files

*  Processing of sound effects


How mature is ChiptuneSAK?
++++++++++++++++++++++++++

ChiptuneSAK is still in **alpha**.  Interfaces can change before 1.0.
Check the :ref:`Version History` before upgrading.  For 0.7.0, see
:ref:`Migrating to Measure-Relative Event Times` if you edit measures,
and :ref:`Handling Errors` if your code handles conversion failures.
