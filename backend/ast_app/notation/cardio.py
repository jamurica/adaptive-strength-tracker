"""A cardio line of the notebook: ``Basen 600m x25 min``, ``Treadmill 1.2 km 5:20 min``.

The kind comes from a word, in Polish or English, and the values from numbers with a unit: a
distance (``m``, ``km``), a time (``h``, ``min``, ``s``) or a pace (``/km``, ``/100m``, ``km/h``).
``5:20 min`` is the whole time. The other words become the note. Nothing ambiguous is guessed: such
a line has a question, with its possible readings where there are two.
"""

import re
from dataclasses import dataclass, field
from enum import StrEnum

from ast_app.domain import (
    MAX_CARDIO_METRES,
    MAX_CARDIO_SECONDS,
    CardioKind,
    personal_name_key,
)


class CardioQuestion(StrEnum):
    # Two kinds in one line, or none that is clear.
    KIND_UNCLEAR = "kind_unclear"
    NO_VALUES = "no_values"
    UNREAD_NUMBER = "unread_number"
    SEVERAL_VALUES = "several_values"
    TIME_WITHOUT_UNIT = "time_without_unit"
    METRES_OR_MINUTES = "metres_or_minutes"
    PACE_DIFFERS = "pace_differs"
    UNLIKELY_SPEED = "unlikely_speed"


@dataclass(frozen=True)
class Reading:
    duration_s: int | None = None
    distance_m: int | None = None


@dataclass(frozen=True)
class CardioLine:
    kind: CardioKind | None
    duration_s: int | None
    distance_m: int | None
    note: str | None
    question: CardioQuestion | None = None
    readings: tuple[Reading, ...] = ()
    # Whether a number with a unit was read, and a time such as "25:30". A line of sets has neither.
    has_units: bool = field(default=True, compare=False)
    has_clock: bool = field(default=False, compare=False)


# Words without their Polish letters, as ``personal_name_key`` folds them.
KINDS = {
    CardioKind.POOL: "basen basenie plywanie plywalnia pool swim swimming",
    CardioKind.RUN: "bieg biegi bieganie trucht run running jog jogging",
    CardioKind.TREADMILL: "bieznia biezni bieznie treadmill",
    # In Polish "rower" is a bike. The English machine is a "rowing machine", which is another kind.
    CardioKind.BIKE: "rower rowerek rowerze rowerku bike cycling spinning",
    CardioKind.ELLIPTICAL: "orbitrek orbitreku eliptyk elliptical",
}
WORDS = {word: kind for kind, words in KINDS.items() for word in words.split()}
# Another kind of cardio only when nothing else is named: "Walking lunges 20 m" is no walk.
OTHERS = frozenset(
    "cardio spacer marsz walk walking hike hiking wioslarz ergometr wioslarski rowing machine "
    "stepper schody stairs skakanka nordic".split()
)
JOINING = frozenset("na w we i z po przez x tempo pace in on at for the and with a".split())

NUMBER = r"(?<![\d.,:])(\d{1,7}(?:[.,]\d{1,3})?)"
WHOLE = r"(?<![\d.,:])(\d{1,7})"
CLOCK = r"(?<![\d.,:])(\d{1,3}):([0-5]\d)"
# A unit ends where its word does. An x before the next number is a separator: "600mx25min".
END = r"(?=[x×]\s*[\d|]|[\W\d_]|$)"
KM = rf"(?:km|k|kilometr\w*|kilomet(?:er|re)s?){END}"
M = rf"(?:metr\w*|met(?:er|re)s?|m){END}"
H = rf"(?:godzin\w*|godz\.?|hours?|hrs?|h){END}"
MIN = rf"(?:(?:minut\w*|mins?\.?){END}|['’′](?!['\d]))"
S = rf"(?:sekund\w*|sek\.?|sec(?:onds?)?\.?|s){END}"


def pattern(text: str) -> re.Pattern[str]:
    return re.compile(text, re.IGNORECASE)


PER = r"\s*/\s*(?:(?P<km>km)|100\s*m)" + END
CLOCK_PACE = pattern(rf"{CLOCK}\s*(?:min\.?)?{PER}")
MINUTE_PACE = pattern(rf"{WHOLE}\s*min\.?{PER}")
SPEED = pattern(rf"{NUMBER}\s*(?:km\s*/\s*(?:h|godz\.?)|kmh|kph){END}")
LONG_CLOCK = pattern(rf"(?<![\d.,:])(\d{{1,2}}):([0-5]\d):([0-5]\d)(?![\d:])(?:\s*{H})?")
HOUR_CLOCK = pattern(rf"{CLOCK}\s*{H}")
MINUTE_CLOCK = pattern(rf"{CLOCK}\s*{MIN}")
HOURS_MINUTES_SECONDS = pattern(
    rf"{WHOLE}\s*{H}\s*([0-5]?\d)\s*(?:{MIN}|m{END})\s*([0-5]?\d)\s*{S}"
)
HOURS_MINUTES = pattern(
    rf"{WHOLE}\s*{H}\s*([0-5]?\d)(?:\s*(?:{MIN}|m{END})|(?![\w.,:]|\s*[^\W\d_x×]))"
)
MINUTES_SECONDS = pattern(rf"{WHOLE}\s*{MIN}\s*([0-5]?\d)\s*{S}")
# 25'30" and 25'30'', as on a watch.
MARKED_SECONDS = pattern(rf"{WHOLE}\s*['’′]\s*([0-5]?\d)\s*(?:[\"”″]|['’′]{{2}})")
HOURS = pattern(rf"{NUMBER}\s*{H}")
MINUTES = pattern(rf"{NUMBER}\s*{MIN}")
SECONDS = pattern(rf"{WHOLE}\s*{S}")
BARE_CLOCK = pattern(rf"{CLOCK}(?![\d:])")
KILOMETRES = pattern(rf"{NUMBER}\s*{KM}")
METRES = pattern(rf"{WHOLE}\s*{M}")

# "24x25m" and "5 x 400m": the value of one repeat, which says nothing sure about the whole entry.
REPEATED = pattern(r"\d\s*[x×]\s*$")
TIMES_NUMBER = pattern(r"[x×]\s*\d+(?:[.,]\d+)?")
UNIT = pattern(rf"\s*(?:{KM}|{M}|{H}|{MIN}|{S})|:\d")

PARENTHESES = re.compile(r"\(([^()]*)\)")
WORD = re.compile(r"[^\W\d_]+")
# Fewer metres than this can be minutes as well, when no time stands beside them.
CLEAR_METRES = 100
# More hours than a day has: "25:30" can only be minutes and seconds.
CLEAR_MINUTES = 24
# How far a written pace may be from the time and distance beside it. Both are often rounded.
PACE_TOLERANCE = 0.05
# Kilometres per hour that somebody can have, from a very slow one to a world record.
SPEEDS = {
    CardioKind.POOL: (0.3, 9),
    CardioKind.RUN: (2, 45),
    CardioKind.TREADMILL: (1, 45),
    CardioKind.BIKE: (3, 90),
    CardioKind.ELLIPTICAL: (1, 60),
    CardioKind.OTHER: (0.2, 100),
}


def decimal(text: str) -> float:
    return float(text.replace(",", "."))


class Values:
    """The numbers of a line. Each one that is read is taken out of ``rest``."""

    def __init__(self, text: str) -> None:
        self.rest = text
        self.times: list[int] = []
        self.distances: list[int] = []
        self.speeds: list[float] = []
        self.clock: tuple[int, int] | None = None
        self.short_metres = False
        self.unclear = False
        for number, take in (
            (CLOCK_PACE, self.clock_pace),
            (MINUTE_PACE, self.minute_pace),
            (SPEED, lambda m: self.speeds.append(decimal(m[1]) / 3.6)),
            (LONG_CLOCK, lambda m: self.time(int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]))),
            (HOUR_CLOCK, lambda m: self.time(int(m[1]) * 3600 + int(m[2]) * 60)),
            (MINUTE_CLOCK, lambda m: self.time(int(m[1]) * 60 + int(m[2]))),
            (
                HOURS_MINUTES_SECONDS,
                lambda m: self.time(int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])),
            ),
            (HOURS_MINUTES, lambda m: self.time(int(m[1]) * 3600 + int(m[2]) * 60)),
            (MINUTES_SECONDS, lambda m: self.time(int(m[1]) * 60 + int(m[2]))),
            (MARKED_SECONDS, lambda m: self.time(int(m[1]) * 60 + int(m[2]))),
            (HOURS, lambda m: self.part_time(m[1], 3600, (".5", ".25", ".75"))),
            (MINUTES, lambda m: self.part_time(m[1], 60, (".5",))),
            (SECONDS, lambda m: self.time(int(m[1]))),
            (BARE_CLOCK, self.bare_clock),
            (KILOMETRES, lambda m: self.distance(round(decimal(m[1]) * 1000))),
            (METRES, self.metres),
        ):
            self.rest = number.sub(lambda match, take=take: self.taken(match, take), self.rest)

    def taken(self, match: re.Match[str], take) -> str:
        if REPEATED.search(match.string[: match.start()]):
            self.unclear = True
        else:
            take(match)
        # A mark that is no letter, so that the words around it stay apart.
        return " | "

    @property
    def units(self) -> bool:
        return bool(self.times or self.distances or self.speeds or self.unclear)

    def pace(self, seconds: int, per_km: bool) -> None:
        if seconds:
            self.speeds.append((1000 if per_km else 100) / seconds)
        else:
            self.unclear = True

    def clock_pace(self, match: re.Match[str]) -> None:
        self.pace(int(match[1]) * 60 + int(match[2]), match["km"] is not None)

    def minute_pace(self, match: re.Match[str]) -> None:
        self.pace(int(match[1]) * 60, match["km"] is not None)

    def time(self, seconds: int) -> None:
        self.keep(self.times, seconds, MAX_CARDIO_SECONDS)

    def distance(self, metres: int) -> None:
        self.keep(self.distances, metres, MAX_CARDIO_METRES)

    def keep(self, values: list[int], value: int, most: int) -> None:
        if 1 <= value <= most:
            values.append(value)
        else:
            self.unclear = True

    def part_time(self, text: str, seconds: int, clear: tuple[str, ...]) -> None:
        """``1.5 h`` is clear. ``5.20 min`` can be 5 min 20 s or 5.2 minutes."""
        text = text.replace(",", ".")
        if "." in text and text[text.index(".") :] not in clear:
            self.unclear = True
        else:
            self.time(round(float(text) * seconds))

    def bare_clock(self, match: re.Match[str]) -> None:
        first, second = int(match[1]), int(match[2])
        if first >= CLEAR_MINUTES:
            self.time(first * 60 + second)
        elif self.clock is None:
            self.clock = first, second
        else:
            self.unclear = True

    def metres(self, match: re.Match[str]) -> None:
        self.distance(int(match[1]))
        self.short_metres = int(match[1]) < CLEAR_METRES


def has_sets(text: str) -> bool:
    """Whether a number after an x has no unit, as in "80x8". "24x25m" is no set."""
    return any(not UNIT.match(text, found.end()) for found in TIMES_NUMBER.finditer(text))


def words_of(text: str) -> list[str]:
    return [personal_name_key(word) for word in WORD.findall(text)]


def kind_of(words: list[str]) -> tuple[CardioKind | None, bool]:
    """The kind that the words name, and whether they name any."""
    kinds = {WORDS[word] for word in words if word in WORDS}
    if CardioKind.TREADMILL in kinds:
        # "Bieg na bieżni" is one thing.
        kinds.discard(CardioKind.RUN)
    if kinds:
        return (kinds.pop() if len(kinds) == 1 else None), True
    others = [word for word in words if word not in JOINING]
    return CardioKind.OTHER, bool(others) and all(word in OTHERS for word in others)


def note_of(rest: str, inside: list[str], kind: CardioKind | None) -> str | None:
    """The words that are left, without those of the kind and without what only joined numbers."""
    parts = []
    for part in re.split(r"[|,;:/@()\n]+", rest):
        words = part.split()
        keys = [" ".join(words_of(word)) for word in words]
        kept = [
            (word, key)
            for word, key in zip(words, keys, strict=True)
            if key and not (key in WORDS and kind not in (None, CardioKind.OTHER))
        ]
        while kept and kept[0][1] in JOINING:
            kept.pop(0)
        while kept and kept[-1][1] in JOINING:
            kept.pop()
        if kept:
            parts.append(" ".join(word.strip("-–—.") for word, _key in kept))
    return "; ".join([*parts, *inside]) or None


def names_kind(text: str) -> bool:
    return kind_of(words_of(text))[1]


def read_cardio(text: str) -> CardioLine | None:
    """The cardio of a line, or None when no word of it names a kind."""
    inside = [item.strip() for item in PARENTHESES.findall(text) if item.strip()]
    outside = PARENTHESES.sub(" ", text)
    values = Values(outside)
    kind, named = kind_of(words_of(values.rest))
    if not named:
        return None
    note = note_of(values.rest, inside, kind)
    unread = values.unclear or any(character.isdigit() for character in values.rest)
    question, readings = None, ()
    duration = values.times[0] if len(values.times) == 1 else None
    distance = values.distances[0] if len(values.distances) == 1 else None
    if len(values.times) + bool(values.clock) > 1 or len(values.distances) > 1:
        question = CardioQuestion.SEVERAL_VALUES
    elif unread or len(values.speeds) > 1:
        question = CardioQuestion.UNREAD_NUMBER
    elif values.clock is not None:
        question = CardioQuestion.TIME_WITHOUT_UNIT
        first, second = values.clock
        readings = tuple(
            Reading(seconds, distance)
            for seconds in (first * 60 + second, first * 3600 + second * 60)
            if seconds
        )
    elif values.short_metres and duration is None and not values.speeds:
        question = CardioQuestion.METRES_OR_MINUTES
        assert distance is not None
        readings, distance = (Reading(None, distance), Reading(distance * 60, None)), None
    elif values.speeds:
        speed = values.speeds[0]
        if duration is not None and distance is not None:
            real = distance / duration
            if speed <= 0 or abs(real - speed) > PACE_TOLERANCE * speed:
                question = CardioQuestion.PACE_DIFFERS
        elif speed > 0 and distance is not None:
            duration = round(distance / speed)
        elif speed > 0 and duration is not None:
            distance = round(duration * speed)
        if not (1 <= (duration or 1) <= MAX_CARDIO_SECONDS):
            duration, question = None, CardioQuestion.UNREAD_NUMBER
        if not (1 <= (distance or 1) <= MAX_CARDIO_METRES):
            distance, question = None, CardioQuestion.UNREAD_NUMBER
    if question is None and duration is None and distance is None:
        question = CardioQuestion.NO_VALUES
    if question is None and kind is not None and not likely(kind, duration, distance):
        question = CardioQuestion.UNLIKELY_SPEED
    if kind is None:
        question = CardioQuestion.KIND_UNCLEAR if question is None else question
    return CardioLine(
        kind,
        duration,
        distance,
        note,
        question,
        readings,
        has_units=values.units,
        has_clock=values.clock is not None,
    )


def likely(kind: CardioKind, duration_s: int | None, distance_m: int | None) -> bool:
    """Whether somebody can have this speed. True when it is not known."""
    if not duration_s or not distance_m:
        return True
    slowest, fastest = SPEEDS[kind]
    return slowest <= distance_m / duration_s * 3.6 <= fastest
