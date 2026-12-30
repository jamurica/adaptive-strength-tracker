"""Which exercise, muscle, kind of cardio or measurement a question names.

An exercise is a set of ideas: the movement, the equipment and the variant. The ideas of the catalog
come from its own English and Polish names, and those of a question from the same list of words.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from ask_data.words import find, learn, tokens

# Each idea with the words for it. A star is any ending, and a stem of five letters forgives an error.
MOVES = {
    "bench": ("bench press", "lawk*", "lawc*", "lawecz*", "plask*", "flat", "bench", "benchpress", "bp", "wycisk* lez*", "chest press", "wycisk*|wycisn*|cisn*|biore|bralem na klat*|klaci*|klate", "rekord*|max*|maks*|wynik*|ciezar* na|w klat*|klaci*|klate"),
    "ohp": ("overhead press", "ohp", "shoulder press", "military", "nad glow*", "zolniersk*", "push press", "wycisk* stoj*"),
    "arnold": ("arnold*",),
    "squat": ("squat*", "przysiad*", "siad", "siady", "siadow", "siadach", "siadzie"),
    "deadlift": ("deadlift*", "martw*", "ciag klasycz*", "dl", "rdl", "mc", "rmc"),
    "hipthrust": ("hip thrust*", "thrust*", "wypych* bioder*", "hip thurst*"),
    "bridge": ("glute bridge", "unosz* bioder*"),
    "row": ("row", "rows", "rowing", "wioslow*", "wiosl*"),
    "uprightrow": ("upright row", "podciag* sztang*", "wzdluz tulow*"),
    "pullup": ("pull up|ups", "pullup*", "podciag*", "drazek", "drazku", "drazka"),
    "chinup": ("chin up|ups", "chinup*", "podchwyt*"),
    "pulldown": ("pulldown*", "pull down*", "sciag*"),
    "legpress": ("leg press*", "legpress*", "suwnic*", "wypych* nog*", "prasa", "prasie"),
    "legcurl": ("leg curl*", "hamstring curl*", "ham curl*", "ugin* nog*", "dwojk* siedz*"),
    "legext": ("leg extension*", "prost* nog*"),
    "calfraise": ("calf raise*", "calf press", "wspiec*", "lyd* stoj*|siedz*"),
    "lateral": ("lateral raise*", "laterals", "lat raise*", "side raise*", "wznos* bok*", "wznos* hantl* bok*", "bokiem"),
    "frontraise": ("front raise*", "wznos* przod", "hantl* przod"),
    "facepull": ("face pull*", "facepull*", "liny twarzy", "twarz*"),
    "pushdown": ("pushdown*", "push down*", "pressdown*", "prost* ramion* wyciag*", "prost* ramien* wyciag*"),
    "shrug": ("shrug*", "szrugs*", "szrug*", "kaptur* hantl*"),
    "kneeraise": ("knee raise*", "unosz* kolan*", "kolan* zwis*"),
    "legraise": ("leg raise*", "unosz* nog*", "unosz* prost* nog*"),
    "curl": ("curl", "curls", "ugin* ramion*", "ugin* ramien*", "uginan*"),
    "wristcurl": ("wrist curl*", "nadgarst*"),
    "dip": ("dip", "dips", "porecz*", "dipy", "dipow", "dipach"),
    "pushup": ("push up|ups", "pushup*", "press up|ups", "pompki", "pompek", "pompkach", "pompkami"),
    "fly": ("fly", "flys", "flyes", "flies", "rozpiet*", "pec deck", "crossover", "bram*"),
    "crunch": ("crunch*", "spiec* brzuch*", "allah*"),
    "situp": ("sit up|ups", "situp*", "brzuszk*"),
    "abwheel": ("ab wheel", "ab roller", "kolk*"),
    "lunge": ("lunge*", "wykrok*"),
    "frenchpress": ("french press", "francusk*"),
    "skull": ("skull crusher*", "skullcrusher*"),
    "swing": ("swing", "swings", "wymach*"),
    "backext": ("back extension*", "hyperextension*", "rzymsk*", "prost* tulow*"),
    "woodchop": ("woodchop*", "wood chop*", "drwal*"),
    "twist": ("russian twist*", "skret* tulow*"),
    "sidebend": ("side bend*", "sklon* boczn*"),
    "abduction": ("hip abduct*", "abductor*", "odwodz* nog*"),
    "adduction": ("hip adduct*", "adductor machine", "przywodz* nog*"),
    "kickback": ("kickback*",),
    "pullthrough": ("pull through*",),
    "hyper": ("good morning*",),
    "press": ("press", "pressing", "wycisk*", "wycisn*", "pressie"),
    "tricepsext": ("triceps extension*", "tricep extension*"),
}  # fmt: skip
VARIANTS = {
    "barbell": ("barbell", "bb", "sztang*", "sztandz*"),
    "dumbbell": ("dumbbell*", "db", "dbs", "hantl*", "hantel*"),
    "cable": ("cable*", "wyciag*", "linek", "linki", "liny"),
    "machine": ("machine*", "maszyn*"),
    "smith": ("smith*",),
    "kettlebell": ("kettlebell*", "kettl*", "kb"),
    "ezbar": ("ez", "laman*"),
    "trapbar": ("trap bar", "hex bar", "heksagon*"),
    "tbar": ("t bar", "landmine", "polsztang*"),
    "incline": ("incline*", "skos*", "skosn*"),
    "decline": ("decline*",),
    "romanian": ("romanian*", "rumunsk*", "rdl", "rumun*", "rmc"),
    "sumo": ("sumo",),
    "front": ("front", "przedni*"),
    "goblet": ("goblet*",),
    "bulgarian": ("bulgarian*", "bulgar*", "split squat*"),
    "hack": ("hack*", "hak"),
    "weighted": ("weighted", "obciazen*", "added", "dociaz*", "with weight", "z ciezar*"),
    "assisted": ("assisted", "wspomag*", "asyst*"),
    "closegrip": ("close grip", "narrow grip", "wask*"),
    "seated": ("seated", "siedz*"),
    "lying": ("lying", "lezac*"),
    "standing": ("standing", "stojac*"),
    "singlearm": ("single arm", "one arm", "jednorac*"),
    "singleleg": ("single leg", "one leg", "jednonoz*", "jednej nogi"),
    "hammer": ("hammer*", "mlotk*"),
    "preacher": ("preacher*", "modlitew*"),
    "reverse": ("reverse*", "odwrotn*", "rear delt*"),
    "overhand": ("nachwyt*", "pronated", "overhand"),
    "hanging": ("hanging", "zwis*"),
    "neck": ("behind the neck", "zza kark*"),
    "straightarm": ("straight arm", "prostymi rek*"),
    "overhead": ("overhead", "nad glow*"),
    "high": ("high row", "z gory"),
    "seal": ("seal row", "chest supported"),
    "inverted": ("inverted*", "australian*"),
}  # fmt: skip
# Ideas that stand for a movement by themselves, whatever "press" beside them means.
WEAK = {"press"}
# The everyday name of a basic lift means the barbell (protocol, "Which exercise is meant", rule 2).
BASIC = {
    frozenset({"bench"}): "Barbell Bench Press",
    frozenset({"bench", "press"}): "Barbell Bench Press",
    frozenset({"bench", "barbell"}): "Barbell Bench Press",
    frozenset({"bench", "press", "barbell"}): "Barbell Bench Press",
    frozenset({"squat"}): "Barbell Back Squat",
    frozenset({"squat", "barbell"}): "Barbell Back Squat",
    frozenset({"deadlift"}): "Barbell Deadlift",
    frozenset({"deadlift", "barbell"}): "Barbell Deadlift",
    frozenset({"ohp"}): "Barbell Overhead Press",
    frozenset({"ohp", "press"}): "Barbell Overhead Press",
}
MUSCLE_WORDS = {
    "upper_back": ("upper back", "gor* plec*", "gorn* plec*", "rhomboid*"),
    "lower_back": ("lower back", "dol* plec*", "doln* plec*", "prostownik*", "ledzwi*", "erector*"),
    "lats": ("lats", "najszersz*", "latissimus", "skrzydl*"),
    "back": ("back", "plec*"),
    "chest": ("chest", "klat*", "klaci*", "pecs", "pec", "piers*", "cyck*"),
    "shoulders": ("shoulder*", "bark*", "delts", "delt", "deltoid*", "naramien*"),
    "biceps": ("bicep*", "bic", "bica", "bicek", "bicka", "bice", "bicki", "dwuglow* ramien*"),
    "triceps": ("tricep*", "tric", "trica", "tricka", "tricek", "trojglow*"),
    "forearms": ("forearm*", "przedrami*"),
    "arms": ("arms", "rece", "rekach", "rak", "ramion*", "ramiona", "lapy", "lap", "rekami"),
    "obliques": ("oblique*", "skosne brzuch*", "skosn* brzuch*", "boczk*"),
    "abdominals": ("abs", "abdominal*", "brzuch*", "core", "szesciopak*"),
    "traps_neck": ("trap", "traps", "trapez*", "kaptur*", "czworoboczn*", "neck", "kark*", "szyj*"),
    "quadriceps": ("quad", "quads", "quadricep*", "czworoglow*", "czworki", "czworek", "czworke"),
    "hamstrings": ("hamstring*", "hammies", "hams", "dwojki", "dwojek", "dwuglow*", "dwojkami"),
    "glutes": ("glute*", "poslad*", "posladk*", "tylek", "tylka", "pupa", "pupy", "dupsk*", "dupa", "dupe", "butt", "booty"),
    "adductors": ("adductor*", "przywodzi*"),
    "calves": ("calves", "calf", "lydk*", "lydek", "lydc*", "lydy", "lyd"),
    "legs": ("leg", "legs", "nogi", "nog", "nodze", "noge", "noga", "nogami", "giry", "gir", "nogach", "nogom", "nozki", "nozek"),
}  # fmt: skip
CARDIO_WORDS = {
    "treadmill": ("treadmill*", "biezni*"),
    "elliptical": ("elliptical*", "orbitrek*", "cross trainer", "eliptycz*"),
    "pool": ("swim*", "swam", "pool", "basen*", "plywa*", "plyn*", "przeplyn*", "kraul*"),
    "bike": ("bike*", "biking", "cycl*", "rower*", "bicycle", "jezdzi*", "pedal*", "spinning"),
    "run": ("run", "runs", "running", "ran", "jog*", "bieg*", "biegow*", "przebieg*", "pobieg*", "wybieg*"),
}  # fmt: skip
MEASURE_WORDS = {
    "body_mass": ("bodyweight", "body weight", "body mass", "weigh", "weighing", "weighed", "waze", "wazy*", "wazyl*", "waga", "wagi", "wage", "wadze", "masa ciala", "mas* cial*", "scale", "przytyl*", "schudl*", "my weight", "gained weight", "lost weight", "lose weight", "schudn*"),
    "waist": ("waist*", "pas", "pasa", "pasie", "pasem", "talia", "talii", "brzuch* obwod*", "obwod* brzuch*"),
    "hips": ("hips", "hip circumference", "obwod* bioder*", "bioder*", "biodra"),
    "neck": ("neck", "szyj*", "kark*"),
    "chest": ("chest", "klat*", "klaci*"),
    "arm": ("arm", "arms", "ramien*", "ramion*", "bicep*", "lapa", "lapy", "reki"),
    "thigh": ("thigh*", "uda", "udo", "udzie", "ud"),
    "calf": ("calf", "calves", "lydk*", "lydek", "lydc*"),
}  # fmt: skip
# Words that turn a part of the body into a measurement.
MEASURING = (
    "obwod*",
    "circumference*",
    "measure*",
    "cm",
    "centymetr*",
    "pomiar*",
    "inches",
    "size",
    "mierz*",
    "wymiar*",
    "girth",
    "how big",
    "jak duz*",
)

for table in (MOVES, VARIANTS, MUSCLE_WORDS, CARDIO_WORDS, MEASURE_WORDS):
    learn(phrase for phrases in table.values() for phrase in phrases)
learn(MEASURING)


@dataclass(frozen=True)
class Named:
    """The ideas of a question, and the words that they stand on."""

    moves: frozenset[str]
    variants: frozenset[str]
    used: frozenset[int]

    @property
    def ideas(self) -> frozenset[str]:
        return self.moves | self.variants


def ideas_of(words: list[str], known: Mapping[str, Iterable[str]]) -> dict[str, set[int]]:
    found: dict[str, set[int]] = {}
    for idea, phrases in known.items():
        for phrase in phrases:
            at = 0
            while (place := find(words, phrase, start=at)) is not None:
                found.setdefault(idea, set()).update(range(place, place + len(phrase.split())))
                at = place + 1
    return found


def named(words: list[str]) -> Named:
    moves, variants = ideas_of(words, MOVES), ideas_of(words, VARIANTS)

    def drop(idea: str, *stronger: str) -> None:
        """An idea whose words belong to a longer name is not one of its own."""
        if idea in moves and any(
            moves[idea] <= moves[other] or (other in moves and idea in WEAK)
            for other in stronger
            if other in moves
        ):
            del moves[idea]

    if "pulldown" in moves:
        moves.pop("pullup", None)
    if "bench" in moves and not {"machine", "smith"} & variants.keys():
        variants.pop("lying", None)
    drop("curl", "legcurl", "wristcurl")
    drop("row", "uprightrow")
    drop("pullup", "uprightrow", "chinup")
    drop("press", "bench", "ohp", "legpress", "pushup", "frenchpress", "arnold")
    if "bench" in moves and (
        "ohp" in moves or "curl" in moves or "dip" in moves or "situp" in moves
    ):
        del moves["bench"]
    if "chinup" in moves:
        moves.pop("pullup", None)
    if "smith" in variants:
        moves.pop("legpress", None)
    if "facepull" in moves or "pushdown" in moves:
        variants.pop("cable", None)
    if "ohp" in moves:
        variants.pop("overhead", None)
    used = {at for places in (*moves.values(), *variants.values()) for at in places}
    return Named(frozenset(moves), frozenset(variants), frozenset(used))


def singular(word: str) -> str:
    """ "Pull ups" for the name "Pull-Up"."""
    return word[:-1] if len(word) > 2 and word.endswith("s") and not word.endswith("ss") else word


def with_press(ideas: frozenset[str]) -> frozenset[str]:
    """ "Wyciskanie" alone can be any of them."""
    return ideas | {"press"} if ideas & {"bench", "ohp", "arnold", "legpress"} else ideas


class Catalog:
    """The exercises with their ideas, and which of them are in the log."""

    def __init__(self, names: Mapping[str, Iterable[str]], logged: Iterable[str]):
        self.logged = frozenset(logged)
        self.names = {name: tuple(others) for name, others in names.items()}
        self.phrases = [
            (tuple(singular(word) for word in tokens(other)), name)
            for name, others in self.names.items()
            for other in (name, *others)
        ]
        learn(word for phrase, _name in self.phrases for word in phrase)
        self.ideas = {
            name: with_press(
                frozenset().union(*(named(tokens(other)).ideas for other in (name, *others)))
            )
            for name, others in self.names.items()
        }

    def exact(self, words: list[str]) -> tuple[str, int] | None:
        """The exercise whose whole name stands in the question, the longest name first."""
        best: tuple[int, str] | None = None
        words = [singular(word) for word in words]
        for phrase, name in self.phrases:
            if (best is None or len(phrase) > best[0]) and find(
                words, " ".join(phrase)
            ) is not None:
                best = len(phrase), name
        return (best[1], best[0]) if best else None

    def matching(self, asked: Named) -> list[str]:
        if not asked.moves:
            return []
        return [name for name, ideas in self.ideas.items() if asked.ideas <= ideas]

    def meant(self, words: list[str]) -> tuple[str | None, list[str]]:
        """The exercise that is meant, or None with all that it could be."""
        asked = named(words)
        if exact := self.exact(words):
            name, _length = exact
            if asked.ideas <= self.ideas[name]:
                return name, [name]
        if basic := BASIC.get(asked.ideas):
            return basic, [basic]
        found = self.matching(asked)
        if len(found) > 1 and len(logged := [name for name in found if name in self.logged]) == 1:
            return logged[0], logged
        return (found[0], found) if len(found) == 1 else (None, found)


def first_of(words: list[str], known: Mapping[str, Iterable[str]]) -> list[str]:
    """What the words name, each word counting for the first thing in the list."""
    taken: set[int] = set()
    found = []
    for name, places in ideas_of(words, known).items():
        if places - taken:
            found.append(name)
            taken |= places
    return found
