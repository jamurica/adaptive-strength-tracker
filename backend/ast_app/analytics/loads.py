"""Available loads, the minimum step and rounding for progression targets (``ast-progression-v6``).

Loads are values in the recorded convention: total, per hand, per side, added kg or assistance kg.
Candidates come from the device's explicit list, else its increment (a grid of multiples), else
a default for the equipment type: a 2.5 kg grid, or a ladder for dumbbells and kettlebells. Loads
recorded in the group's history join a default grid or ladder, but never an explicit list.

A change of load is always at least the minimum step of the equipment type, so a history load just
above the working load cannot give a smaller increase (user decision, 2026-12-21). For assistance,
less is harder: every direction is mirrored. Added load and assistance end at 0: a step that would
pass 0 stops there, so +1 kg can be cut to 0 and 1 kg of assistance can progress to none.

One step may be smaller (v6, DECISIONS 117): a load easier than the whole list of a device goes to the
easiest load of the list, also when that is less than one minimum step away.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
from enum import StrEnum

from ast_app.analytics.model import ProgressionConfig
from ast_app.domain import EquipmentType, LoadingConvention

# Loads are recorded with at most three decimals, so two that differ do so by at least this much.
SMALLEST_DIFFERENCE = Decimal("0.001")


class LoadSource(StrEnum):
    DEVICE_LIST = "device_list"
    DEVICE_INCREMENT = "device_increment"
    DEFAULT_GRID = "default_grid"
    DEFAULT_LADDER = "default_ladder"


@dataclass(frozen=True, slots=True, kw_only=True)
class DeviceProfile:
    """The settings of a registered device that matter for load selection."""

    equipment_type: EquipmentType
    load_increment_kg: Decimal | None = None
    available_loads_kg: tuple[Decimal, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class LoadScale:
    """The loads a group can use, with the minimum step between a load and the next target.

    ``step_kg`` describes a grid of its multiples. ``loads_kg`` lists explicit candidates: the
    device list, a ladder, and history loads added to a default grid or ladder.
    """

    source: LoadSource
    equipment_type: EquipmentType
    step_kg: Decimal | None
    loads_kg: tuple[Decimal, ...]
    history_kg: tuple[Decimal, ...]
    # Assistance and added load may be zero: no assistance, or no added weight.
    allow_zero: bool
    # Assistance: a lower value is the harder load.
    inverted: bool

    def _grid_at_most(self, value: Decimal) -> Decimal | None:
        if self.step_kg is None:
            return None
        result = (value / self.step_kg).to_integral_value(rounding=ROUND_FLOOR) * self.step_kg
        return result if self._valid(result) else None

    def _grid_at_least(self, value: Decimal) -> Decimal | None:
        if self.step_kg is None:
            return None
        result = (value / self.step_kg).to_integral_value(rounding=ROUND_CEILING) * self.step_kg
        if not self._valid(result):
            result = Decimal(0) if self.allow_zero else self.step_kg
        return result

    def _valid(self, value: Decimal) -> bool:
        return value > 0 or (self.allow_zero and value == 0)

    def at_most(self, value: Decimal) -> Decimal | None:
        """The largest candidate not above value, or None."""
        found = [item for item in self.loads_kg if item <= value]
        grid = self._grid_at_most(value)
        if grid is not None:
            found.append(grid)
        return max(found) if found else None

    def at_least(self, value: Decimal) -> Decimal | None:
        """The smallest candidate not below value, or None."""
        found = [item for item in self.loads_kg if item >= value]
        grid = self._grid_at_least(value)
        if grid is not None:
            found.append(grid)
        return min(found) if found else None

    def smallest(self) -> Decimal:
        found = list(self.loads_kg)
        if self.step_kg is not None:
            found.append(Decimal(0) if self.allow_zero else self.step_kg)
        return min(found)

    def easiest_of_device(self) -> Decimal | None:
        """The easiest load of an explicit device list, None for a grid or a ladder."""
        if self.source != LoadSource.DEVICE_LIST:
            return None
        return self.loads_kg[-1] if self.inverted else self.loads_kg[0]

    def candidates_payload(self) -> dict[str, object]:
        return {
            "source": self.source.value,
            "equipment_type": self.equipment_type.value,
            "step_kg": str(self.step_kg) if self.step_kg is not None else None,
            "loads_kg": [str(item) for item in self.loads_kg],
            "history_kg": [str(item) for item in self.history_kg],
        }


def load_scale(
    *,
    convention: LoadingConvention,
    exercise_type: EquipmentType,
    device: DeviceProfile | None,
    history_kg: Iterable[Decimal],
    config: ProgressionConfig,
) -> LoadScale:
    """Candidates for one group: device list, device increment or the type's default."""
    equipment_type = device.equipment_type if device is not None else exercise_type
    allow_zero = convention in {LoadingConvention.ADDED, LoadingConvention.ASSISTANCE}
    inverted = convention == LoadingConvention.ASSISTANCE
    common = {"equipment_type": equipment_type, "allow_zero": allow_zero, "inverted": inverted}
    if device is not None and device.available_loads_kg:
        loads = tuple(sorted(set(device.available_loads_kg)))
        return LoadScale(
            source=LoadSource.DEVICE_LIST, step_kg=None, loads_kg=loads, history_kg=(), **common
        )
    history = tuple(sorted({item for item in history_kg if item > 0 or allow_zero}))
    if device is not None and device.load_increment_kg is not None:
        return LoadScale(
            source=LoadSource.DEVICE_INCREMENT,
            step_kg=device.load_increment_kg,
            loads_kg=history,
            history_kg=history,
            **common,
        )
    ladder = {
        EquipmentType.DUMBBELL: config.dumbbell_ladder_kg,
        EquipmentType.KETTLEBELL: config.kettlebell_ladder_kg,
    }.get(equipment_type)
    if ladder is not None and not allow_zero:
        return LoadScale(
            source=LoadSource.DEFAULT_LADDER,
            step_kg=None,
            loads_kg=tuple(sorted({*ladder, *history})),
            history_kg=history,
            **common,
        )
    return LoadScale(
        source=LoadSource.DEFAULT_GRID,
        step_kg=config.default_grid_step_kg,
        loads_kg=history,
        history_kg=history,
        **common,
    )


def min_step(equipment_type: EquipmentType, load_kg: Decimal, config: ProgressionConfig) -> Decimal:
    """The smallest change of load for this equipment type at this load (user decision)."""
    if equipment_type == EquipmentType.BARBELL:
        return config.barbell_min_step_kg
    if equipment_type == EquipmentType.DUMBBELL:
        if load_kg <= config.dumbbell_light_up_to_kg:
            return config.dumbbell_light_min_step_kg
        return config.dumbbell_heavy_min_step_kg
    return config.other_min_step_kg


@dataclass(frozen=True, slots=True)
class LoadChoice:
    """A chosen load and why it differs from the requested value, if it does."""

    load_kg: Decimal | None
    # "below_smallest_available": nothing lighter existed; "no_heavier_load" or "no_lighter_load":
    # no candidate in that direction at least one minimum step away.
    note: str | None = None


def harder(scale: LoadScale, load_kg: Decimal, step: Decimal) -> LoadChoice:
    """The easiest candidate at least one minimum step harder than the load.

    From a load easier than the whole list of a device it is the easiest one there, however close.
    """
    easiest = scale.easiest_of_device()
    if easiest is not None and is_harder(scale, easiest, load_kg):
        return LoadChoice(easiest)
    if scale.inverted:
        found = scale.at_most(max(load_kg - step, Decimal(0))) if load_kg > 0 else None
    else:
        found = scale.at_least(load_kg + step)
    return LoadChoice(found, None if found is not None else "no_heavier_load")


def easier(scale: LoadScale, load_kg: Decimal, wanted_kg: Decimal, step: Decimal) -> LoadChoice:
    """The hardest candidate not harder than wanted and at least one minimum step easier."""
    if scale.inverted:
        found = scale.at_least(max(wanted_kg, load_kg + step))
    else:
        limit = min(wanted_kg, load_kg - step)
        if scale.allow_zero and limit < 0 < load_kg:
            # Added load ends at 0, which is always lighter than any added kilograms.
            limit = Decimal(0)
        found = scale.at_most(limit)
    return LoadChoice(found, None if found is not None else "no_lighter_load")


def one_step_easier(scale: LoadScale, load_kg: Decimal, step: Decimal) -> LoadChoice:
    """The hardest candidate at least one minimum step easier, else any easier one there is."""
    choice = easier(scale, load_kg, load_kg, step)
    if choice.load_kg is not None:
        return choice
    if scale.inverted:
        found = scale.at_least(load_kg + SMALLEST_DIFFERENCE)
    else:
        found = scale.at_most(load_kg - SMALLEST_DIFFERENCE)
    return choice if found is None else LoadChoice(found)


def at_or_easier(scale: LoadScale, wanted_kg: Decimal) -> LoadChoice:
    """The hardest candidate not harder than wanted (recalibration), or the easiest candidate."""
    found = scale.at_least(wanted_kg) if scale.inverted else scale.at_most(wanted_kg)
    if found is not None:
        return LoadChoice(found)
    if scale.inverted:
        # No assistance large enough: nothing easier exists.
        return LoadChoice(None, "no_lighter_load")
    return LoadChoice(scale.smallest(), "below_smallest_available")


def is_harder(scale: LoadScale, first: Decimal, second: Decimal) -> bool:
    """Whether the first load is harder than the second."""
    return first < second if scale.inverted else first > second
