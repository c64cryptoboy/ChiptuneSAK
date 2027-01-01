import copy
from collections.abc import MutableSequence
from chiptunesak.base import *
from chiptunesak import chirp
import more_itertools as moreit

""" Definition and methods for mchirp.MChirpSong representation """


RelativeEvent = collections.namedtuple('RelativeEvent', ['offset', 'event'])


class _MeasurePosition:
    """Keep only the offset.  Existing Note and Triplet users read and write song ticks."""

    @property
    def start_time(self):
        return self._measure.start_time + self._offset

    @start_time.setter
    def start_time(self, tick):
        self._offset = tick - self._measure.start_time


class _MeasureNote(_MeasurePosition, chirp.Note):
    def __init__(self, measure, note):
        self._measure = measure
        super().__init__(note.start_time, note.note_num, note.duration, note.velocity,
                         note.tied_from, note.tied_to)


class _MeasureTriplet(_MeasurePosition, Triplet):
    def __init__(self, measure, group):
        self._measure = measure
        super().__init__(group.start_time, group.duration)
        # Children use the barline, not the start of the triplet.
        self.content = group.content

    @property
    def content(self):
        return self._content

    @content.setter
    def content(self, events):
        self._content = _MeasureEvents(self._measure, events)


class _MeasureEvents(MutableSequence):
    """An editable, song-time view of a measure's offset-based events."""

    def __init__(self, measure, events):
        self._measure = measure
        self._items = [self._store(e) for e in events]

    def _store(self, event):
        if isinstance(event, _MeasurePosition) and event._measure is self._measure:
            return event
        if isinstance(event, chirp.Note):
            return _MeasureNote(self._measure, event)
        if isinstance(event, Triplet):
            return _MeasureTriplet(self._measure, event)
        # Rests, markers, and MIDI events are immutable named tuples.
        return event._replace(start_time=event.start_time - self._measure.start_time)

    def _read(self, event):
        if isinstance(event, _MeasurePosition):
            return event
        return event._replace(start_time=self._measure.start_time + event.start_time)

    def __len__(self):
        return len(self._items)

    def __getitem__(self, index):
        if isinstance(index, slice):
            return [self._read(e) for e in self._items[index]]
        return self._read(self._items[index])

    def __setitem__(self, index, value):
        if isinstance(index, slice):
            self._items[index] = [self._store(e) for e in value]
        else:
            self._items[index] = self._store(value)

    def __delitem__(self, index):
        del self._items[index]

    def insert(self, index, event):
        self._items.insert(index, self._store(event))

    def sort(self, *, key=None, reverse=False):
        self[:] = sorted(self, key=key, reverse=reverse)

    def copy(self):
        return list(self)

    def __eq__(self, other):
        if isinstance(other, _MeasureEvents):
            other = list(other)
        return list(self) == other


class Measure:
    """A bar with a song-time start and events positioned relative to that start."""

    @staticmethod
    def _sort_order(c):
        """
        Sort function for measure contents.
        Items are sorted by time and then, for equal times, in this order:
            Time Signature
            Key Signature
            Tempo
            Other MIDI message(s)
            Notes and rests
        """
        if isinstance(c, chirp.Note):
            return (c.start_time, 10)
        elif isinstance(c, Triplet):
            return (c.start_time, 10)
        elif isinstance(c, Rest):
            return (c.start_time, 10)
        elif isinstance(c, MeasureMarker):
            return (c.start_time, 0)
        elif isinstance(c, TimeSignatureEvent):
            return (c.start_time, 1)
        elif isinstance(c, KeySignatureEvent):
            return (c.start_time, 2)
        elif isinstance(c, TempoEvent):
            return (c.start_time, 3)
        elif isinstance(c, ProgramEvent):
            return (c.start_time, 4)
        else:
            return (c.start_time, 5)

    def __init__(self, start_time, duration):
        """
        Creation for Measure object.  Populating the measure with events is a separate method populate()

        :param start_time:  Start time of the measure, in MIDI ticks
        :param duration:    Duration of the measure, in MIDI ticks
        """
        self.start_time = start_time
        self.duration = duration
        self.events = []

    @property
    def events(self):
        """Editable sequence of events.  As in Chirp, their start_time is in song ticks."""
        return self._events

    @events.setter
    def events(self, events):
        self._events = _MeasureEvents(self, events)

    def __copy__(self):
        result = Measure(self.start_time, self.duration)
        result.events = self.events
        return result

    def iter_relative_events(self, expand_triplets=False):
        """
        Yield (offset, event) pairs.  Offset zero means the start of this measure.
        Set expand_triplets=True to replace groups with their notes and rests,
        still measured from the barline.  The event's start_time stays absolute.
        """
        for tick, event in self.iter_absolute_events(expand_triplets):
            yield RelativeEvent(tick - self.start_time, event)

    def iter_absolute_events(self, expand_triplets=False):
        """
        Yield (song_tick, event) pairs.  Expanded triplet contents are interleaved
        with other events, including changes that occur during the triplet.
        """
        events = self.events
        if expand_triplets:
            expanded = []
            for event in events:
                if isinstance(event, Triplet):
                    expanded.extend(event.content)
                else:
                    expanded.append(event)
            events = sorted(expanded, key=self._sort_order)
        for event in events:
            yield event.start_time, event

    def process_triplets(self, measure_notes, ppq):
        """
        Processes and accounts for all triplets in the measure

        :param measure_notes: list of notes in the measure
        :type measure_notes: list of notes/triplets
        :param ppq: pulses per quarter from song
        :type ppq: int
        :return: new measure contents
        :rtype: list of notes/triplet
        """
        triplets = [n for n in measure_notes if is_triplet(n, ppq)]
        while len(triplets) > 0:
            shortest_triplet = sorted(triplets, key=lambda t: (t.duration, t.start_time))[0]
            t_start = shortest_triplet.start_time - self.start_time
            beat_type = start_beat_type(t_start, ppq)
            if beat_type % 3 == 0:  # This happens when the triplet does NOT start on a beat
                beat_division = beat_type // 3  # Get the beat size from the offset from the triplet start
                # The triplet start time is the previous beat of the required size
                triplet_start_time = self.start_time + (t_start * beat_division // ppq) * ppq // beat_division
                # Deduce the triplet length from the position of the note; it is on sub-beat 2 or 3
                min_duration = min(shortest_triplet.duration, shortest_triplet.start_time - triplet_start_time)
                triplet_duration = 3 * min_duration
                while triplet_start_time + triplet_duration <= shortest_triplet.start_time:
                    triplet_start_time += triplet_duration
            else:  # Note is on the beat so triplet starts on the beat
                triplet_start_time = shortest_triplet.start_time
                # Assume the note is a triplet (remember it is the shortest) unless proven otherwise
                triplet_duration = 3 * shortest_triplet.duration
                # Triplet cannot cross measure boundaries
                if triplet_start_time + triplet_duration > self.start_time + self.duration:
                    triplet_duration //= 2
                # All notes inside the triplet have to be triplets themselves
                if any(not is_triplet(n, ppq) for n in measure_notes if
                       triplet_start_time <= n.start_time < triplet_start_time + triplet_duration):
                    triplet_duration //= 2
            # Make a new triplet with the right start time and duration
            new_triplet = Triplet(triplet_start_time, triplet_duration)
            # Now take notes and fill in the triplet
            measure_notes = self.populate_triplet(new_triplet, measure_notes)
            # Check for any remaining triplets in the measure. Interstingly, the triplet object is not a triplet-note!
            triplets = [n for n in measure_notes if is_triplet(n, ppq)]
        # Sort the measure notes before returning
        return sorted(measure_notes, key=lambda n: n.start_time)

    def populate_triplet(self, triplet, measure_notes):
        """
        Given a triplet, populate it from the ntoes in the measure, splitting them if required

        :param triplet: triplet to be populated
        :type triplet: Triplet
        :param measure_notes: notes in the measure
        :type measure_notes: list of notes
        :return: measure notes now including triplet
        :rtype: list of notes/triplets
        """
        triplet_end = triplet.start_time + triplet.duration
        # We will make a new list of notes to return
        new_measure_notes = []
        for n in measure_notes:
            note_end = n.start_time + n.duration
            # Notes that start before the triplet and end after the triplet has started
            if n.start_time < triplet.start_time and note_end > triplet.start_time:
                assert note_end <= triplet_end, "Error in triplet processing!"
                new_notes = n.split(triplet.start_time)
                new_measure_notes.append(new_notes[0])
                triplet.content.append(new_notes[-1])
            # Notes that start inside the triplet
            elif triplet.start_time <= n.start_time < triplet_end:
                if note_end > triplet_end:
                    new_notes = n.split(triplet_end)
                    triplet.content.append(new_notes[0])
                    new_measure_notes.append(new_notes[-1])
                else:
                    triplet.content.append(n)
            # Notes not involved in the triplet
            else:
                new_measure_notes.append(n)

        # Add rests inside the triplet
        triplet.content.sort(key=lambda n: n.start_time)
        triplet_rests = []
        current_position = triplet.start_time
        for n in triplet.content:
            if n.start_time > current_position:
                triplet_rests.append(Rest(current_position, n.start_time - current_position))
            current_position = n.start_time + n.duration
        if current_position < triplet_end:
            triplet_rests.append(Rest(current_position, triplet_end - current_position))
        triplet.content.extend(triplet_rests)
        triplet.content.sort(key=lambda n: n.start_time)
        assert sum(c.duration for c in triplet.content) == triplet.duration, "Triplet content does not sum to length!"
        # Add the triplet to the measure events
        new_measure_notes.append(triplet)
        return sorted(new_measure_notes, key=lambda n: n.start_time)

    def add_rests(self, measure_notes):
        """
        Add rests to a measure content

        :param measure_notes: notes in the measure
        :type measure_notes: list of notes
        :return: new list of events including rests
        :rtype: list of events in measure
        """
        rests = []
        measure_notes.sort(key=lambda n: n.start_time)
        current_time = self.start_time
        for n in measure_notes:
            if n.start_time > current_time:
                rests.append(Rest(current_time, n.start_time - current_time))
            current_time = n.start_time + n.duration
        if current_time < self.start_time + self.duration:
            rests.append(Rest(current_time, self.start_time + self.duration - current_time))
        measure_notes.extend(rests)
        return sorted(measure_notes, key=lambda n: n.start_time)

    def populate(self, track, carry=None):
        """
        Populates a single measure with notes, rests, and other events.

        :param track: Track from which events are to be imported
        :param carry: If last note in previous measure is continued in this measure, the note with
            remaining time
        :return: Carry note, if last note is to be carried into the next measure.
        """
        ppq = track.chirp_song.metadata.ppq
        end = self.start_time + self.duration

        # Measure number is obtained from the song.
        measure_number = track.chirp_song.get_measure_beat(self.start_time).measure
        events = [MeasureMarker(self.start_time, measure_number)]

        # Find all the notes that start in this measure; not the fastest but it works
        measure_notes = [copy.copy(n) for n in track.notes if self.start_time <= n.start_time < end]

        # Add in carry from previous measure
        if carry is not None:
            measure_notes.insert(0, copy.copy(carry))
            carry = None

        # Process any notes carried out of the measure
        for n in measure_notes[::-1][:1]:
            note_end = n.start_time + n.duration
            if note_end > end:
                n, carry = tuple(n.split(end))
                break  # only one note can possible go past the end

        measure_notes = self.process_triplets(measure_notes, ppq)
        measure_notes = self.add_rests(measure_notes)
        events.extend(measure_notes)

        # Add program changes to measure:
        for pc in track.program_changes:
            if self.start_time <= pc.start_time < end:
                events.append(pc)

        # Add any additional track-specific messages to the measure:
        for m in track.other:
            if self.start_time <= m.start_time < end:
                events.append(copy.deepcopy(m))

        #  Now add all the song-specific events to the measure.
        for ks in track.chirp_song.key_signature_changes:
            if self.start_time <= ks.start_time < end:
                # Key signature changes must occur at the start of the measure
                events.append(KeySignatureEvent(self.start_time, copy.deepcopy(ks.key)))

        for ts in track.chirp_song.time_signature_changes:
            if self.start_time <= ts.start_time < end:
                # Time signature changes must occur at the start of the measure
                events.append(TimeSignatureEvent(self.start_time, ts.num, ts.denom))

        for tm in track.chirp_song.tempo_changes:
            if self.start_time <= tm.start_time < end:
                # Tempo changes can happen anywhere in the measure
                events.append(TempoEvent(tm.start_time, tm.qpm))

        # Bind all events to the barline together, after splitting carries in song time.
        self.events = sorted(events, key=self._sort_order)

        return carry

    def count_notes(self, expand_triplets=False):
        return len(self.get_notes(expand_triplets))

    def get_notes(self, expand_triplets=False):
        return [e for _, e in self.iter_absolute_events(expand_triplets) if isinstance(e, chirp.Note)]

    def get_rests(self, expand_triplets=False):
        return [e for _, e in self.iter_absolute_events(expand_triplets) if isinstance(e, Rest)]


class MChirpTrack:
    def __init__(self, mchirp_song, chirp_track=None):
        self.measures = []  #: List of measures in the track
        self.name = ''      #: Track name
        self.channel = 0    #: Midi channel number
        self.mchirp_song = mchirp_song  #: parent MChirpSong
        self.qticks_notes = mchirp_song.qticks_notes  #: Inherit quantization from song
        self.qticks_durations = mchirp_song.qticks_durations  #: Inherit quantization from song
        if chirp_track is not None:
            if not isinstance(chirp_track, chirp.ChirpTrack):
                raise ChiptuneSAKTypeError("MChirpTrack init can only import ChirpTrack objects.")
            else:
                self.import_chirp_track(chirp_track)

    def import_chirp_track(self, chirp_track):
        """
        Converts a track into measures, each of which is a sorted list of notes and other events

        :param chirp_track: A ctsSongTrack that has been quantized and had polyphony removed
        :type chirp_track: ChirpTrack
        :return: List of Measure objects corresponding to the measures
        """
        if not chirp_track.is_quantized():
            raise ChiptuneSAKQuantizationError("Track must be quantized to populate measures.")
        if chirp_track.is_polyphonic():
            raise ChiptuneSAKPolyphonyError("Track must be non-polyphonic to populate measures.")
        self.qticks_notes = chirp_track.qticks_notes
        self.qticks_durations = chirp_track.qticks_durations
        measures_list = []
        measure_starts = chirp_track.chirp_song.measure_starts()
        # A short song may have just one bar, and the final bar may change meter.
        song = chirp_track.chirp_song
        meter = song.get_active_time_signature(measure_starts[-1])
        measure_starts.append(measure_starts[-1] + meter.num * (song.metadata.ppq * 4 // meter.denom))
        # First add in the notes to the measure
        carry = None
        for start, end in moreit.pairwise(measure_starts):
            current_measure = Measure(start, end - start)
            carry = current_measure.populate(chirp_track, carry)
            measures_list.append(current_measure)
        self.measures = measures_list
        self.name = chirp_track.name
        self.channel = chirp_track.channel


class MChirpSong(ChiptuneSAKBase):
    _option_names = ()

    @classmethod
    def cts_type(cls):
        return 'MChirp'

    def __init__(self, chirp_song=None):
        ChiptuneSAKBase.__init__(self)
        self.tracks = []
        self.metadata = SongMetadata()  #: Metadata
        self.qticks_notes = self.metadata.ppq  #: Quantization for note starts, in ticks
        self.qticks_durations = self.metadata.ppq  #: Quantization for note durations, in ticks
        self.other = []  #: Other MIDI events not used in measures
        if chirp_song is not None:
            if chirp_song.cts_type() != 'Chirp':
                raise ChiptuneSAKTypeError("MChirpSong init can only import ChirpSong objects")
            else:
                self.import_chirp_song(chirp_song)

    def to_chirp(self, **kwargs):
        self.set_options(**kwargs)
        return chirp.ChirpSong(self)

    def import_chirp_song(self, chirp_song):
        """
        Gets all the measures from all the tracks in a song, and removes any empty (note-free) measures from the end.

        :param chirp_song: A chirp.ChirpSong song
        :type chirp_song: ChirpSong
        """
        if not chirp_song.is_quantized():
            raise ChiptuneSAKQuantizationError("ChirpSong must be quantized before populating measures.")
        if chirp_song.is_polyphonic():
            raise ChiptuneSAKPolyphonyError("ChirpSong must not be polyphonic to populate measures.")
        for t in chirp_song.tracks:
            self.tracks.append(MChirpTrack(self, t))
        self.metadata = copy.deepcopy(chirp_song.metadata)
        self.qticks_notes, self.qticks_durations = chirp_song.qticks_notes, chirp_song.qticks_durations
        self.other = copy.deepcopy(chirp_song.other)
        self.trim()
        if chirp_song.get_option('trim_partial', False):
            self.trim_partial_measures()

    def trim(self):
        """
        Trims all note-free measures from the end of the song.
        """
        if len(self.tracks) == 0:
            raise ChiptuneSAKContentError("No tracks in song")
        while all(t.measures[-1].count_notes(expand_triplets=True) == 0 for t in self.tracks):
            for t in self.tracks:
                t.measures.pop()
                if len(t.measures) == 0:
                    raise ChiptuneSAKContentError("No measures left in track %s" % t.name)

    def trim_partial_measures(self):
        """
        Trims any partial measures from the end of the file
        """
        if all(isinstance(t.measures[-1].events[-1], Rest) for t in self.tracks):
            for t in self.tracks:
                t.measures.pop()
                if len(t.measures) == 0:
                    raise ChiptuneSAKContentError("No measures left in track %s" % t.name)
                # A note that crossed the cut now ends at the retained barline.
                notes = t.measures[-1].get_notes(expand_triplets=True)
                if notes:
                    notes[-1].tied_from = False

    def get_time_signature(self, time_in_ticks):
        """
        Finds the active time signature at a given time in the song

        :param time_in_ticks:
        :return: The last time signature change event before the given time.
        """
        current_time_signature = TimeSignatureEvent(0, 4, 4)
        for m in self.tracks[0].measures:
            if m.start_time > time_in_ticks:
                break
            else:
                ts = [e for e in m.events if isinstance(e, TimeSignatureEvent)]
                current_time_signature = ts[-1] if len(ts) > 0 else current_time_signature
        return current_time_signature

    def get_key_signature(self, time_in_ticks):
        """
        Finds the active key signature at a given time in the song

        :param time_in_ticks:
        :return: The last key signature change event before the given time.
        """
        current_key_signature = KeySignatureEvent(0, 'C')
        for m in self.tracks[0].measures:
            if m.start_time > time_in_ticks:
                break
            else:
                ks = [e for e in m.events if isinstance(e, KeySignatureEvent)]
                current_key_signature = ks[-1] if len(ks) > 0 else current_key_signature
        return current_key_signature
