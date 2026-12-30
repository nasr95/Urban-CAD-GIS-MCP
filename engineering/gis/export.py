"""``drawing_export_gis``: snapshot -> features -> review -> GeoPackage."""

from __future__ import annotations

import asyncio
from collections import Counter

from engineering.errors import InvalidArgsError
from engineering.understand.snapshot import take_snapshot

from . import geopackage
from .crs import Grid
from .features import TABLES, build_features, review

__all__ = ["export_gis"]

_COMMON = {"handle": "TEXT", "cad_layer": "TEXT"}
_AREA = {**_COMMON, "area_m2": "DOUBLE", "perimeter_m": "DOUBLE"}
_TREE = {**_COMMON, "block": "TEXT", "radius_m": "DOUBLE"}
#: Problems and left-out layers named in one answer; the totals say how many there are.
_SHOWN = 50


def _tables(plan: dict, factor: float) -> dict[str, dict]:
    def moved(ring) -> list:
        return [(p[0] * factor, p[1] * factor) for p in ring]

    tables: dict[str, dict] = {}
    for shape in plan["shapes"]:
        kind = shape["class"]
        fields = {**_AREA, "label": "TEXT"} if kind in ("plot", "building") else _AREA
        table = tables.setdefault(TABLES[kind], {"point": False, "fields": fields, "rows": []})
        table["rows"].append(
            {
                "rings": [moved(ring) for ring in (shape["ring"], *shape["holes"])],
                "handle": shape["handle"],
                "cad_layer": shape["layer"],
                "area_m2": shape["area_m2"],
                "perimeter_m": shape["perimeter_m"],
                "label": shape["label"],
            }
        )
    if plan["trees"]:
        tables[TABLES["tree"]] = {
            "point": True,
            "fields": _TREE,
            "rows": [
                {"p": moved([t["p"]])[0], "handle": t["handle"], "cad_layer": t["layer"], "block": t["block"], "radius_m": t["radius"]}
                for t in plan["trees"]
            ],
        }  # fmt: skip
    return tables


async def export_gis(
    backend,
    output: str | None,
    epsg: int,
    *,
    layers: dict[str, list[str]] | None = None,
    unit: str | None = None,
    ignore_problems: bool = False,
) -> dict:
    grid = Grid(epsg)
    plan = build_features(await take_snapshot(backend), layers=layers, unit=unit)
    factor = plan["scale"] / grid.unit
    points = [p for s in plan["shapes"] for p in s["ring"]] + [t["p"] for t in plan["trees"]]
    points += [row["at"] for row in plan["open"]]
    x = (min(p[0] for p in points) + max(p[0] for p in points)) / 2 * factor
    y = (min(p[1] for p in points) + max(p[1] for p in points)) / 2 * factor
    place = grid.check(x, y)
    problems = await asyncio.to_thread(review, plan)
    counts = Counter(TABLES[s["class"]] for s in plan["shapes"])
    if plan["trees"]:
        counts["trees"] = len(plan["trees"])
    result = {
        "ok": True,
        "output": None,
        "crs": {"epsg": epsg, "name": grid.name},
        "middle": place,
        "counts": dict(counts),
        "layers": plan["layers"],
        "layers_guessed": plan["guessed"],
        "problems": problems[:_SHOWN],
        "problems_total": len(problems),
        "omitted": plan["omitted"][:_SHOWN],
        "omitted_total": sum(row["count"] for row in plan["omitted"]),
    }
    if output is None:
        return result
    if problems and not ignore_problems:
        kinds = Counter(p["problem"] for p in problems)
        first = problems[0]
        raise InvalidArgsError(
            "nothing was written: "
            + ", ".join(f"{n} {kind}" for kind, n in kinds.items())
            + f". First: {first['problem']}, handle {' and '.join(first['handles'])} at {first['at']}. Call without "
            "output for the whole list; correct them, or ask the user and pass ignore_problems=True (what is not "
            "closed is then left out)."
        )
    if not plan["shapes"]:
        raise InvalidArgsError("nothing was written: no outline is closed")
    await asyncio.to_thread(
        geopackage.write, output, epsg, grid.name, grid.wkt, _tables(plan, factor)
    )
    result["output"] = output
    return result
