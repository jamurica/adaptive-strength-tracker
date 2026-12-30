"""Words of a question: small letters, no Polish signs, and a comparison that forgives typing errors."""

import re
import unicodedata
from collections.abc import Iterable
from functools import lru_cache

TOKEN = re.compile(r"\d+(?:[.\-/]\d+)*|[a-z]+(?:'[a-z]+)?|[?&]")


def plain(text: str) -> str:
    """ "Wyciskałem na Ławce" becomes "wyciskalem na lawce"."""
    text = text.casefold().replace("ł", "l").replace("’", "'")
    text = unicodedata.normalize("NFKD", text)
    return "".join(letter for letter in text if not unicodedata.combining(letter))


def tokens(text: str) -> list[str]:
    return TOKEN.findall(plain(text).replace("pull-", "pull ").replace("-up", " up"))


# Every word of the lists, so that one of them is never read as a typing error of another.
KNOWN: set[str] = set()


def learn(phrases: Iterable[str]) -> None:
    KNOWN.update(
        option for phrase in phrases for part in phrase.split() for option in part.split("|")
    )
    known.cache_clear()


@lru_cache(maxsize=20_000)
def known(token: str) -> bool:
    return token in KNOWN or any(f"{token[:end]}*" in KNOWN for end in range(4, len(token) + 1))


@lru_cache(maxsize=100_000)
def distance(a: str, b: str, limit: int) -> int:
    """Edits between two words, a swap of two neighbours being one. Above the limit: limit + 1."""
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    before, row = [], list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        older, before, row = before, row, [i]
        for j, y in enumerate(b, 1):
            cost = min(before[j] + 1, row[j - 1] + 1, before[j - 1] + (x != y))
            if i > 1 and j > 1 and x == b[j - 2] and a[i - 2] == y:
                cost = min(cost, older[j - 2] + 1)
            row.append(cost)
        if min(row) > limit:
            return limit + 1
    return row[-1]


def allowed(word: str) -> int:
    return 0 if len(word) < 5 else 1 if len(word) < 9 else 2


def alike(token: str, word: str) -> bool:
    """The same word, or a typing error of it. The first letter of a short word has to agree."""
    if token == word:
        return True
    limit = allowed(word)
    if not limit or known(token) or (token[:1] != word[:1] and len(word) < 7):
        return False
    return distance(token, word, limit) <= limit


def starts(token: str, stem: str) -> bool:
    """Whether a token begins with a stem, given as ``stem*``, or is the whole word without a star."""
    if not stem.endswith("*"):
        return alike(token, stem)
    stem = stem[:-1]
    if token.startswith(stem):
        return True
    if len(stem) < 5 or known(token) or len(token) < len(stem) - 1 or token[:1] != stem[:1]:
        return False
    limit = 1 if len(stem) < 9 else 2
    return any(distance(token[: len(stem) + more], stem, limit) <= limit for more in (-1, 0, 1))


def find(words: list[str], phrase: str, *, start: int = 0) -> int | None:
    """Where a phrase of stems stands in the words, or None. ``a|b`` allows one of several."""
    parts = [part.split("|") for part in phrase.split()]
    for at in range(start, len(words) - len(parts) + 1):
        if all(
            any(starts(words[at + index], option) for option in options)
            for index, options in enumerate(parts)
        ):
            return at
    return None


def has(words: list[str], *phrases: str) -> bool:
    return any(find(words, phrase) is not None for phrase in phrases)
