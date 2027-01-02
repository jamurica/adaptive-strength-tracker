"""The parts of the suite together are the whole suite, here and in CI."""

import argparse
import re
from pathlib import Path

import pytest
from parts import SECONDS, part_of, split

ROOT = Path(__file__).resolve().parents[1]
FILES = {path.name for path in (ROOT / "tests").glob("test_*.py")}


@pytest.mark.parametrize("parts", [1, 2, 3, 4, 7])
def test_every_file_is_in_exactly_one_part(parts: int) -> None:
    found = split(FILES, parts)
    assert len(found) == parts
    assert sorted(name for part in found for name in part) == sorted(FILES)


def test_the_times_name_files_that_exist() -> None:
    assert SECONDS.keys() <= FILES


@pytest.mark.parametrize("text", ["0/3", "4/3", "1", "/3", "a/b", "1/3/3", "-1/3"])
def test_a_wrong_part_is_refused(text: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        part_of(text)


def test_ci_runs_every_part_of_the_suite_and_every_browser() -> None:
    text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    [(numbers, of)] = re.findall(
        r"part: \[([\d, ]+)\].*?pytest --part \$\{\{ matrix\.part \}\}/(\d+)", text, re.DOTALL
    )
    assert [int(number) for number in numbers.split(",")] == list(range(1, int(of) + 1))
    config = (ROOT / "frontend" / "playwright.config.ts").read_text(encoding="utf-8")
    projects = set(re.findall(r"\{ name: '(\w+)'", config))
    [browsers] = re.findall(r"project: \[([\w, ]+)\]", text)
    in_ci = {*browsers.split(", "), *re.findall(r"--project=(\w+)", text)}
    assert in_ci == projects
    # The result of the whole waits for each of its jobs.
    jobs = set(re.findall(r"^  (\w+):$", text.partition("\njobs:\n")[2], re.MULTILINE))
    [needed, before_publishing] = re.findall(r"needs: \[([\w, ]+)\]", text)
    assert {*needed.split(", "), "verify", "iphone", "publish"} == jobs
    # The online demo is published only from main, after everything, and only that job may do it.
    assert before_publishing == "verify, iphone"
    every_job, _, publish = text.partition("\n  publish:\n")
    assert "github.event_name == 'push' && github.ref == 'refs/heads/main'" in publish
    assert re.findall(r"^ +(\S+: write)$", publish, re.MULTILINE) == [
        "pages: write",
        "id-token: write",
    ]
    assert ": write" not in every_job


def test_the_online_demo_is_tested_in_every_browser() -> None:
    config = (ROOT / "frontend" / "playwright.config.ts").read_text(encoding="utf-8")
    demo = (ROOT / "frontend" / "playwright.demo.config.ts").read_text(encoding="utf-8")
    projects = r"\{ name: '(\w+)'"
    assert {"record", *re.findall(projects, config)} == set(re.findall(projects, demo))
