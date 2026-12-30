"""The charts of openpowerlifting.md, drawn from results.json alone."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, QUIET, GRID, SURFACE = "#191919", "#666666", "#e3e3e3", "#ffffff"
NAMES = {
    "no_change": "No change",
    "last_pace": "Last pace",
    "mean_pace": "Mean pace",
    "blend": "Blend",
    "trees": "Machine learning",
}
MONTHS = {"3": "3 months", "6": "6 months", "12": "12 months"}
STYLE = {
    "font.size": 10,
    "font.family": "DejaVu Sans",
    "text.color": INK,
    "axes.labelcolor": QUIET,
    "axes.edgecolor": GRID,
    "axes.titlesize": 10.5,
    "axes.titlelocation": "left",
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "xtick.color": QUIET,
    "ytick.color": INK,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "figure.constrained_layout.use": True,
}


def _dots(axis, values, ranges, places, color=BLUE, label=None, size=7.5) -> None:
    """Points with their 95% interval, each with a ring in the colour of the surface."""
    for place, (low, high) in zip(places, ranges, strict=True):
        axis.plot([low, high], [place, place], color=color, lw=2, solid_capstyle="round", zorder=3)
    axis.plot(
        values, places, "o", ms=size, color=color, mec=SURFACE, mew=1.4, zorder=4, label=label
    )


def _rows(axis, labels, places=None) -> None:
    places = range(len(labels)) if places is None else places
    axis.set_yticks(list(places), labels)
    axis.grid(axis="y", visible=False)
    axis.invert_yaxis()


def _line(axis, at: float, text: str, top: float = 1.0, side: str = "left") -> None:
    axis.axvline(at, color=QUIET, lw=1.5, ls=(0, (4, 2.7)), zorder=2)
    axis.annotate(
        text, (at, top), xycoords=("data", "axes fraction"), xytext=(4 if side == "left" else -4, 2),
        textcoords="offset points", ha=side, va="bottom", color=QUIET, fontsize=8.5,
    )  # fmt: skip


def _save(figure, folder: Path, name: str, title: str) -> None:
    figure.suptitle(title, x=0.01, ha="left", fontsize=12.5, fontweight="bold")
    figure.savefig(folder / f"{name}.png", dpi=150, metadata={"Software": None})
    plt.close(figure)


def pace(results: dict, folder: Path) -> None:
    found = results["test"]["question_1"]
    parts = [
        ("experience", "Years since the first meet"),
        ("age", "Age"),
        ("level", "Level at the meet before"),
        ("sex", "Sex"),
    ]
    sizes = [len(found["together"][name]) for name, _ in parts]
    figure, axes = plt.subplots(
        2, 2, figsize=(9, 5.6), sharex=True, height_ratios=[max(sizes[:2]), max(sizes[2:])]
    )
    for axis, (name, title) in zip(axes.flat, parts, strict=True):
        bands = found["alone"][name]
        _dots(
            axis,
            [item["pace"] for item in bands],
            [item["pace_95"] for item in bands],
            range(len(bands)),
        )
        _rows(axis, [item["band"] for item in bands])
        axis.axvline(0, color=QUIET, lw=1)
        axis.set_title(title)
        for at, item in enumerate(bands):
            axis.annotate(
                f"{item['pace']:+.1f}", (item["pace_95"][1], at), xytext=(7, 0),
                textcoords="offset points", va="center", fontsize=9, color=INK,
            )  # fmt: skip
        axis.margins(x=0.12, y=0.12)
    for axis in axes[1]:
        axis.set_xlabel("Change of the total within the person, % a year")
    _save(figure, folder, "pace", "Strength rises fastest in the first years")


def errors(results: dict, folder: Path) -> None:
    found = results["test"]["question_2"]
    figure, axes = plt.subplots(1, 3, figsize=(9, 2.9), sharey=True, sharex=True)
    for axis, (key, title) in zip(axes, MONTHS.items(), strict=True):
        models = found[key]["models"]
        for at, name in enumerate(NAMES):
            _dots(
                axis,
                [models[name]["error"]],
                [models[name]["error_95"]],
                [at],
                QUIET if name == "no_change" else BLUE,
            )
            axis.annotate(
                f"{models[name]['error']:.1f}", (models[name]["error_95"][1], at), xytext=(7, 0),
                textcoords="offset points", va="center", fontsize=9, color=INK,
            )  # fmt: skip
        _line(axis, 0.9 * models["no_change"]["error"], "10% better", 0.0, "right")
        axis.set_title(title)
        axis.margins(x=0.15, y=0.12)
        axis.set_xlabel("Mean error, %")
    _rows(axes[0], list(NAMES.values()))
    for axis in axes[1:]:
        axis.grid(axis="y", visible=False)
    _save(figure, folder, "errors", results_title(found))


def results_title(found: dict) -> str:
    best = {
        name: [key for key in MONTHS if found[key]["models"][name]["label"] == "better"]
        for name in ("blend", "trees", "last_pace")
    }
    if not any(best.values()):
        return "No forecast is 10% better than “no change”"
    return "How wrong each forecast is"


def regression(results: dict, folder: Path) -> None:
    found = results["test"]["question_3"]["after_the_last_pace"]
    figure, axis = plt.subplots(figsize=(9, 3.9))
    x = [item["last_pace"] for item in found]
    ends = [min(x), max(x)]
    axis.plot(ends, ends, color=QUIET, lw=1.5, ls=(0, (4, 2.7)), zorder=2)
    axis.annotate(
        "if the last pace went on", (ends[1] * 0.62, ends[1] * 0.62), xytext=(-8, 6),
        textcoords="offset points", ha="right", color=QUIET, fontsize=9,
    )  # fmt: skip
    axis.axhline(0, color=QUIET, lw=1)
    for item in found:
        low, high = item["next_pace_95"]
        axis.plot([item["last_pace"]] * 2, [low, high], color=BLUE, lw=2, zorder=3)
    axis.plot(
        x, [item["next_pace"] for item in found], "o-", color=BLUE, lw=2, ms=8, mec=SURFACE,
        mew=1.4, zorder=4,
    )  # fmt: skip
    axis.annotate(
        "what followed", (x[-1], found[-1]["next_pace"]), xytext=(0, 10),
        textcoords="offset points", ha="right", color=INK, fontsize=9,
    )  # fmt: skip
    axis.set_xlabel("Last pace of the person (line through the last two years), % a year")
    axis.set_ylabel("Pace until the next meet, % a year")
    _save(figure, folder, "regression", "A fast last pace mostly does not go on")


def groups(results: dict, folder: Path) -> None:
    found = results["test"]["question_3"]["groups"]
    names = list(found)
    figure, axes = plt.subplots(1, 3, figsize=(9, 7.2), sharey=True, sharex=True)
    for axis, (key, title) in zip(axes, MONTHS.items(), strict=True):
        for at, name in enumerate(names):
            item = found[name].get(key)
            if item is None:
                continue
            worst = min(("skill", "skill_over_median_3"), key=lambda one: item[one])
            low, high = (100 * value for value in item[worst + "_95"])
            _dots(axis, [100 * item[worst]], [(low, high)], [at], size=6.5)
        axis.axvline(0, color=QUIET, lw=1)
        _line(axis, 10, "limit 10%", 1.0)
        axis.set_title(title, pad=16)
        axis.set_xlim(-95, 32)
        axis.set_xlabel("Error saved, %")
        axis.grid(axis="y", visible=False)
    _rows(axes[0], names)
    _save(figure, folder, "groups", "Last pace against the better of the two simple references")


def choices(results: dict, folder: Path) -> None:
    found = results["test"]["choices"]
    main = results["test"]["question_2"]
    names = ["Main analysis", *found]
    series = [("blend", BLUE), ("trees", ORANGE), ("last_pace", AQUA)]
    figure, axes = plt.subplots(1, 3, figsize=(9, 6.6), sharey=True, sharex=True)
    for axis, (key, title) in zip(axes, MONTHS.items(), strict=True):
        for shift, (name, color) in zip((-0.24, 0, 0.24), series, strict=True):
            places, values, ranges = [], [], []
            for at, choice in enumerate(names):
                item = (main if at == 0 else found[choice]).get(key)
                if item is None:
                    continue
                model = item["models"][name]
                places.append(at + shift)
                values.append(100 * model["skill"])
                ranges.append([100 * value for value in model["skill_95"]])
            _dots(axis, values, ranges, places, color, NAMES[name], 5.5)
        axis.axvline(0, color=QUIET, lw=1)
        _line(axis, 10, "limit 10%", 1.0)
        axis.set_title(title, pad=16)
        axis.set_xlim(-75, 32)
        axis.set_xlabel("Error saved against “no change”, %")
        axis.grid(axis="y", visible=False)
    _rows(axes[0], names)
    handles, labels = axes[0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="outside lower center", ncols=3, frameon=False)
    _save(figure, folder, "choices", "The same question with other choices")


def intervals(results: dict, folder: Path) -> None:
    found = results["test"]["question_2"]
    figure, axes = plt.subplots(2, 3, figsize=(9, 4.9), sharey=True, sharex="row")
    for column, (key, title) in enumerate(MONTHS.items()):
        models = found[key]["models"]
        for row, what in enumerate(("covered", "too_high")):
            axis = axes[row, column]
            for at, name in enumerate(NAMES):
                color = QUIET if name == "no_change" else BLUE
                _dots(axis, [models[name][what]], [models[name][what + "_95"]], [at], color)
            axis.grid(axis="y", visible=False)
            axis.margins(x=0.15, y=0.12)
        axes[0, column].set_title(title)
        axes[0, column].axvspan(77, 83, color=BLUE, alpha=0.1, lw=0)
        axes[0, column].set_xlabel("Results inside the 80% interval, %")
        axes[1, column].set_xlabel("Forecasts over 5% too high, %")
    for row in (0, 1):
        axes[row, 0].set_yticks(range(len(NAMES)), list(NAMES.values()))
    axes[0, 0].invert_yaxis()
    _save(figure, folder, "intervals", "80% intervals (the band is 77–83%) and overestimates")


def draw(results: dict, folder: Path) -> None:
    with plt.rc_context(STYLE):
        for chart in (pace, errors, regression, groups, choices, intervals):
            chart(results, folder)
