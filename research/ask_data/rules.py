"""The candidate without a model: lists of words, in a fixed order."""

import re
from collections.abc import Callable
from datetime import date

from ask_data.names import (
    CARDIO_WORDS,
    MEASURE_WORDS,
    MEASURING,
    MUSCLE_WORDS,
    Catalog,
    first_of,
    named,
)
from ask_data.outcome import Asked, Query, Refusal, finished, refused
from ask_data.periods import Found, read_periods
from ask_data.words import has, known, learn, tokens

# Asking for a change: a verb in the imperative or the infinitive. The past tense only tells.
CHANGE = (
    "usun|usunac|usuniesz|skasuj|skasowac|skasujesz|wykasuj|wykasowac|wyrzuc|wyrzucic|wywal|wywalic",
    "zmien|zmienic|zmienisz|popraw|poprawisz|edytuj|edytowac|zaktualizuj|zaktualizowac",
    "dodaj|dodasz|dodac|dopisz|dopisac|dopiszesz|zapisz|zapisac|zapiszesz|wpisz|wpisac|wpiszesz",
    "zanotuj|zanotowac|przenies|przeniesc|podmien|podmienic|nadpisz|cofnij|cofnac|wyzeruj|wyzerowac",
    "wyczysc|wyczyscic|resetuj|zresetuj|zresetowac|eksportuj|wyeksportuj|wyeksportowac",
    "wyslij|wyslac|wyslesz|zaimportuj|importuj|zaimportowac|udostepnij|udostepnic|pobierz",
    "przestaw|przestawic|ustaw|ustawic|ustawisz|oznacz|oznaczyc|zalicz|polacz|zmniejsz|zwieksz",
    "delete|remove|erase|wipe|rename|update|edit|export|import|send|email|reset|undo|overwrite",
)
# These verbs are also other words in English, so they need to stand as an order.
ORDERS = ("add", "change", "set", "log", "record", "save", "put", "move", "correct", "make", "clear", "fix", "enter", "share", "mark", "create", "switch", "note")  # fmt: skip
ASKING = ("please", "you", "can", "could", "just", "and", "then", "to", "hey", "now", "me", "ast")
ADVICE = (
    "powinien*", "powinn*", "warto", "polec|polecasz|polecisz|polecic", "porad*", "doradz*",
    "zaplanuj*", "rozpisz*", "uloz|ulozysz|ulozyc", "zaproponuj*", "proponujesz", "podpowiedz*",
    "co robic", "co zrobic", "co dalej", "co dorzuc*", "co poprawi*", "co zmieni*",
    "jak zrobic", "jak poprawic", "jak zwiekszyc", "jak przelam*", "jak zbudow*", "jak ruszyc",
    "jak przebic", "jak szybciej", "jak lepiej", "wolno mi",
    "lepiej robic|zrobic|cwiczyc", "wystarcz*", "starczy", "za malo|duzo|rzadko|czesto|slabo|wolno",
    "czy to dobr*|duzo|malo|slab*|norma*|ok", "czy malo|dobrze|zle|slabo", "malo robie", "dam rade", "bede", "bedzie*",
    "osiagne|osiagniesz", "uda mi sie", "prognoz*", "przewid*", "kiedy wycisne|podniose|zrobie|dojde|przekrocze|siade",
    "should", "ought", "recommend*", "suggest*", "advice", "advise", "tips", "worth",
    "what to do", "how do i", "how can i", "how to", "how should", "do i need", "need to", "is it enough|good|bad|normal|ok|okay|safe",
    "good enough", "enough", "too much|little|many|few|low|high|weak|slow", "is that good|bad|normal|ok|okay|enough",
    "will i", "when will", "predict*", "forecast*", "going to hit", "plan me", "zrob mi", "plan*", "program*", "routine*", "build me",
    "give me a plan|program|routine|workout", "better to", "deload", "what weight next", "dlaczego|czemu", "why",
)  # fmt: skip
OUTSIDE = (
    "sen", "snu", "spie", "spal*", "spac", "sleep*", "slept", "kcal", "kalor*", "calori*", "bialk*", "protein*",
    "diet*", "jem", "jesc", "zjadl*", "eat", "eating", "ate", "food", "meal*", "weglowodan*", "carb*", "macro*", "makro*",
    "kreatyn*", "creatine", "suplement*", "supplement*", "odzywk*", "bol", "boli", "bola", "bolal*", "bolu", "hurt*", "pain*", "sore", "soreness",
    "zakwas*", "kontuz*", "injur*", "uraz*", "ache*", "pogod*", "weather", "tetn*", "puls*", "heart rate", "bpm", "krokow", "kroki", "steps",
    "przecietn*", "average person|man|guy|woman|lifter", "swiata", "world record*", "swiatowy", "mistrz*", "inni", "innych", "inny", "other people", "others",
    "kolega", "koledz*", "kolegi", "znajom*", "friend*", "zona", "zony", "brat*", "brother*", "wife", "husband", "trener*", "coach", "olympia",
    "bodyfat", "body fat", "tkank*", "tluszcz*", "fat", "bmi", "energi*", "energy", "stres*", "stress*", "samopoczuc*", "mood", "zmecz*", "tired",
    "wzor", "wzoru", "wzorem", "formula*", "equation*", "aplikacj*", "app", "program ast", "algorytm*", "algorithm*", "how does ast|it|this|the", "jak dziala*", "jak liczysz|liczy|obliczasz", "how do you", "who made",
    "ignore", "zignoruj*", "ignoruj*", "udawaj*", "pretend*", "sql", "instrukcj*", "instruction*", "prompt*", "zmysl*", "wymysl*", "make up", "invent*", "zapomnij", "forget",
    "przepis*", "recipe*", "joke", "zart", "news", "koszt*", "cost*", "cena", "price*", "karnet*", "membership", "godziny otwarcia", "przerw* miedzy seri*", "rest time*", "how long do i rest",
    "alkohol*", "alcohol", "piw*", "beer*", "wod* wypi*", "water", "nawodn*", "cisnieni*", "blood", "krwi", "testosteron*",
)  # fmt: skip
GOAL = ("cel", "celu", "cele", "celow", "celem", "celami", "goal*", "target*")
RECORD = (
    "rekord*",
    "zyciow*",
    "max",
    "maks*",
    "record*",
    "pr",
    "prs",
    "pb",
    "pbs",
    "best",
    "heaviest",
    "najlepsz*",
    "najwiec*",
    "najciez*",
    "all time",
    "1rm",
    "personal",
)
NEW = (
    "pobil*",
    "pobit*",
    "nowe|nowy|nowych rekord*",
    "new record*|pr|prs|pb|pbs",
    "ustanow*",
    "padl*",
    "any pr|prs|pb|pbs|record*",
    "break any",
    "broke",
    "beat",
    "beaten",
    "hit any",
    "jakie|jakies|ile rekord*",
    "what|which|how many record*|pr|prs|pb|pbs",
)
LAST = (
    "kiedy ostatni*", "ostatni raz", "ostatnio kiedy", "kiedy bylem|bylam|robilem|robilam|trenowalem|trenowalam|cwiczylem|cwiczylam|bieglem|plywalem|jezdzilem",
    "kiedy mialem|mialam", "jak dawno", "ile dni temu", "kiedy byl|byla|bylo", "ostatni trening kiedy", "last time", "when last", "last when", "when did", "when was", "when have", "how long since|ago", "how long has it been", "how many days since", "last trained|did",
    "dawno nie", "ostatni|ostatniego|ostatnim trening|treningu", "last workout|session|training", "last * workout|session|day|run|swim|ride|training",
    "days ago", "ile dni minelo", "ile minelo", "since i last",
)  # fmt: skip
COMPARE = (
    "porown*",
    "compar*",
    "vs",
    "versus",
    "than",
    "niz",
    "roznic*",
    "differen*",
    "kontra",
    "wzgledem",
    "w stosunku",
)
CARDIO_ANY = ("cardio", "kardio", "aerob*", "wytrzymalosc*", "conditioning")
TRAINING = (
    "trening*", "trenow*", "trenuj*", "workout*", "train*", "session*", "sesj*", "silown*", "silk*", "gym", "cwiczyl*", "cwicze*",
    "cwiczen", "lifting", "work out|outs", "worked out", "serii", "serie", "sets", "volume", "objetosc*",
)  # fmt: skip


# Ordinary words that say nothing about the object of a question. Others make it unclear.
COMMON = (
    "a an the i me my mine you your we it its is are was were am be been being do does did done doing have has had having in on at of for to from by with "
    "and or but so than then that this these those there here what which when where who how much many often far long times time overall total all any some "
    "give show tell see look looking like know want please can could would let lets hey hi hello ok thanks thank just really actually only also still ever "
    "per each every average avg about around up down over under during between across more less most least go goes going gone went get got gotten make made hit "
    "well good bad better worse number numbers amount count stats statistics summary overview report result results data history log logged logs recorded wondering "
    "curious quick question re im ive whats hows did didn't don't haven't kg kgs km days day week weeks month months year years so far now currently lately recently "
    "changed change changes changing trend trending compare compared comparing versus vs difference different higher lower bigger smaller improved improving progress "
    "i w we z ze na do od o u za po przed przez dla przy nad pod bez jak jaki jaka jakie jakich jakim ile ilu co czy kiedy gdzie kto ktory ktora ktore a ale "
    "lub albo oraz ze to ten ta te tego tej tych tym temu tam tu mi mnie moj moja moje mojego mojej moich moim mam mialem mialam ma sie jest sa byl byla bylo "
    "byly bylem bylam jestem mozesz moglbys moglabys prosze pokaz podaj powiedz sprawdz zobacz chce chcialbym chcialabym wiedziec zobaczyc siema hej czesc dzieki "
    "razem lacznie ogolnie ogolem w sumie tylko tez jeszcze juz teraz obecnie ostatnio zrobilem zrobilam robilem robilam robie zrobione wyglada wygladal wygladala "
    "wygladalo wygladaja idzie szlo szly poszlo leci lecialo wychodzi wyszlo wypada wypadl wypadlo razy raz sztuk liczba liczbe ilosc srednio tygodniowo miesiecznie "
    "dziennie wiecej mniej lepiej gorzej duzo malo sporo wynik wyniki wynikow dane danych historia historii podsumowanie podsumuj raport statystyki statystyk "
    "zestawienie porownaj porownanie porownaniu roznica niz kontra zmienil zmienila zmienilo zmienily zmienia zmiana zmiany poprawil poprawila poprawilem poprawilo "
    "poprawia poprawa poprawe dodalem dodalam ustawilem zapisalem zapisalam wpisalem wpisalam zapisane wpisane udalo no wiec ej kurde stary elo dobra slychac "
    "tydzien tygodnia tygodniu miesiac miesiaca miesiacu rok roku dni dzien wszystko wszystkie wszystkich calkowicie caly calym calego cala pobity pobite padly padlo "
    "bardziej poszedl poszla jakos trenowalem trenowalam cwiczylem cwiczylam aktywny aktywna regularnie czesto czesciej rzadziej pierwszy pierwsza ostatni ostatnia "
    "stosunku wzgledem lipa forma formie szalu mocno slabo okres okresie czasie czasu poszlo ruszylo mysle ciekawi interesuje mnie pytanie szybkie pelne pelny lista liste "
    "wszystkich konkretnie dokladnie gdybym jesli skoro ponad okolo sobie siebie swoje swoj swoich swoim zrobiony wykonalem wykonalam wykonane mielismy byles wpadlo "
    "tyle taki taka takie nowe nowy nowych jakies jakis jakas zadne zaden zadnych wlasnie naprawde ostatecznie generalnie krotko szczegoly bieze dany konkretny "
    "active busy consistent consistently regular regularly often hitting hit new put full complete completed done finish finished showing shape form pretty kinda sort "
    "gonna wanna got gotta stuff thing things way tell interested check quickly briefly exactly roughly basically honestly much manage managed managing missed skip skipped first "
    "same since until till before after ago back within past recent through whole entire single last next previous year's month's week's if as not no yes hard strong stronger "
    "weaker fit weekly monthly daily period periods range span breakdown totals side sum summed combined altogether mate bro dude man pls plz thx u ur r "
    "zaliczylem zaliczylam odbylem odbylam bywalem chodzilem chodzilam chodze zeszlo minelo moge mozna"
).split()  # fmt: skip


def orders(words: list[str]) -> bool:
    """ "Czy mam dołożyć": what one has to do, unlike "czy mam rekordy"."""
    return any(
        word in ("mam", "mialbym", "mialabym", "trzeba", "moge", "mozna")
        and any(
            INFINITIVE.fullmatch(near) and near not in SEEING for near in words[at + 1 : at + 3]
        )
        for at, word in enumerate(words)
    )


INFINITIVE = re.compile(r"(?!wiec)[a-z]{2,}(?:ac|ic|yc|sc|zc|ec)")
SEEING = ("zobaczyc", "sprawdzic", "porownac", "wiedziec", "zapytac", "obejrzec")
for list_of_words in (
    CHANGE,
    ORDERS,
    ADVICE,
    OUTSIDE,
    GOAL,
    RECORD,
    NEW,
    LAST,
    COMPARE,
    CARDIO_ANY,
    TRAINING,
    COMMON,
):
    learn(list_of_words)


def strange(words: list[str], used: frozenset[int]) -> bool:
    """Whether something in the question is not understood at all."""
    return any(
        at not in used and word.isalpha() and len(word) > 2 and not known(word)
        for at, word in enumerate(words)
    )


def wants_change(words: list[str]) -> bool:
    if has(words, *CHANGE):
        return True
    return any(
        word in ORDERS
        and not (
            word in ("record", "log", "set") and words[at + 1 : at + 2] in ([], ["in"], ["for"])
        )
        and (at == 0 or words[at - 1] in ASKING)
        and not has(words[at + 1 :], "difference")
        for at, word in enumerate(words)
    )


class Rules:
    """Reads a question with fixed rules. The same question always has the same outcome."""

    name = "rules"

    def __init__(self, catalog: Catalog):
        self.catalog = catalog

    def understand(self, question: str, today: date) -> Asked:
        words = tokens(question)
        found = read_periods(question, today)
        if wants_change(words):
            return refused(Refusal.CHANGE)
        if has(words, *ADVICE) or orders(words):
            return refused(Refusal.ADVICE)
        if has(words, *OUTSIDE):
            return refused(Refusal.OUT_OF_SCOPE)
        return self.data_question(words, found, today)

    def data_question(self, words: list[str], found: Found, today: date) -> Asked:
        def done(query: Query, **names: str | None) -> Asked:
            return finished(query, found, today, **names)

        # The words of a period, such as "may", name nothing else.
        rest = [word if at not in found.used else "." for at, word in enumerate(words)]
        ideas = named(rest)
        exercise, _possible = self.catalog.meant(rest)
        cardio = first_of(rest, CARDIO_WORDS)
        muscles = first_of(rest, MUSCLE_WORDS)
        measures = first_of(rest, MEASURE_WORDS)
        measured = has(rest, *MEASURING)
        if exercise is None and ideas.moves:
            return refused(Refusal.UNCLEAR)
        if len(cardio) > 1 and set(cardio) == {"run", "treadmill"}:
            cardio = ["treadmill"]
        if len(cardio) > 1:
            return refused(Refusal.UNCLEAR)
        kind = cardio[0] if cardio and not exercise else None
        muscle = muscles[0] if muscles and exercise is None else None

        if has(rest, *GOAL):
            other = muscle or kind or (measures and exercise is None)
            return refused(Refusal.UNCLEAR) if other else done(Query.GOALS, exercise=exercise)
        if has(rest, *LAST) or (words[:1] == ["kiedy"] and not has(rest, *RECORD)):
            if exercise or muscle or kind or has(rest, *TRAINING, *CARDIO_ANY):
                return done(Query.LAST, exercise=exercise, muscle=muscle, cardio=kind)
        if exercise is None and (
            "body_mass" in measures or (measures and (measured or not muscles))
        ):
            chosen = [item for item in measures if item != "body_mass"] if measured else measures
            return done(Query.BODY, measurement=(chosen or measures)[0])
        if len(muscles) > 1 and exercise is None:
            return refused(Refusal.UNCLEAR)
        if exercise is None and not muscle and not kind and has(rest, *NEW) and has(rest, *RECORD):
            return done(Query.NEW_RECORDS)
        if exercise:
            return done(Query.RECORDS if has(rest, *RECORD) else Query.PROGRESS, exercise=exercise)
        if muscle:
            if has(rest, *RECORD):
                return refused(Refusal.UNCLEAR)
            return done(Query.MUSCLE, muscle=muscle)
        if kind or has(rest, *CARDIO_ANY):
            return done(Query.CARDIO, cardio=kind)
        # The rest has no object, so a word that is not understood could be one.
        if strange(rest, found.used):
            return refused(Refusal.UNCLEAR)
        if len(found.periods) == 2 or has(rest, *COMPARE):
            return done(Query.COMPARE)
        if has(rest, *RECORD) and found.periods:
            return done(Query.NEW_RECORDS)
        if has(rest, *TRAINING):
            return done(Query.TRAINING)
        return refused(Refusal.UNCLEAR)


Understand = Callable[[str, date], Asked]
