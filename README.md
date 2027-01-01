# ChiptuneSAK

![logo](https://raw.githubusercontent.com/c64cryptoboy/ChiptuneSAK/master/res/logoSmall.png)

ChiptuneSAK (**S**wiss **A**rmy **K**nife) is a generalized pipeline for processing music note data and targeting various constrained playback environments.

ChiptuneSAK can import music from many formats and converts it to a common representation called chirp (**CH**iptunesak **I**ntermediate **R**e**P**resentation).  Chirp can be processed and transformed in many ways, and then exported to various playback formats and environments.

Read the [manual](https://chiptunesak.readthedocs.io/en/latest/) or check the [version history](https://chiptunesak.readthedocs.io/en/latest/changelog.html) before upgrading.
 
## Background
In the past, we've written a number of one-off note data processing tools for previous projects (e.g. the  [ten-Commodore Orchestrion](https://hackaday.com/2019/09/07/how-many-commodores-does-it-take-to-crack-a-nut/), an Unknown Realm Bard midi->ml64 importer, etc.).  And with more similar projects on the way, it became apparent that there were opportunities to introduce generality and reusability into our processing pipelines.  Therefore, our separate efforts have been redirected into this library.  Its workflow is inspired by the LLVM compiler framework, which accepts many programming languages, "raises" them to a common intermediate format that can be manipulated, then "lowers" the code to many target platforms.

## Team

* David Knapp: core developer
* David Youd: core developer
* Ian Lee: python practices consultant

* We are particularly grateful to:
    * Hasse Axəlsson-Svala: For offering up much-needed GoatTracker and GoatTracker stereo sample data
    * Markus Brenner: For providing an Apple II Mockingboard Ultima music import example in our framework


## Project Status

The code is currently in an alpha state.  Fundamental data representations have mostly stabilized.  We are currently working on a variety of concrete importers and exporters from which to continue to generalize the processing pipeline. These importers and exporters include:

### Music importers

* Standard [MIDI](https://midi.org/standard-midi-files) file (type 0 or 1):  Contains note on/off events in delta time format
* Commodore Plus/4 TED: [capture a self-contained music routine](https://chiptunesak.readthedocs.io/en/latest/ted.html) from a PRG using known entry points and one call per video field.
* Commodore 64 [SID files](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/SID_file_format.txt): C64 code that plays music (minus the playloop), wrapped with metadata and well-defined entry points.  ChiptuneSAK supports PSID and some RSID.  The importer is proposed as open-source alternative to SID2MIDI.
* [GoatTracker 2](https://sourceforge.net/p/goattracker2/code/HEAD/tree/): A Commodore 64 pattern-based music editor for Windows/linux/MacOS
* [GoatTracker 2 Stereo](https://sourceforge.net/projects/goattracker2/files/GoatTracker%202%20Stereo/) (2SID)

#### Importers: under development

* TBD

#### Importers: proposed

* Subset of [MusicXML](https://www.musicxml.com/for-developers/): A digital sheet music interchange format
* [MOD](https://wiki.multimedia.cx/index.php/Protracker_Module) (Amiga Module) files
* [NSF](https://wiki.nesdev.com/w/index.php/NSF) (Nintendo Sound Format).  We already have a pure-python 6502 emulator working for the C64 SID importer that can be reused.
* [SAP](http://asap.sourceforge.net/sap-format.html) (Slight Atari Player).  Atari 8-bit music file, again 6502-based.
* Many opportunities with VGM (Video Game Music)  -- a sample-accurate sound logging format for [many machines](https://vgmrips.net/packs/systems) and many [sound chips](https://vgmrips.net/packs/chips)
* COMPUTE!'s [Sidplayer](https://archive.org/details/Computes_Music_System_for_the_Commodore_128_and_64/mode/2up) [format](https://ist.uwaterloo.ca/~schepers/formats/SIDPLAY.TXT)

### ChIRp processing / transformations

* Quantizing of note onset and duration
* Tick scaling, truncation, voice projection and reordering
* Arbitrary metric modulation with support for music with varying meters
* Transposition
* Separation of polyphony into separate voices ("explode") 
* Music compression for trackers: identification and exploitation of patterns, including reuse with transpositions and differing tempos

#### ChIRp processing: under development

* Additional tracker compression schemes

#### ChIRp processing: proposed

* TBD

### Music exporters

* MIDI (type 1 files)
* [LilyPond](http://lilypond.org/doc/v2.19/Documentation/notation.pdf): Sheet music markup language
* [Commodore 128 BASIC](https://www.c64-wiki.com/wiki/BASIC#Overview_of_BASIC_Version_7.0_Commands) music program
* GoatTracker 2 and GoatTracker 2 Stereo (2SID), both with optional pattern-based compression
* ML64: Human-readable music format for [Unknown Realm](https://www.kickstarter.com/projects/stirringdragongames/unknown-realm-an-8bit-rpg-for-pc-and-commodore-64) music contributions from those supporting at the "bard tier"

#### Exporters: Under development

* [SID-Wizard](https://sourceforge.net/p/sid-wizard/code/HEAD/tree/) 1.8 (targeting dual and triple SID, as SID-Wizard only supports midi->single SID)

#### Exporters: Proposed

* Minecraft [Note Blocks](https://minecraft.gamepedia.com/Note_Block)
* [Mario Paint Composer](https://mariopaintcomposer.proboards.com/)
* Markus's yet-unnamed Dr. Cat-derived 3-SID C64 player
* [ABC](http://abcnotation.com/wiki/abc:standard:v2.1) Notation: Human-readable music format.  Used to allow user-submitted music in online games including Starbound, Lord of the Rings Online, and Shroud of the Avatar
* jellybiscuits [Music Box Composer](http://www.jellybiscuits.com/?page_id=951) file format
* A [Rob Hubbard engine](https://www.1xn.org/text/C64/rob_hubbards_music.txt)
* Other tracker file formats, such as JCH's [SID Factory II](https://blog.chordian.net/category/sid-factory-ii/)

## Requirements/Building

ChiptuneSAK 0.7.0 requires [Python 3.12 or later](https://www.python.org/downloads/).  If your virtual environment uses an older interpreter, create a new one with Python 3.12 or later.  The library includes the GoatTracker instruments.  The examples, test data, and command-line tools are part of the checkout, not the installed package.

### Install the library

To install a [PyPI release](https://pypi.org/project/chiptunesak/) with the features described here, run:

```sh
python --version
python -m pip install "chiptunesak>=0.7.0"
python -c "from importlib.metadata import version; print(version('chiptunesak'))"
```

If PyPI does not yet list 0.7.0 or later, use a [checkout](https://github.com/c64cryptoboy/ChiptuneSAK) instead.  From the project root, run `python -m pip install .` for the library or follow the development instructions below for an editable installation.

[LilyPond](https://lilypond.org/download.html) is needed to render sheet music, not to import MIDI.  Put the `lilypond` executable on your path to use the rendering examples.  [MidiEditor](https://github.com/markusschwenk/midieditor) is optional for inspecting MIDI files.

### Development setup

Use Python 3.12 for development.  From the project root, choose the commands for your platform.  The development requirements install the library in editable mode, so source changes take effect without reinstalling.

**Linux or macOS**

```sh
python3.12 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -p "*Test.py" -v
```

On Ubuntu, install the matching `python3.12-venv` package if the interpreter cannot create the environment.  If `python3` is Python 3.12, `make venv` is a shortcut for creating the environment and installing the requirements.

**Windows PowerShell or Command Prompt**

With Python 3.12 and the Python launcher installed, run:

```powershell
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m unittest discover -p "*Test.py" -v
```

This uses the virtual environment directly.  No activation or change to PowerShell's execution policy is needed.  In the commands below, use `.\venv\Scripts\python.exe` in place of `python` if the environment is not active.

## Generating Documentation

From the project root, run `python -m sphinx -b html docs docs/_build/html`, then open `docs/_build/html/index.html`.  To build just the manual without the full development environment, install the documentation dependencies first with `python -m pip install ".[docs]"`.

## Running Tests

The standard tests use the bundled data.  The C64 boot test skips if its ROMs are unavailable.  To download optional resources from a development checkout, run `python res/downloadTestResources.py` from the project root.

To run one test module, use `python -m unittest tests.chirpTest -v`.

## Run a simple example

From the project root, run `python -m examples.lechuck` to convert the example MIDI file to a stereo GoatTracker song.  Look for `LeChuck.sng` in `examples/data/lechuck/`.
