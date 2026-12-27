"""Hints for an own plan: too few sets, a muscle left out, a lasting swap (DECISIONS 099).

Synthetic data only. A hint offers changes and makes none. What an option promises is compared with
the plan after the same change.
"""

from datetime import timedelta
from uuid import uuid4

import pytest
from ast_app.domain import PlanMuscle
from ast_app.planning.plan_hints import ENOUGH, MAX_HINTS, REGION_MUSCLE, WITHOUT_HINTS
from ast_app.planning.profiles import PROFILES
from fastapi.testclient import TestClient
from test_own_plan_proposals import (
    DAY,
    THREE_DAYS,
    demo,
    demo_settings,
    from_text,
    get,
    save,
    swap,
)
from test_own_plan_targets import exercises, log, one_module, saved_with
from test_own_plans_api import BENCH, CURL, ROW, SQUAT, line, send

__all__ = ["demo", "demo_settings", "exercises"]

DUMBBELL = "Flat Dumbbell Bench Press"
FULL = """Plan: Full body
Order: A, B
A:
Barbell Back Squat 3x5-8
Barbell Bench Press 3x5-8
Seated Cable Row 3x8-12
B:
Barbell Romanian Deadlift 3x6-10
Seated Dumbbell Shoulder Press 3x8-12
Pull-Up 3x6-12
"""
PUSH = """Plan: Push
A:
Barbell Bench Press 4x5-8
Seated Dumbbell Shoulder Press 4x8-12
Cable Triceps Pushdown 4x8-12
"""


def hints(client: TestClient, plan: dict, **params: object) -> dict:
    return get(client, f"/plans/{plan['id']}/hints", **{"as_of": DAY.isoformat()} | params)


def hide(client: TestClient, plan: dict, keys: list[dict], revision: int = 1, code: int = 0):
    payload = {"revision": revision, "hidden": keys}
    path = f"/plans/{plan['id']}/hidden-hints?as_of={DAY.isoformat()}"
    return send(client, "PUT", path, payload, code)


def about(found: dict) -> list[str]:
    return [hint["muscle"] or hint["exercise_name"] for hint in found["hints"]]


def key(muscle: str) -> dict:
    return {"muscle": muscle, "module": None, "exercise_id": None}


def content(plan: dict) -> dict:
    """The body that saves the plan as it is."""
    fields = ("exercise_id", "muscle", "sets", "rep_min", "rep_max")
    fields += ("target_load_kg", "target_by", "start_load_kg", "loading_convention")
    return {
        "name": plan["name"],
        "order": plan["order"],
        "revision": plan["revision"],
        "modules": [
            {
                "label": module["label"],
                "name": module["name"],
                "items": [{name: item[name] for name in fields} for item in module["items"]],
            }
            for module in plan["modules"]
        ],
    }


def only(client: TestClient, plan: dict, muscle: str) -> dict | None:
    """The hint for one muscle, also when three others would come before it."""
    found = hide(client, plan, [key(item) for item in REGION_MUSCLE.values() if item != muscle])
    return found["hints"][0] if found["hints"] else None


# The sets of one round.


def test_the_first_example_of_the_plan(demo: TestClient) -> None:
    """38 sets a round: each of twelve regions has a share of 6.33 weighted sets, and three get 3."""
    plan = from_text(demo, THREE_DAYS)
    found = hints(demo, plan)
    assert set(about(found)) == {"hamstrings", "abdominals", "calves"}
    assert (found["revision"], found["hidden"], found["hidden_now"]) == (1, [], 0)
    assert found["without_muscles"] == []
    for hint in found["hints"]:
        assert hint["kind"] == "few_sets"
        assert hint["now"] == {"sets": 3, "share": 6.33}
        assert hint["sets_missing"] == 3
        assert hint["key"] == key(hint["muscle"])
        more, *new = hint["options"]
        assert (more["kind"], more["module"], more["sets"]) == ("more_sets", "B", 5)
        assert more["after"] == {"sets": 5, "share": 6.67}
        assert [(item["kind"], item["module"], item["line"]) for item in new] == [
            ("new_line", "C", None),
            ("new_line", "A", None),
        ]


def test_a_muscle_without_any_set_is_left_out(demo: TestClient) -> None:
    found = hints(demo, from_text(demo, FULL))
    assert [(hint["kind"], hint["muscle"]) for hint in found["hints"]] == [
        ("left_out", "abdominals"),
        ("left_out", "calves"),
    ]
    calves = found["hints"][1]
    assert calves["now"] == {"sets": 0, "share": 3} and calves["sets_missing"] == 3
    # The squats of module A train the calves' area more than the deadlift of module B.
    assert [item["module"] for item in calves["options"]] == ["A", "B"]


def test_at_most_three_and_the_ones_left_out_come_first(demo: TestClient) -> None:
    found = hints(demo, from_text(demo, PUSH))
    assert len(found["hints"]) == MAX_HINTS == 3
    assert {hint["kind"] for hint in found["hints"]} == {"left_out"}


def test_a_plan_that_has_only_begun_gets_no_hint(demo: TestClient) -> None:
    found = hints(demo, from_text(demo, "Plan: One\nA:\nBarbell Bench Press 4x5-8\n"))
    assert found["hints"] == []


@pytest.mark.parametrize("profile", ["hybrid", "strength", "hypertrophy", "maintenance"])
def test_four_regions_never_get_a_hint(demo: TestClient, profile: str) -> None:
    """User decision (DECISIONS 100), also where a profile gives them half of the weight."""
    assert WITHOUT_HINTS == {"forearms", "traps_neck", "lower_back", "adductors"}
    send(demo, "PUT", "/settings/profile", {"profile": profile})
    # Many sets of presses only, so that every other region is far below its share.
    text = "Plan: Presses\nA:\nBarbell Bench Press 10x\nFlat Dumbbell Bench Press 10x\nchest 10x\n"
    plan = from_text(demo, text)
    shown = set()
    hidden: list[dict] = []
    while found := hints(demo, plan)["hints"]:
        shown |= {hint["muscle"] for hint in found}
        hidden += [hint["key"] for hint in found]
        hide(demo, plan, hidden)
    assert {"calves", "hamstrings", "biceps", "abdominals", "upper_back"} <= shown
    assert shown.isdisjoint(WITHOUT_HINTS | {"obliques"})
    # Every region that can get a hint has a word of its own.
    for region, _weight in PROFILES[profile].region_weights or ():
        assert region in WITHOUT_HINTS or REGION_MUSCLE[region] in PlanMuscle


@pytest.mark.parametrize(
    "text", [THREE_DAYS, FULL, PUSH, THREE_DAYS.replace("A, B, C", "A, B, A, C")]
)
def test_every_option_does_what_it_says(demo: TestClient, text: str) -> None:
    plan = from_text(demo, text)
    before = hints(demo, plan)
    assert before["hints"]
    for hint in before["hints"]:
        for option in hint["options"]:
            changed = content(send(demo, "GET", f"/plans/{plan['id']}"))
            [module] = [item for item in changed["modules"] if item["label"] == option["module"]]
            if option["kind"] == "more_sets":
                module["items"][option["line"]]["sets"] = option["sets"]
            else:
                assert option["kind"] == "new_line" and option["line"] is None
                module["items"].append(line(muscle=hint["muscle"], sets=option["sets"]))
            assert 2 <= option["sets"] <= 5
            other = send(
                demo, "POST", "/plans", {k: changed[k] for k in changed if k != "revision"}
            )
            after = only(demo, other, hint["muscle"])
            share = option["after"]["sets"] / option["after"]["share"]
            assert share > hint["now"]["sets"] / hint["now"]["share"]
            assert (after and after["now"]) == (None if share >= ENOUGH else option["after"]), (
                option
            )


def test_a_module_counts_as_often_as_it_comes(demo: TestClient) -> None:
    full = FULL.replace("Squat 3x", "Squat 5x")
    once = from_text(demo, full + "abs 2x\n")
    assert "abdominals" in about(hints(demo, once))
    twice = from_text(demo, full.replace("A, B", "A, B, B") + "abs 2x\n")
    assert "abdominals" not in about(hints(demo, twice))
    # A module that is not in the order never comes.
    never = from_text(demo, FULL.replace("A, B", "A, B, C") + "C:\nabs 5x\ncalves 5x\n")
    outside = content(never) | {"order": ["A", "B"]}
    changed = send(demo, "PUT", f"/plans/{never['id']}", outside)
    found = hints(demo, changed)
    assert about(found) == ["abdominals", "calves"]
    assert {item["module"] for hint in found["hints"] for item in hint["options"]} == {"A", "B"}


def test_the_weights_are_those_of_the_profile(demo: TestClient) -> None:
    plan = from_text(demo, THREE_DAYS)
    assert "calves" in about(hints(demo, plan))
    send(demo, "PUT", "/settings/profile", {"profile": "strength"})
    # Half the weight, so three sets are enough. Hamstrings keep the full one.
    found = about(hints(demo, plan))
    assert "calves" not in found and "hamstrings" in found


def test_an_exercise_without_muscles_is_named(
    client: TestClient, exercises: dict[str, str]
) -> None:
    own = send(client, "POST", "/exercises", {"canonical_name": "Synthetic sled"})
    plan = one_module(
        client, line(own["id"], 5), line(exercises[SQUAT], 5), line(exercises[ROW], 5)
    )
    found = hints(client, plan)
    assert found["without_muscles"] == ["Synthetic sled"]
    assert len(found["hints"]) == 3


# An exercise that is always replaced.


@pytest.mark.parametrize(
    ("trained", "expected"),
    [
        ([DUMBBELL, DUMBBELL], False),
        ([DUMBBELL, DUMBBELL, DUMBBELL], True),
        ([BENCH, DUMBBELL, DUMBBELL, DUMBBELL], True),
        ([DUMBBELL, DUMBBELL, BENCH, DUMBBELL], False),
        ([DUMBBELL, DUMBBELL, DUMBBELL, BENCH], False),
        ([DUMBBELL, "Incline Dumbbell Press", DUMBBELL], False),
        # A workout outside the plan says nothing.
        ([DUMBBELL, CURL, DUMBBELL, DUMBBELL], True),
        ([BENCH, BENCH, BENCH], False),
    ],
)
def test_three_swaps_in_a_row_for_the_same_exercise(
    client: TestClient, exercises: dict[str, str], trained: list[str], expected: bool
) -> None:
    log(client, 0, exercises[BENCH], (80, 6))
    plan = one_module(client, line(exercises[BENCH], 3, "5-8", target_load_kg=100))
    for number, name in enumerate(trained):
        log(client, 3 + 3 * number, exercises[name], (30, 8))
    found = [hint for hint in hints(client, plan)["hints"] if hint["kind"] == "swapped"]
    assert bool(found) == expected
    if expected:
        [hint] = found
        assert (hint["module"], hint["exercise_name"], hint["instead_name"]) == (
            "A",
            BENCH,
            DUMBBELL,
        )
        assert len(hint["workouts"]) == 3 and hint["workouts"] == sorted(hint["workouts"])[::-1]
        assert hint["key"] == {"muscle": None, "module": "A", "exercise_id": exercises[BENCH]}
        [option] = hint["options"]
        assert (option["kind"], option["line"], option["sets"]) == ("replace", 0, None)
        assert option["new_exercise_id"] == exercises[DUMBBELL]


def test_a_swap_hint_goes_with_the_change_and_not_with_another_one(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench, dumbbell = exercises[BENCH], exercises[DUMBBELL]
    log(client, 0, bench, (80, 6))
    plan = one_module(client, line(bench, 3, "5-8"))
    for day in (3, 6, 9):
        log(client, day, dumbbell, (30, 8))
    # Another change of the plan does not make the three workouts undone.
    saved_with(client, plan, line(bench, 4, "5-8"))
    assert about(hints(client, plan)) == [BENCH]
    # The change that the hint offers.
    saved_with(client, plan, line(dumbbell, 4, "5-8"))
    assert hints(client, plan)["hints"] == []
    # A muscle has no exercise that could be replaced.
    saved_with(client, plan, line(muscle="chest", sets=3))
    assert hints(client, plan)["hints"] == []


# Hiding.


def test_a_hidden_hint_stays_away_while_the_plan_is_the_same(demo: TestClient) -> None:
    plan = from_text(demo, THREE_DAYS)
    first, *others = about(hints(demo, plan))
    answer = hide(demo, plan, [key(first)])
    assert about(answer) == others
    assert (answer["hidden"], answer["hidden_now"]) == ([key(first)], 1)
    # Another day and another request do not bring it back.
    assert hints(demo, plan) == answer
    later = hints(demo, plan, as_of=(DAY + timedelta(days=40)).isoformat())
    assert first not in about(later)

    # Another name, or only another place in the order, is the same plan.
    body = content(send(demo, "GET", f"/plans/{plan['id']}"))
    same = send(demo, "PUT", f"/plans/{plan['id']}", body | {"name": "Another name"})
    assert same["revision"] == 1
    moved = send(demo, "PUT", f"/plans/{plan['id']}", body | {"next_place": 2})
    assert moved["revision"] == 2 and first not in about(hints(demo, plan))
    hide(demo, plan, [], revision=1, code=409)


def of_line(plan: dict, name: str) -> tuple[str, int]:
    """The module and the number of the line with this exercise or muscle."""
    return next(
        (module["label"], index)
        for module in plan["modules"]
        for index, item in enumerate(module["items"])
        if name in (item["muscle"], item["exercise_name"])
    )


def with_line(plan: dict, name: str, **values: object) -> dict:
    """The body that saves the plan with other values on one line."""
    label, index = of_line(plan, name)
    body = content(plan)
    [module] = [item for item in body["modules"] if item["label"] == label]
    module["items"][index] |= values
    return body


@pytest.mark.parametrize(
    ("name", "values", "stays"),
    [
        # What says nothing about the calves.
        (BENCH, {"target_load_kg": 110, "target_by": "2027-05-01"}, True),
        (BENCH, {"sets": 5}, True),
        ("calves", {"rep_min": 8, "rep_max": 12}, True),
        ("Seated Cable Row", {"exercise_id": None, "muscle": "back"}, True),
        # Their sets.
        ("calves", {"sets": 2}, False),
        ("calves", {"sets": None}, False),
        ("calves", {"muscle": "abdominals"}, False),
    ],
)
def test_only_a_change_about_the_hint_brings_it_back(
    demo: TestClient, name: str, values: dict, stays: bool
) -> None:
    """User decision (DECISIONS 100): other changes of the plan leave it hidden."""
    text = THREE_DAYS.replace("abs 3x12-20\n", "")
    plan = from_text(demo, text)
    assert "calves" in about(hints(demo, plan))
    hide(demo, plan, [key("calves")])
    body = with_line(plan, name, **values)
    # The form says before saving what the saved plan then has.
    before = preview(demo, draft_of(body, plan_id=plan["id"]))
    assert ("calves" not in about(before)) == stays
    changed = send(demo, "PUT", f"/plans/{plan['id']}", body)
    assert changed["revision"] == 2
    assert hints(demo, plan) == before
    assert before["hidden"] == ([key("calves")] if stays else [])
    if not stays:
        # Going back is one more change of the same sets, and the owner has seen the hint again.
        undone = content(plan) | {"revision": 2}
        send(demo, "PUT", f"/plans/{plan['id']}", undone)
        assert "calves" in about(hints(demo, plan))


def test_a_hint_that_is_settled_is_forgotten(demo: TestClient) -> None:
    """Enough sets end the hint. When they go again, it is a new one."""
    plan = from_text(demo, THREE_DAYS)
    hide(demo, plan, [key("calves")])
    changed = send(demo, "PUT", f"/plans/{plan['id']}", with_line(plan, "biceps", muscle="calves"))
    found = hints(demo, plan)
    assert "calves" not in about(found) and found["hidden"] == []
    send(demo, "PUT", f"/plans/{plan['id']}", content(plan) | {"revision": changed["revision"]})
    assert "calves" in about(hints(demo, plan))


def test_other_modules_and_a_round_change_only_what_they_are_about(demo: TestClient) -> None:
    plan = from_text(demo, THREE_DAYS)
    muscles = ["hamstrings", "abdominals", "calves"]
    assert set(about(hints(demo, plan))) == set(muscles)
    hide(demo, plan, [key(muscle) for muscle in muscles])
    # One more exercise for the hamstrings, which does nothing for the other two.
    body = content(plan)
    library = {item["canonical_name"]: item["id"] for item in get(demo, "/exercises", limit=200)}
    body["modules"][2]["items"].append(line(library["Barbell Romanian Deadlift"], 1))
    plan = send(demo, "PUT", f"/plans/{plan['id']}", body)
    assert hints(demo, plan)["hidden"] == [key("abdominals"), key("calves")]
    # The line moves to another module. A round has as many sets as before.
    body = content(plan)
    body["modules"][0]["items"].append(body["modules"][1]["items"].pop(2))
    plan = send(demo, "PUT", f"/plans/{plan['id']}", body)
    assert hints(demo, plan)["hidden"] == [key("abdominals"), key("calves")]
    # The legs come twice in a round, and with them the abdominals. The calves are with the bench.
    body = content(plan) | {"order": ["A", "B", "C", "B"]}
    plan = send(demo, "PUT", f"/plans/{plan['id']}", body)
    assert hints(demo, plan)["hidden"] == [key("calves")]


def test_a_swap_in_the_plan_leaves_the_other_hints_hidden(demo: TestClient) -> None:
    """ "Change in the plan" makes a version of the plan as the form does."""
    plan = from_text(demo, THREE_DAYS)
    hide(demo, plan, [key("calves")])
    proposal = save(demo, "A")
    other = proposal["items"][0]["substitutes"][0]["group"]["exercise_id"]
    swap(demo, proposal, 0, other, scope="plan")
    found = hints(demo, plan)
    assert found["revision"] == 2 and found["hidden"] == [key("calves")]


def test_neither_training_nor_the_library_brings_a_hint_back(demo: TestClient) -> None:
    """Which exercise a muscle gets, and what muscles an exercise has, is no change of the plan."""
    plan = from_text(demo, THREE_DAYS)
    hide(demo, plan, [key("hamstrings"), key("calves")])
    found = get(demo, "/exercises", q="Barbell Romanian Deadlift")[0]
    muscles = [
        {"muscle": slug, "role": "primary", "weight": 0.5} for slug in ("hamstrings", "calves")
    ]
    send(demo, "PUT", f"/exercises/{found['id']}/muscles", {"muscles": muscles})
    assert hints(demo, plan)["hidden"] == [key("hamstrings"), key("calves")]
    body = with_line(plan, BENCH, sets=5)
    send(demo, "PUT", f"/plans/{plan['id']}", body)
    assert hints(demo, plan)["hidden"] == [key("hamstrings"), key("calves")]


def test_a_hidden_swap_comes_back_only_with_its_exercise(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench, dumbbell = exercises[BENCH], exercises[DUMBBELL]
    log(client, 0, bench, (80, 6))
    plan = one_module(client, line(bench, 3, "5-8"))
    for day in (3, 6, 9):
        log(client, day, dumbbell, (30, 8))
    mine = {"muscle": None, "module": "A", "exercise_id": bench}
    hide(client, plan, [mine])
    saved_with(client, plan, line(bench, 4, "6-10"), line(exercises[ROW], 3))
    assert hints(client, plan)["hidden"] == [mine]
    # Out of the plan and in again is a change about it.
    saved_with(client, plan, line(exercises[ROW], 3))
    assert hints(client, plan)["hidden"] == []
    saved_with(client, plan, line(bench, 3, "5-8"))
    assert about(hints(client, plan)) == [BENCH]


def test_a_hidden_hint_makes_room_and_all_can_come_back(demo: TestClient) -> None:
    plan = from_text(demo, PUSH)
    before = hints(demo, plan)
    left = hide(demo, plan, [before["hints"][0]["key"]])
    assert len(left["hints"]) == 3
    assert about(left)[:2] == about(before)[1:]
    assert hide(demo, plan, []) == before
    # What the hints say can change with the exercise that a muscle gets. The key does not.
    answer = hide(demo, plan, [key("forearms")])
    assert (answer["hidden"], answer["hidden_now"]) == ([key("forearms")], 0)


def test_a_key_is_a_muscle_or_an_exercise_of_a_module(demo: TestClient) -> None:
    plan = from_text(demo, PUSH)
    for wrong in (
        {},
        {"muscle": "wings"},
        {"module": "A"},
        {"exercise_id": str(uuid4())},
        {"muscle": "calves", "module": "A"},
    ):
        hide(demo, plan, [wrong], code=422)


def test_a_merge_keeps_a_hint_hidden(client: TestClient, exercises: dict[str, str]) -> None:
    own = send(client, "POST", "/exercises", {"canonical_name": "Synthetic press"})
    bench = exercises[BENCH]
    log(client, 0, bench, (80, 6))
    plan = one_module(client, line(own["id"], 3, "5-8"), line(exercises[ROW], 3))
    hide(client, plan, [{"module": "A", "exercise_id": own["id"]}])
    send(client, "POST", f"/exercises/{own['id']}/merge", {"target_id": bench})
    for day in (3, 6, 9):
        log(client, day, exercises[DUMBBELL], (30, 8))
    found = hints(client, plan)
    assert BENCH not in about(found)
    assert found["hidden"] == [{"muscle": None, "module": "A", "exercise_id": bench}]
    assert BENCH in about(hide(client, plan, []))


def test_another_owner_neither_sees_nor_hides_the_hints(
    client: TestClient, other_client: TestClient, exercises: dict[str, str]
) -> None:
    plan = one_module(client, line(exercises[BENCH], 5), line(exercises[ROW], 5))
    send(other_client, "GET", f"/plans/{plan['id']}/hints", None, 404)
    hide(other_client, plan, [], code=404)
    send(client, "GET", f"/plans/{uuid4()}/hints", None, 404)


def test_a_hint_changes_nothing(demo: TestClient) -> None:
    """Neither the plan nor its workouts, whether the hints are shown, hidden or read."""
    plan = from_text(demo, THREE_DAYS)
    day = {"as_of": DAY.isoformat()}

    def answers() -> list:
        paths = (f"/plans/{plan['id']}", "/planning/next-workout", "/plans/progress")
        return [get(demo, path, **(day if "next" in path else {})) for path in paths]

    before = answers()
    found = hints(demo, plan)
    hide(demo, plan, [hint["key"] for hint in found["hints"]])
    assert answers() == before


# While the plan is put together.


def draft_of(plan: dict, **changes: object) -> dict:
    """What the form asks with: no loads and no ranges."""
    modules = [
        {
            "label": module["label"],
            "items": [{k: item[k] for k in ("exercise_id", "muscle", "sets")} for item in items],
        }
        for module in plan["modules"]
        if (items := module["items"])
    ]
    return {"order": plan["order"], "modules": modules} | changes


def preview(client: TestClient, body: dict, code: int = 0) -> dict:
    return send(client, "POST", f"/plans/hints?as_of={DAY.isoformat()}", body, code)


@pytest.mark.parametrize("text", [THREE_DAYS, FULL, PUSH, THREE_DAYS.replace("A, B, C", "A, C, B")])
def test_the_form_shows_the_hints_that_the_saved_plan_will_have(
    demo: TestClient, text: str
) -> None:
    read = send(demo, "POST", "/plans/parse", {"text": text})
    before = get(demo, "/plans")
    found = preview(demo, draft_of(read))
    assert found["hints"]
    # Nothing was stored for it.
    assert get(demo, "/plans") == before
    # The hints keep nothing from being saved, and they stay the same.
    assert hints(demo, from_text(demo, text)) == found


def test_the_hints_go_along_with_the_lines_of_the_form(demo: TestClient) -> None:
    read = send(demo, "POST", "/plans/parse", {"text": FULL})
    assert about(preview(demo, draft_of(read))) == ["abdominals", "calves"]
    more = draft_of(read)
    more["modules"][1]["items"].append(line(muscle="calves"))
    assert about(preview(demo, more)) == ["abdominals"]
    # A single line is too little to compare a share with.
    more = {"order": ["A"], "modules": [{"label": "A", "items": [line(muscle="calves")]}]}
    assert about(preview(demo, more)) == []


def test_a_change_of_a_saved_plan_is_judged_with_its_workouts(
    client: TestClient, exercises: dict[str, str]
) -> None:
    bench, dumbbell = exercises[BENCH], exercises[DUMBBELL]
    log(client, 0, bench, (80, 6))
    plan = one_module(client, line(bench, 3, "5-8"))
    for day in (3, 6, 9):
        log(client, day, dumbbell, (30, 8))
    more = {
        "order": ["A"],
        "modules": [{"label": "A", "items": [line(bench, 4), line(muscle="back")]}],
    }
    # Without the plan nobody knows of the swaps.
    assert BENCH not in about(preview(client, more))
    found = preview(client, more | {"plan_id": plan["id"]})
    assert BENCH in about(found) and found["revision"] == 2
    changed = saved_with(client, plan, line(bench, 4), line(muscle="back"))
    assert hints(client, changed) == found
    replaced = {"order": ["A"], "modules": [{"label": "A", "items": [line(dumbbell, 4)]}]}
    assert preview(client, replaced | {"plan_id": plan["id"]})["hints"] == []


def test_what_is_hidden_in_the_form_stays_hidden_in_the_saved_plan(demo: TestClient) -> None:
    read = send(demo, "POST", "/plans/parse", {"text": PUSH})
    before = preview(demo, draft_of(read))
    first, second = ({k: hint[k] for k in ("key", "subject")} for hint in before["hints"][:2])
    found = preview(demo, draft_of(read, hidden=[first]))
    assert first["key"] not in [hint["key"] for hint in found["hints"]] and found["hidden_now"] == 1

    body = {k: v for k, v in content(from_text(demo, PUSH)).items() if k != "revision"}
    plan = send(demo, "POST", "/plans", body | {"hidden_hints": [first]})
    assert hints(demo, plan) == found

    # A changed plan keeps what was hidden before and in the form.
    body = content(plan)
    body["modules"][0]["items"][0]["sets"] = 5
    draft = draft_of(plan, plan_id=plan["id"], hidden=[second], modules=body["modules"])
    seen = preview(demo, draft)
    changed = send(demo, "PUT", f"/plans/{plan['id']}", body | {"hidden_hints": [second]})
    assert changed["revision"] == 2 and hints(demo, plan) == seen
    assert seen["hidden"] == [first["key"], second["key"]]
    # The same plan under another name keeps them too.
    body = content(changed) | {"name": "Other", "hidden_hints": []}
    assert send(demo, "PUT", f"/plans/{plan['id']}", body)["revision"] == 2
    assert hints(demo, plan)["hidden"] == seen["hidden"]


def test_a_hint_hidden_in_the_form_comes_back_with_a_change_about_it(demo: TestClient) -> None:
    read = send(demo, "POST", "/plans/parse", {"text": THREE_DAYS})
    found = preview(demo, draft_of(read))
    hidden = [
        {"key": hint["key"], "subject": hint["subject"]}
        for hint in found["hints"]
        if hint["muscle"] in ("calves", "abdominals")
    ]
    label, index = "B", 2
    changed = draft_of(read, hidden=hidden)
    [module] = [item for item in changed["modules"] if item["label"] == label]
    assert module["items"][index]["muscle"] == "calves"
    module["items"][index] = module["items"][index] | {"sets": 2}
    seen = preview(demo, changed)
    assert seen["hidden"] == [key("abdominals")] and "calves" in about(seen)
    # It is saved as it was seen, without the entry that no longer holds.
    body = {"name": "Changed", "order": changed["order"], "modules": changed["modules"]}
    plan = send(demo, "POST", "/plans", body | {"hidden_hints": hidden})
    assert hints(demo, plan) == seen


def test_shown_again_in_the_form_is_saved_only_with_the_plan(demo: TestClient) -> None:
    plan = from_text(demo, THREE_DAYS)
    hide(demo, plan, [key("calves")])
    body = with_line(plan, BENCH, sets=5)
    draft = draft_of(body, plan_id=plan["id"])
    assert "calves" not in about(preview(demo, draft))
    seen = preview(demo, draft | {"keep_hidden": False})
    assert "calves" in about(seen) and seen["hidden"] == []
    # The saved plan is as it was until the form is saved.
    assert hints(demo, plan)["hidden"] == [key("calves")]
    send(demo, "PUT", f"/plans/{plan['id']}", body | {"keep_hidden": False})
    assert hints(demo, plan) == seen


def test_a_draft_names_only_what_the_owner_has(
    client: TestClient, other_client: TestClient, exercises: dict[str, str]
) -> None:
    plan = one_module(client, line(exercises[BENCH], 5), line(exercises[ROW], 5))
    body = draft_of(plan, plan_id=plan["id"])
    assert preview(client, body)["revision"] == 2
    preview(other_client, body, 404)
    preview(client, body | {"plan_id": str(uuid4())}, 404)
    unknown = [{"label": "A", "items": [line(str(uuid4()))]}]
    preview(client, {"order": ["A"], "modules": unknown}, 404)
