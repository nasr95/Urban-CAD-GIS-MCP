"""Is a sheet fit to print? What falls off the paper and what lies on top of something else.

Pure: the drawing's snapshot and the layout's page setup in, problems out. A *problem* spoils
the print; a *warning* is worth a look and stops nothing.
"""

from __future__ import annotations

from engineering.understand.snapshot import EntityRecord, Snapshot

__all__ = ["check_sheet", "first_words", "paper_box"]

Box = tuple[float, float, float, float]

#: Paper millimetres something may reach past an edge before it counts.
_EDGE_MM = 0.5
#: The part of the smaller text that may lie under another, after each box lost its loose border.
_TEXT_OVERLAP, _TEXT_TRIM = 0.1, 0.15
_VIEW_OVERLAP = 0.02
#: One answer names this many of each kind; ``counts`` has them all.
_SHOWN = 20


def _shared(a: Box, b: Box) -> float:
    width = min(a[2], b[2]) - max(a[0], b[0])
    height = min(a[3], b[3]) - max(a[1], b[1])
    return width * height if width > 0 and height > 0 else 0.0


def _size(box: Box) -> float:
    return (box[2] - box[0]) * (box[3] - box[1])


def _within(inner: Box, outer: Box, slack: float) -> bool:
    return (
        inner[0] >= outer[0] - slack
        and inner[1] >= outer[1] - slack
        and inner[2] <= outer[2] + slack
        and inner[3] <= outer[3] + slack
    )


def _trimmed(box: Box) -> Box:
    dx, dy = (box[2] - box[0]) * _TEXT_TRIM / 2, (box[3] - box[1]) * _TEXT_TRIM / 2
    return box[0] + dx, box[1] + dy, box[2] - dx, box[3] - dy


def _pairs(rows: list[tuple[Box, EntityRecord]]):
    """Pairs whose boxes meet, by a sweep along x."""
    rows = sorted(rows, key=lambda r: r[0][0])
    for i, a in enumerate(rows):
        for b in rows[i + 1 :]:
            if b[0][0] >= a[0][2]:
                break
            if _shared(a[0], b[0]) > 0:
                yield a, b


def _name(rec: EntityRecord) -> dict:
    row = {"handle": rec.handle, "type": rec.type, "layer": rec.layer}
    text = " ".join((rec.text or rec.block or "").split())
    return {**row, "text": text[:60]} if text else row


def paper_box(setup: dict) -> tuple[Box, Box, float] | None:
    """``(paper, printable area, paper units in a millimetre)``, or None when the plot is not the sheet itself.

    A layout's origin is the lower left corner of its printable area.
    """
    if setup.get("plot_area") != "layout" or not setup.get("size_mm"):
        return None
    try:
        plotted, drawn = (float(v) for v in str(setup.get("scale")).split(":"))
    except ValueError:  # "fit": a layout is then plotted 1:1
        plotted = drawn = 1.0
    per_mm = {"mm": 1.0, "inches": 1 / 25.4}.get(setup.get("paper_units"))
    if per_mm is None or plotted <= 0 or drawn <= 0:
        return None
    per_mm *= drawn / plotted
    (width, height), margins = setup["size_mm"], setup.get("margins_mm") or [0.0] * 4
    top, bottom, left, right = margins
    paper = (-left, -bottom, width - left, height - bottom)
    printable = (0.0, 0.0, width - left - right, height - bottom - top)
    return tuple(v * per_mm for v in paper), tuple(v * per_mm for v in printable), per_mm


def check_sheet(snap: Snapshot, setup: dict) -> dict:
    """``{layout, ready, counts, problems, warnings, not_checked}`` of one paper-space layout."""
    layout = setup["layout"]
    unseen = {
        name
        for name, row in snap.layers.items()
        if not row.get("on", True) or row.get("frozen") or row.get("plot") is False
    }
    records = [
        rec
        for rec in snap.records
        if rec.space.casefold() == layout.casefold()
        and rec.visible
        and rec.bbox
        and rec.layer not in unseen
        and not rec.paper_viewport
    ]
    problems: list[dict] = []
    warnings: list[dict] = []
    not_checked: list[str] = []

    sheet = paper_box(setup)
    if sheet is None:
        not_checked.append(
            f"the paper's edges: the plot area is {setup.get('plot_area')!r}, not the layout"
        )
    else:
        paper, printable, per_mm = sheet
        slack = _EDGE_MM * per_mm
        for rec in records:
            if _within(rec.bbox, printable, slack):
                continue
            if _within(rec.bbox, paper, slack):
                warnings.append({"problem": "in_the_printer_margin", **_name(rec)})
                continue
            past = {
                "left": paper[0] - rec.bbox[0],
                "bottom": paper[1] - rec.bbox[1],
                "right": rec.bbox[2] - paper[2],
                "top": rec.bbox[3] - paper[3],
            }
            row = {
                **_name(rec),
                "past_edge_mm": {k: round(v / per_mm, 1) for k, v in past.items() if v > slack},
            }
            # Notes kept beside a sheet are common and never print; what the edge cuts is a fault.
            apart = _shared(rec.bbox, paper) == 0 and not (
                rec.bbox[0] < paper[2]
                and rec.bbox[2] > paper[0]
                and rec.bbox[1] < paper[3]
                and rec.bbox[3] > paper[1]
            )
            if apart:
                warnings.append({"problem": "beside_the_paper", **row})
            else:
                problems.append({"problem": "cut_by_the_paper", **row})

    texts = [
        (_trimmed(rec.bbox), rec)
        for rec in records
        if rec.type in ("TEXT", "MTEXT")
        and (rec.text or "").strip()
        and min(rec.rotation % 90, 90 - rec.rotation % 90) < 0.5  # a slanted text's box is mostly empty
    ]  # fmt: skip
    for (a, first), (b, second) in _pairs(texts):
        if _shared(a, b) > _TEXT_OVERLAP * min(_size(a), _size(b)):
            problems.append({"problem": "text_over_text", "items": [_name(first), _name(second)]})

    views = [(rec.bbox, rec) for rec in records if rec.type == "VIEWPORT"]
    for (a, first), (b, second) in _pairs(views):
        inset = _within(a, b, 0) or _within(b, a, 0)  # a key map in a corner of the main view
        if not inset and _shared(a, b) > _VIEW_OVERLAP * min(_size(a), _size(b)):
            problems.append(
                {"problem": "viewports_overlap", "items": [_name(first), _name(second)]}
            )
    if not records:
        warnings.append({"problem": "empty_sheet"})

    counts: dict[str, int] = {}
    for row in problems + warnings:
        counts[row["problem"]] = counts.get(row["problem"], 0) + 1

    def shown(rows: list[dict]) -> list[dict]:
        taken: dict[str, int] = {}
        out = []
        for row in rows:
            taken[row["problem"]] = taken.get(row["problem"], 0) + 1
            if taken[row["problem"]] <= _SHOWN:
                out.append(row)
        return out

    return {
        "layout": layout,
        "paper": setup.get("paper"),
        "ready": not problems,
        "counts": counts,
        "problems": shown(problems),
        "warnings": shown(warnings),
        "not_checked": not_checked,
    }


def first_words(report: dict) -> str:
    """One line on what is wrong with a sheet, for a refusal."""
    kinds = {row["problem"] for row in report["problems"]}
    first = report["problems"][0]
    items = first.get("items") or [first]
    where = " and ".join(
        f"{i['type']} {i['handle']}" + (f" '{i['text']}'" if i.get("text") else "") for i in items
    )
    counted = ", ".join(f"{n} {k}" for k, n in report["counts"].items() if k in kinds)
    return f"{report['layout']}: {counted} (first: {first['problem']}, {where})"
