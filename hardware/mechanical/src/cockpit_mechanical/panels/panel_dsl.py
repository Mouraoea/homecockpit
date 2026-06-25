"""Panel list DSL parsing and stack resolution."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cockpit_mechanical.panels.constants import SideName, SlotKind
from cockpit_mechanical.panels.exceptions import PanelHeightBudgetExceeded
from cockpit_mechanical.yaml_registry import load_panel_definition


@dataclass(frozen=True)
class PanelSlot:
    kind: SlotKind
    panel_id: str | None = None
    height: int | None = None


def parse_panel_slot(raw: Any, *, side: SideName) -> PanelSlot:
    if isinstance(raw, str):
        if raw in ("none", "blank"):
            return PanelSlot(kind=raw)
        return PanelSlot(kind="panel", panel_id=raw)

    if isinstance(raw, dict):
        if len(raw) != 1:
            raise ValueError(
                f"Side '{side}': panel entry must be a string or single-key mapping, got {raw!r}"
            )
        key, value = next(iter(raw.items()))
        key = str(key)
        if key in ("none", "blank"):
            return PanelSlot(kind=key, height=int(value))
        if value is not None:
            raise ValueError(
                f"Side '{side}': panel '{key}' does not accept an inline height "
                f"(define height in {key}.yaml)"
            )
        return PanelSlot(kind="panel", panel_id=key)

    raise ValueError(
        f"Side '{side}': panel entry must be a string or mapping, got {type(raw).__name__}"
    )


def _parse_panel_list(panel_list: list[Any], *, side: SideName) -> list[PanelSlot]:
    return [parse_panel_slot(entry, side=side) for entry in panel_list]


def _is_separator_slot(slot: PanelSlot) -> bool:
    return slot.kind in ("none", "blank") and slot.height is None


def _is_trailing_fill_slot(slot: PanelSlot, index: int, total: int) -> bool:
    return slot.height is None and slot.kind in ("none", "blank") and index == total - 1


def _panel_height(definition: dict[str, Any]) -> int:
    if "height" in definition:
        return int(definition["height"])
    segment = definition.get("segment") or {}
    if "span_v" in segment:
        return int(segment["span_v"])
    raise ValueError(
        f"Panel '{definition.get('id')}' must define 'height' or 'segment.span_v'"
    )


def _panel_entry_height(entry: str, panels_dir: Path) -> int:
    definition = load_panel_definition(entry, panels_dir)
    seg_span_v = _panel_height(definition)
    if seg_span_v <= 0:
        raise ValueError(f"Panel '{entry}' height must be > 0, got {seg_span_v}")
    return seg_span_v


def _explicit_slot_height(slot: PanelSlot, panels_dir: Path) -> int:
    if slot.height is not None:
        return slot.height
    if slot.kind == "panel":
        return _panel_entry_height(slot.panel_id, panels_dir)
    return 0


def _append_segment(
    segments: list[dict[str, Any]],
    *,
    panel: str,
    seg_span_v: int,
    v_offset_units: int,
) -> None:
    segments.append(
        {
            "panel": panel,
            "seg_span_v": seg_span_v,
            "v_offset_units": v_offset_units,
        }
    )


def _validate_height_budget(*, side: SideName, full_span_v: int, consumed: int) -> None:
    if consumed > full_span_v:
        raise PanelHeightBudgetExceeded(
            f"Side '{side}': total plate heights ({consumed}u) exceed "
            f"side span ({full_span_v}u)"
        )


def _validate_sequential_budget(
    slots: list[PanelSlot],
    *,
    side: SideName,
    full_span_v: int,
    panels_dir: Path,
) -> None:
    explicit = 0
    for index, slot in enumerate(slots):
        if _is_trailing_fill_slot(slot, index, len(slots)):
            continue
        explicit += _explicit_slot_height(slot, panels_dir)
    _validate_height_budget(side=side, full_span_v=full_span_v, consumed=explicit)


def _validate_split_budget(
    low_slots: list[PanelSlot],
    high_slots: list[PanelSlot],
    *,
    side: SideName,
    full_span_v: int,
    panels_dir: Path,
) -> None:
    low_total = sum(_explicit_slot_height(slot, panels_dir) for slot in low_slots)
    high_total = sum(_explicit_slot_height(slot, panels_dir) for slot in high_slots)
    _validate_height_budget(
        side=side,
        full_span_v=full_span_v,
        consumed=low_total + high_total,
    )


def _advance_low_slots(
    slots: list[PanelSlot],
    *,
    side: SideName,
    full_span_v: int,
    panels_dir: Path,
    segments: list[dict[str, Any]],
    start_offset: int,
) -> int:
    offset = start_offset
    for slot in slots:
        if slot.kind == "none":
            if slot.height is None:
                raise ValueError(
                    f"Side '{side}': bare 'none' is only allowed as a middle separator "
                    "or trailing fill (use 'none: <units>' for a sized gap)"
                )
            _validate_height_budget(
                side=side,
                full_span_v=full_span_v,
                consumed=offset + slot.height,
            )
            offset += slot.height
            continue

        if slot.kind == "blank":
            if slot.height is None:
                raise ValueError(
                    f"Side '{side}': bare 'blank' is only allowed as a middle separator "
                    "or trailing fill (use 'blank: <units>' for a sized segment)"
                )
            _validate_height_budget(
                side=side,
                full_span_v=full_span_v,
                consumed=offset + slot.height,
            )
            _append_segment(
                segments,
                panel="blank",
                seg_span_v=slot.height,
                v_offset_units=offset,
            )
            offset += slot.height
            continue

        height = _panel_entry_height(slot.panel_id, panels_dir)
        _validate_height_budget(
            side=side,
            full_span_v=full_span_v,
            consumed=offset + height,
        )
        _append_segment(
            segments,
            panel=slot.panel_id,
            seg_span_v=height,
            v_offset_units=offset,
        )
        offset += height

    return offset


def _advance_high_slots(
    slots: list[PanelSlot],
    *,
    side: SideName,
    full_span_v: int,
    panels_dir: Path,
    segments: list[dict[str, Any]],
) -> int:
    offset = full_span_v
    for slot in slots:
        if slot.kind == "none":
            if slot.height is None:
                raise ValueError(
                    f"Side '{side}': bare 'none' is only allowed as a middle separator "
                    "or trailing fill (use 'none: <units>' for a sized gap)"
                )
            offset -= slot.height
            if offset < 0:
                _validate_height_budget(
                    side=side,
                    full_span_v=full_span_v,
                    consumed=full_span_v + (-offset),
                )
            continue

        if slot.kind == "blank":
            if slot.height is None:
                raise ValueError(
                    f"Side '{side}': bare 'blank' is only allowed as a middle separator "
                    "or trailing fill (use 'blank: <units>' for a sized segment)"
                )
            offset -= slot.height
            if offset < 0:
                _validate_height_budget(
                    side=side,
                    full_span_v=full_span_v,
                    consumed=full_span_v + (-offset),
                )
            _append_segment(
                segments,
                panel="blank",
                seg_span_v=slot.height,
                v_offset_units=offset,
            )
            continue

        height = _panel_entry_height(slot.panel_id, panels_dir)
        offset -= height
        if offset < 0:
            _validate_height_budget(
                side=side,
                full_span_v=full_span_v,
                consumed=full_span_v + (-offset),
            )
        _append_segment(
            segments,
            panel=slot.panel_id,
            seg_span_v=height,
            v_offset_units=offset,
        )

    return offset


def _is_split_layout(slots: list[PanelSlot]) -> bool:
    for index, slot in enumerate(slots):
        if _is_separator_slot(slot) and index < len(slots) - 1:
            return True
    return False


def _resolve_split_panel_stack(
    slots: list[PanelSlot],
    *,
    side: SideName,
    full_span_v: int,
    panels_dir: Path,
) -> list[dict[str, Any]]:
    separator_index = next(
        index for index, slot in enumerate(slots) if _is_separator_slot(slot)
    )
    low_slots = slots[:separator_index]
    separator = slots[separator_index]
    high_slots = slots[separator_index + 1 :]

    _validate_split_budget(
        low_slots,
        high_slots,
        side=side,
        full_span_v=full_span_v,
        panels_dir=panels_dir,
    )

    segments: list[dict[str, Any]] = []
    low_end = _advance_low_slots(
        low_slots,
        side=side,
        full_span_v=full_span_v,
        panels_dir=panels_dir,
        segments=segments,
        start_offset=0,
    )
    high_start = _advance_high_slots(
        high_slots,
        side=side,
        full_span_v=full_span_v,
        panels_dir=panels_dir,
        segments=segments,
    )

    if low_end > high_start:
        raise ValueError(
            f"Side '{side}': low panels ({low_end}u) overlap high panels "
            f"(from {high_start}u)"
        )

    gap = high_start - low_end
    if gap > 0:
        if separator.kind == "blank":
            _append_segment(
                segments,
                panel="blank",
                seg_span_v=gap,
                v_offset_units=low_end,
            )
        elif separator.kind != "none":
            raise ValueError(f"Side '{side}': unknown separator '{separator.kind}'")

    segments.sort(key=lambda seg: seg["v_offset_units"])
    return segments


def _resolve_sequential_panel_stack(
    slots: list[PanelSlot],
    *,
    side: SideName,
    full_span_v: int,
    panels_dir: Path,
) -> list[dict[str, Any]]:
    _validate_sequential_budget(
        slots,
        side=side,
        full_span_v=full_span_v,
        panels_dir=panels_dir,
    )

    segments: list[dict[str, Any]] = []
    work_slots = (
        slots[:-1]
        if slots and _is_trailing_fill_slot(slots[-1], len(slots) - 1, len(slots))
        else slots
    )
    offset = _advance_low_slots(
        work_slots,
        side=side,
        full_span_v=full_span_v,
        panels_dir=panels_dir,
        segments=segments,
        start_offset=0,
    )

    if slots and _is_trailing_fill_slot(slots[-1], len(slots) - 1, len(slots)):
        trailing = slots[-1]
        if trailing.kind == "blank":
            if offset >= full_span_v:
                raise ValueError(f"Side '{side}': 'blank' requested but side is already filled")
            _append_segment(
                segments,
                panel="blank",
                seg_span_v=full_span_v - offset,
                v_offset_units=offset,
            )
        return segments

    if offset != full_span_v:
        raise ValueError(
            f"Side '{side}': panels cover {offset}u of {full_span_v}u "
            "(add 'blank' to fill remainder or 'none' to leave open)"
        )

    return segments


def resolve_panel_stack(
    panel_list: list[Any],
    *,
    side: SideName,
    span_u: int,
    full_span_v: int,
    panels_dir: Path,
) -> list[dict[str, Any]]:
    del span_u
    if not panel_list:
        raise ValueError(f"Side '{side}' panel list is empty")

    slots = _parse_panel_list(panel_list, side=side)

    if _is_split_layout(slots):
        return _resolve_split_panel_stack(
            slots,
            side=side,
            full_span_v=full_span_v,
            panels_dir=panels_dir,
        )

    return _resolve_sequential_panel_stack(
        slots,
        side=side,
        full_span_v=full_span_v,
        panels_dir=panels_dir,
    )
