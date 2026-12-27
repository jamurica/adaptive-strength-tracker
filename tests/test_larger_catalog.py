"""Version 2 of the starter catalog: 61 more exercises and Polish names (DECISIONS 101).

A name of before keeps its match, an existing database gets only additions, and the search stays
useful with twice as many exercises.
"""

import json
from collections import defaultdict
from collections.abc import Callable, Iterator
from datetime import date

import pytest
from ast_app import seed
from ast_app.analytics.model import DEFAULT_MUSCLE_MAP_CONFIG
from ast_app.catalog import search_library
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.domain import LoadingConvention, normalize_name, personal_name_key
from ast_app.models import LOCAL_USER_ID, Exercise, ExerciseAlias
from ast_app.notebook import CANDIDATES, LATER_CANDIDATES, match_names
from ast_app.planning.plan_text import MUSCLE_WORDS
from ast_app.schemas import ExerciseInput
from ast_app.starter_catalog import added_exercises, catalog_source, later_names, load_catalog
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

API = "/api/v1"
RECORDS = {record.slug: record for record in load_catalog()}
FIRST = [record for record in RECORDS.values() if record.since == 1]
LATER = [record for record in RECORDS.values() if record.since == 2]
FIRST_NAMES = {name for record in FIRST for name in (record.canonical_name, *record.aliases)}


@pytest.fixture
def session(settings: Settings) -> Iterator[Session]:
    engine = make_engine(settings)
    try:
        with Session(engine) as opened:
            yield opened
    finally:
        engine.dispose()


@pytest.fixture
def first_catalog(session: Session) -> Session:
    """A database with version 1 of the catalog, as an installation from before has it."""
    for record in FIRST:
        exercise = seed.create_exercise(
            session,
            record.exercise_input(),
            exercise_id=record.exercise_id,
            source=catalog_source(1),
        )
        exercise.aliases.extend(
            seed.make_alias(name, is_canonical=False) for name in record.aliases
        )
    session.commit()
    return session


def update(session: Session) -> seed.CatalogUpdate:
    done = seed.update_catalog(session)
    session.commit()
    return done


def matches(session: Session, names: set[str]) -> dict[str, tuple[str, str | None, list[str]]]:
    spellings = {personal_name_key(name): name for name in sorted(names)}
    return {
        spellings[key]: (
            plan.match,
            plan.matched.canonical_name if plan.matched else None,
            [item.canonical_name for item in plan.candidates],
        )
        for key, plan in match_names(session, spellings, [], user_id=LOCAL_USER_ID).items()
        if key
    }


# The records.


def test_the_new_exercises_are_complete() -> None:
    assert (len(FIRST), len(LATER)) == (60, 61)
    for record in LATER:
        assert record.primary_muscles and record.description, record.slug
        assert "unknown" not in (
            record.equipment_type,
            record.mechanics,
            record.execution,
            record.loading_convention,
        )
        assert record.aliases, record.slug
        # The convention follows the equipment, as in version 1.
        if record.equipment_type == "dumbbell" and record.slug != "dumbbell-goblet-squat":
            assert record.loading_convention == LoadingConvention.PER_HAND, record.slug
        if record.equipment_type in ("barbell", "cable", "kettlebell"):
            assert record.loading_convention == LoadingConvention.TOTAL, record.slug
    for record in RECORDS.values():
        assert record.polish_names, record.slug


def test_no_name_is_a_muscle_of_a_plan() -> None:
    words = {personal_name_key(word) for words in MUSCLE_WORDS.values() for word in words}
    names = {
        personal_name_key(name)
        for record in RECORDS.values()
        for name in (record.canonical_name, *record.other_names)
    }
    assert not words & names
    # Also without the Polish letters no two exercises have the same name.
    assert len(names) == sum(1 + len(record.other_names) for record in RECORDS.values())


def test_every_region_has_exercises_on_two_kinds_of_equipment() -> None:
    region = {slug: item.slug for slug, item in DEFAULT_MUSCLE_MAP_CONFIG.region_by_muscle.items()}
    kinds = defaultdict(set)
    for record in RECORDS.values():
        for muscle in record.primary_muscles:
            kinds[region[muscle]].add(record.equipment_type)
    assert set(kinds) == set(region.values())
    assert {name for name, found in kinds.items() if len(found) < 2} == set()


# Names from before.


def test_a_name_of_before_gives_the_same_exercise_and_the_same_first_suggestions(
    first_catalog: Session,
) -> None:
    names = set(FIRST_NAMES)
    for name in FIRST_NAMES:
        parts = name.split()
        names |= {" ".join(parts[:end]) for end in range(1, len(parts))}
        names |= {" ".join(parts[start:]) for start in range(1, len(parts))}
        names |= {" ".join(reversed(parts)), name[:-1], name[:3] + name[4:], name.upper()}
    # Names of the documents and tests, and one that means nothing.
    names |= {"wyciskanie skos", "Podciąganie 45° (wąsko)", "Wyciskanie, skos (30°)", "Zzz qqq"}
    before = matches(first_catalog, names)
    done = update(first_catalog)
    assert (len(done.added), done.names, done.kept) == (61, 60, [])
    after = matches(first_catalog, names)
    assert {name for name, found in before.items() if found[0] == "catalog"} >= FIRST_NAMES
    changed = 0
    new_names = {
        personal_name_key(name)
        for record in LATER
        for name in (record.canonical_name, *record.other_names)
    }
    for name, (match, matched, candidates) in before.items():
        found = after[name]
        if match == "catalog":
            assert found == (match, matched, candidates), name
        elif found[0] == "catalog":
            # Only the whole name of a new exercise is recognized now.
            assert personal_name_key(name) in new_names, name
        else:
            assert found[2][: len(candidates)] == candidates, name
            assert len(candidates) <= CANDIDATES
            assert len(found[2]) <= len(candidates) + LATER_CANDIDATES
            changed += found[2] != candidates
    assert changed


def test_a_new_name_is_recognized_also_without_polish_letters(session: Session) -> None:
    update(session)
    found = matches(
        session, {"Hack Squat", "Wyciskanie sztangi na lawce skosnej", "przysiad na hack maszynie"}
    )
    assert [item[:2] for item in found.values()] == [
        ("catalog", "Machine Hack Squat"),
        ("catalog", "Incline Barbell Bench Press"),
        ("catalog", "Machine Hack Squat"),
    ]
    [(match, matched, candidates)] = matches(session, {"Hack sqat"}).values()
    assert (match, matched) == ("uncertain", None) and "Machine Hack Squat" in candidates


def test_a_personal_name_goes_before_a_new_exercise(
    client: TestClient, first_catalog: Session
) -> None:
    text = "01.12\nHack Squat 100x8"
    row = RECORDS["leg-press"]
    choice = {"name": "Hack Squat", "exercise_id": row.exercise_id, "remember": True}
    body = {"text": text, "year": 2026, "today": date(2026, 12, 27).isoformat()}
    response = client.post(f"{API}/notebook/import", json={**body, "names": [choice]})
    assert response.status_code in (200, 201), response.text
    update(first_catalog)
    [name] = client.post(f"{API}/notebook/preview", json=body).json()["names"]
    assert (name["match"], name["exercise_name"]) == ("personal_alias", "Leg Press")


# An existing database.


def names_of(session: Session, exercise_id: str) -> set[str]:
    query = select(ExerciseAlias.name).where(ExerciseAlias.exercise_id == exercise_id)
    return set(session.scalars(query))


def test_an_update_keeps_the_exercises_and_changes_of_the_user(
    client: TestClient, first_catalog: Session
) -> None:
    def send(method: str, path: str, payload: dict | None = None) -> dict:
        response = client.request(method, f"{API}{path}", json=payload)
        assert response.status_code in (200, 201), response.text
        return response.json()

    own = send(
        "POST",
        "/exercises",
        {
            "canonical_name": "Hack Squat",
            "category": "Mine",
            "movement_pattern": "Mine",
            "muscles": [{"muscle": "quadriceps", "role": "primary", "weight": 0.8}],
        },
    )
    pending = send("POST", "/exercise-requests", {"name": "Wykroki z hantlami"})
    row = RECORDS["barbell-bent-over-row"].exercise_id
    send("POST", f"/exercises/{row}/aliases", {"name": "T-Bar Row"})
    press = RECORDS["leg-press"].exercise_id
    edited = {"muscles": [{"muscle": "glutes", "role": "primary", "weight": 0.9}]}
    send("PUT", f"/exercises/{press}/muscles", {**edited, "unmapped_muscle_labels": []})
    shrug = first_catalog.get(Exercise, RECORDS["dumbbell-shrug"].exercise_id)
    shrug.canonical_name = "My shrug"
    first_catalog.commit()
    bench = client.get(f"{API}/exercises", params={"q": "Barbell Bench Press"}).json()[0]
    alias = next(item for item in bench["aliases"] if item["name"] == "Flat Barbell Press")
    response = client.delete(f"{API}/exercises/{bench['id']}/aliases/{alias['id']}")
    assert response.status_code == 200

    before = {item["id"]: item for item in client.get(f"{API}/exercises").json()}
    done = update(first_catalog)
    after = {item["id"]: item for item in client.get(f"{API}/exercises").json()}
    # What the user has under one of the names is not added a second time.
    assert done.kept == [
        ("T-Bar Row", "Barbell Bent-Over Row"),
        ("Machine Hack Squat", "Hack Squat"),
        ("Dumbbell Lunge", "Wykroki z hantlami"),
    ]
    assert len(done.added) == 58 and len(after) == len(before) + 58
    for exercise_id, old in before.items():
        new = dict(after[exercise_id])
        added = [item for item in new.pop("aliases") if item not in old["aliases"]]
        untouched = exercise_id in (own["id"], pending["id"], shrug.id)
        assert len(added) == (0 if untouched else 1), old["canonical_name"]
        source = old["source"] if untouched else seed.CATALOG_SOURCE
        assert new == {k: v for k, v in old.items() if k not in ("aliases", "source")} | {
            "source": source
        }
    assert "Flat Barbell Press" not in names_of(first_catalog, bench["id"])


def test_an_own_exercise_without_the_polish_letters_is_the_same_one(
    client: TestClient, first_catalog: Session
) -> None:
    own = client.post(f"{API}/exercises", json={"canonical_name": "Wioslowanie polsztanga"}).json()
    pull = client.post(f"{API}/exercises", json={"canonical_name": "Sciaganie wlasne"}).json()
    # The user has the Polish name of the lat pulldown for an exercise of their own.
    name = {"name": "Sciaganie drazka wyciagu do klatki"}
    client.post(f"{API}/exercises/{pull['id']}/aliases", json=name)
    done = update(first_catalog)
    assert done.kept == [("T-Bar Row", "Wioslowanie polsztanga")]
    [polish] = RECORDS["lat-pulldown"].polish_names
    assert done.taken == [(polish, "Lat Pulldown", "Sciaganie wlasne")]
    assert (len(done.added), done.names) == (60, 59)
    text = {"text": "01.12\nWiosłowanie półsztangą 60x8", "year": 2026, "today": "2026-12-27"}
    [found] = client.post(f"{API}/notebook/preview", json=text).json()["names"]
    names = [found["exercise_name"], *(item["name"] for item in found["candidates"])]
    assert "Wioslowanie polsztanga" in names and "T-Bar Row" not in names
    again = update(first_catalog)
    assert (again.added, again.names, again.taken) == ([], 0, [])
    assert names_of(first_catalog, own["id"]) == {"Wioslowanie polsztanga"}


def test_a_second_update_adds_nothing_and_brings_no_deleted_name_back(
    client: TestClient, first_catalog: Session
) -> None:
    update(first_catalog)
    bench = RECORDS["barbell-bench-press"]
    [name] = bench.polish_names
    [found] = client.get(f"{API}/exercises", params={"q": name}).json()
    alias = next(item for item in found["aliases"] if item["name"] == name)
    path = f"{API}/exercises/{bench.exercise_id}/aliases/{alias['id']}"
    assert client.delete(path).status_code == 200
    done = update(first_catalog)
    assert (done.added, done.names, done.kept) == ([], 0, [])
    assert name not in names_of(first_catalog, bench.exercise_id)


def test_an_updated_database_has_the_catalog_of_a_new_one(
    first_catalog: Session, database_factory: Callable[[str], Settings]
) -> None:
    def content(session: Session) -> dict[str, object]:
        return {
            item.id: (
                item.canonical_name,
                item.source,
                sorted(alias.normalized_name for alias in item.aliases),
                sorted(
                    (a.muscle_id, a.role, a.weight, a.position) for a in item.muscle_assignments
                ),
            )
            for item in session.scalars(select(Exercise))
        }

    update(first_catalog)
    engine = make_engine(database_factory("new.sqlite3"))
    try:
        with Session(engine) as fresh:
            update(fresh)
            assert content(fresh) == content(first_catalog)
            assert {
                exercise_id: frozenset(
                    name for name in names if name in later_names().get(exercise_id, frozenset())
                )
                for exercise_id, (_, _, names, _) in content(fresh).items()
            } == dict(later_names())
    finally:
        engine.dispose()


def test_the_command_says_what_it_did(
    first_catalog: Session,
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture,
) -> None:
    seed.create_exercise(first_catalog, RECORDS["crunch"].exercise_input())
    own = ExerciseInput(canonical_name="Arnoldki")
    seed.create_exercise(first_catalog, own)
    first_catalog.commit()
    monkeypatch.setattr(seed, "Settings", lambda: settings)
    seed.main()
    assert capsys.readouterr().out.splitlines() == [
        "Added 60 exercises, and 59 names of exercises that were there.",
        "Not added: Crunch. The catalog has one of its names already, for Crunch.",
        'Not added: the name "Arnoldki" of Dumbbell Arnold Press. The catalog has it for Arnoldki.',
    ]


# The search.


def found(client: TestClient, query: str, limit: int = 12) -> list[str]:
    response = client.get(f"{API}/exercises", params={"q": query, "limit": limit})
    assert response.status_code == 200, response.text
    return [item["canonical_name"] for item in response.json()]


def catalog_names(canonical_name: str) -> list[str]:
    """All the normalized names of a starter exercise."""
    record = next(item for item in RECORDS.values() if item.canonical_name == canonical_name)
    return [normalize_name(name) for name in (record.canonical_name, *record.other_names)]


def test_the_search_finds_words_in_any_order_and_without_accents(
    client: TestClient, run_seed: Callable[[], int]
) -> None:
    run_seed()
    assert found(client, "press incline")[:2] == [
        "Incline Dumbbell Press",
        "Smith Machine Incline Press",
    ]
    assert found(client, "PODCIAGANIE drazku") == found(client, "podciąganie drążku") != []
    assert found(client, "skos lawce") == found(client, "ławce skos") != []
    # Of names with all the words, the closest first.
    assert found(client, "barbell press")[0] == "Barbell Bench Press"
    # The same name first.
    assert found(client, "leg press")[0] == "Leg Press"
    assert found(client, "crunch")[0] == "Crunch"
    # Only similar letters: nothing has the word, so the closest names are offered.
    assert found(client, "benc pres", 1) == ["Barbell Bench Press"]
    # With real matches there are no unrelated ones behind them.
    for name in found(client, "dip"):
        assert any("dip" in item for item in catalog_names(name)), name


def test_the_search_knows_the_words_for_muscles(
    client: TestClient, run_seed: Callable[[], int]
) -> None:
    run_seed()
    calves = found(client, "łydki")
    assert calves == found(client, "lydki") == found(client, "Calves")
    assert "Machine Seated Calf Raise" in calves and "Leg Press" not in calves
    # The names with the word go first, then the other exercises for the muscle.
    biceps = found(client, "biceps")
    named = [name for name in biceps if "biceps" in " ".join(catalog_names(name))]
    assert biceps[: len(named)] == named and "Barbell Curl" in biceps
    assert "Hanging Leg Raise" in found(client, "brzuch")


def test_a_search_does_not_put_a_new_exercise_before_the_ones_of_before(session: Session) -> None:
    update(session)
    exercises = list(session.scalars(select(Exercise).order_by(Exercise.canonical_name)))
    added = added_exercises()
    searches = set()
    for name in FIRST_NAMES:
        words = personal_name_key(name).split()
        searches |= {" ".join(words[start:]) for start in range(len(words))}
        searches |= {" ".join(words[:end]) for end in range(1, len(words))}
    assert "lateral raise" in searches
    for search in sorted(searches):
        first = search_library(exercises, search, ())[0]
        if first.id in added:
            # Only a new exercise with exactly this name goes first.
            assert search in catalog_names(first.canonical_name), search
    assert search_library(exercises, "lateral raise", ())[0].canonical_name == (
        "Dumbbell Lateral Raise"
    )


def test_logged_exercises_come_first_among_equally_good_ones(
    client: TestClient, other_client: TestClient, run_seed: Callable[[], int]
) -> None:
    run_seed()
    plain = found(client, "dumbbell", 40)
    # First the exercises of the first catalog, then the new ones.
    first = {record.canonical_name for record in FIRST}
    assert plain == sorted(plain, key=lambda name: name not in first)
    chosen = RECORDS["dumbbell-shrug"]
    response = client.post(
        f"{API}/workouts",
        json={
            "title": "Synthetic",
            "performed_on": "2026-12-01",
            "status": "completed",
            "exercises": [
                {
                    "exercise_id": chosen.exercise_id,
                    "original_name": chosen.canonical_name,
                    "loading_convention": "per_hand",
                    "execution": "bilateral",
                    "sets": [
                        {
                            "set_type": "working",
                            "status": "completed",
                            "weight_kg": 20,
                            "repetitions": 10,
                        }
                    ],
                }
            ],
        },
    )
    assert response.status_code == 201, response.text
    assert found(client, "dumbbell", 1) == ["Dumbbell Shrug"]
    # An exact name still goes before a logged exercise.
    assert found(client, "Dumbbell Lunge", 1) == ["Dumbbell Lunge"]
    # Another owner sees the catalog without a trace of it.
    assert found(other_client, "dumbbell", 40) == plain
    listed = {
        item["canonical_name"]: item["logged"] for item in client.get(f"{API}/exercises").json()
    }
    assert [name for name, logged in listed.items() if logged] == ["Dumbbell Shrug"]
    assert not any(item["logged"] for item in other_client.get(f"{API}/exercises").json())


def test_the_whole_library_fits_in_one_answer(
    client: TestClient, run_seed: Callable[[], int]
) -> None:
    run_seed()
    assert len(client.get(f"{API}/exercises").json()) == len(RECORDS)
    assert client.get(f"{API}/exercises", params={"limit": 501}).status_code == 422
    assert json.dumps(found(client, "zzzz")) == "[]"
