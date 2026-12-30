"""A drawing as GIS features, and the review that comes before the export.

Pure: a snapshot in, layers of features out, on the drawing's own coordinates in metres.
The layers are found as the Blender scene finds them (``engineering/blender/scene.py``).
"""

from __future__ import annotations

import math
from collections import Counter

from engineering.blender.scene import (
    CLASSES,
    _area,
    _classes,
    _inside,
    _scale,
    _shapes,
    _tree,
    classify,
)
from engineering.errors import InvalidArgsError
from engineering.understand.snapshot import EntityRecord, Pt, Snapshot

__all__ = ["TABLES", "build_features", "review"]

#: Class -> the name of its layer in the file.
TABLES = {
    "building": "buildings",
    "road": "roads",
    "paving": "paving",
    "plot": "plots",
    "green": "green",
    "water": "water",
    "tree": "trees",
}

#: Arcs are cut finer than for a picture: 2 degrees keeps an area within 0.05 %.
_TURN = math.radians(2)
#: Rings above this many corners are not searched for crossings (the search is quadratic).
_MAX_CROSSING_CORNERS = 600
#: Two plots may share a border, never an area: more than this part of the smaller is an overlap.
_OVERLAP = 0.01


def _crosses(ring: list[Pt]) -> bool:
    """Whether the outline crosses itself."""

    def side(a: Pt, b: Pt, c: Pt) -> float:
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    n = len(ring)
    edges = [(ring[i], ring[(i + 1) % n]) for i in range(n)]
    for i in range(n):
        a, b = edges[i]
        for j in range(i + 2, n - (i == 0)):
            c, d = edges[j]
            if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
                return True
    return False


def _middle(ring: list[Pt]) -> Pt:
    """The centroid; the first corner's side of it when the shape is so bent that it lies outside."""
    x0, y0 = ring[0]
    twice = cx = cy = 0.0
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        cross = (a[0] - x0) * (b[1] - y0) - (b[0] - x0) * (a[1] - y0)
        twice += cross
        cx += (a[0] + b[0] - 2 * x0) * cross
        cy += (a[1] + b[1] - 2 * y0) * cross
    return (x0 + cx / (3 * twice), y0 + cy / (3 * twice)) if twice else ring[0]


def _box(ring: list[Pt]) -> tuple[float, float, float, float]:
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    return min(xs), min(ys), max(xs), max(ys)


def _open_gap(rec: EntityRecord) -> float | None:
    """How far the ends of an open outline are apart; None for anything else."""
    if rec.type not in ("LWPOLYLINE", "POLYLINE") or len(rec.points) < 3 or rec.closed:
        return None
    gap = math.dist(rec.points[0], rec.points[-1])
    return gap if gap >= 1e-6 else None


def _anchor(rec: EntityRecord) -> Pt | None:
    """Where a text is, for finding the outline it is written in: the middle of its box."""
    if rec.bbox:
        return ((rec.bbox[0] + rec.bbox[2]) / 2, (rec.bbox[1] + rec.bbox[3]) / 2)
    return rec.points[0] if rec.points else None


def _label(shape: dict, texts: list[tuple[Pt, str]]) -> str | None:
    """The texts written inside the outline, top to bottom."""
    x0, y0, x1, y1 = shape["box"]
    found = [
        (p, text) for p, text in texts if x0 <= p[0] <= x1 and y0 <= p[1] <= y1 and _holds(shape, p)
    ]
    found.sort(key=lambda f: (-f[0][1], f[0][0]))
    return " | ".join(text for _, text in found)[:500] or None


def build_features(
    snap: Snapshot, *, layers: dict[str, list[str]] | None = None, unit: str | None = None
) -> dict:
    """``{layers, guessed, scale, shapes, trees, open, omitted}`` in drawing units.

    ``open`` lists the outlines that do not close; nothing is closed here.
    """
    scale = _scale(snap, unit)
    classes, guessed = _classes(snap, layers)
    omitted: Counter = Counter()
    shapes: list[dict] = []
    trees: list[dict] = []
    opened: list[dict] = []
    seen: set = set()
    # outlines before hatches: a plot drawn as both is one plot
    for rec in sorted(snap.records, key=lambda r: r.type == "HATCH"):
        if rec.space != "Model":
            continue
        kind = classes.get(rec.layer)
        if kind is None:
            unclear = guessed and classify(rec.layer) == "maybe_building"
            omitted[(rec.layer, "land use or buildings? name it in layers" if unclear else "no class for this layer")] += 1  # fmt: skip
            continue
        if not rec.visible or rec.tilted:
            omitted[(rec.layer, "hidden or not in the plan's plane")] += 1
            continue
        if kind == "tree":
            tree = _tree(rec)
            if tree is None:
                omitted[(rec.layer, f"a {rec.type} is not a tree position")] += 1
            else:
                radius = tree[1] * scale if tree[1] else None
                trees.append({"handle": rec.handle, "layer": rec.layer, "p": tree[0], "block": rec.block, "radius": radius})  # fmt: skip
            continue
        gap = _open_gap(rec)
        if gap is not None:
            # An open line in a road or paving layer is an edge, not a broken outline.
            if kind in ("plot", "building"):
                opened.append({"class": kind, "handle": rec.handle, "layer": rec.layer, "gap": gap, "at": rec.points[-1]})  # fmt: skip
            else:
                omitted[(rec.layer, "an open line, not an outline")] += 1
            continue
        found = [s for s in _shapes(rec, _TURN) if _area(s[0]) > 0]
        if not found:
            omitted[(rec.layer, f"a {rec.type} that encloses no area")] += 1
        for ring, holes in found:
            box = _box(ring)
            size = max(box[2] - box[0], box[3] - box[1])
            key = (kind, *(round(v / size, 3) for v in box), round(_area(ring) / size**2, 3))
            if key in seen:
                omitted[(rec.layer, "the same outline is there already")] += 1
                continue
            seen.add(key)
            shapes.append({"class": kind, "handle": rec.handle, "layer": rec.layer, "ring": ring, "holes": holes, "box": box})  # fmt: skip
    if not shapes and not opened:
        raise InvalidArgsError(
            "nothing to export: no closed outline on a layer it knows as building, road, paving, plot, green or "
            "water. Name the layers, for example layers={'plot': ['PLOTS'], 'road': ['ROADS']}. Civil 3D parcels "
            "and roads are not outlines: explode a copy first."
        )
    texts: list[tuple[Pt, str]] = []
    for rec in snap.records:
        if rec.space != "Model" or not rec.visible:
            continue
        words = " ".join((rec.text or "").split()) if rec.type in ("TEXT", "MTEXT") else ""
        if rec.type == "INSERT":
            words = " ".join(value.strip() for _, value in rec.attribs if value.strip())
        at = _anchor(rec)
        if words and at:
            texts.append((at, words))
    for shape in shapes:
        ring = shape["ring"]
        shape["area_m2"] = round((_area(ring) - sum(map(_area, shape["holes"]))) * scale**2, 3)
        around = sum(math.dist(a, b) for a, b in zip(ring, ring[1:] + ring[:1], strict=True))
        shape["perimeter_m"] = round(around * scale, 3)
        shape["label"] = _label(shape, texts) if shape["class"] in ("plot", "building") else None
    return {
        "layers": classes, "guessed": guessed, "scale": scale, "shapes": shapes, "trees": trees, "open": opened,
        "omitted": [
            {"layer": layer, "count": n, "reason": reason}
            for (layer, reason), n in sorted(omitted.items(), key=lambda kv: (-kv[1], kv[0]))
        ],
    }  # fmt: skip


def _overlapping(plots: list[dict]) -> list[dict]:
    """Pairs of plots of which one's inside reaches into the other."""
    out = []
    order = sorted(plots, key=lambda s: s["box"][0])
    for i, a in enumerate(order):
        for b in order[i + 1 :]:
            if b["box"][0] >= a["box"][2]:
                break
            if b["box"][1] >= a["box"][3] or a["box"][1] >= b["box"][3]:
                continue
            small, large = sorted((a, b), key=lambda s: _area(s["ring"]))
            width = min(a["box"][2], b["box"][2]) - max(a["box"][0], b["box"][0])
            height = min(a["box"][3], b["box"][3]) - max(a["box"][1], b["box"][1])
            if width * height <= _OVERLAP * _area(small["ring"]):
                continue  # neighbours that touch
            share = _share(small, large)
            if share > _OVERLAP:
                out.append({"handles": [small["handle"], large["handle"]], "share": round(share, 2), "at": _middle(small["ring"])})  # fmt: skip
    return out


def _holds(shape: dict, p: Pt) -> bool:
    return _inside(shape["ring"], p) and not any(_inside(hole, p) for hole in shape["holes"])


def _share(small: dict, large: dict, cells: int = 24) -> float:
    """The part of ``small`` that lies in ``large``, on a grid of points."""
    x0, y0, x1, y1 = small["box"]
    inside = both = 0
    for i in range(cells):
        for j in range(cells):
            p = (x0 + (x1 - x0) * (i + 0.5) / cells, y0 + (y1 - y0) * (j + 0.5) / cells)
            if _holds(small, p):
                inside += 1
                both += _holds(large, p)
    return both / inside if inside else 0.0


def review(plan: dict) -> list[dict]:
    """What a GIS would take wrongly: ``[{problem, handles, layer?, at, ...}]``; empty when it is clean."""
    scale = plan["scale"]

    def at(p: Pt) -> list[float]:
        return [round(p[0], 3), round(p[1], 3)]

    found = [
        {
            "problem": "not_closed",
            "handles": [row["handle"]],
            "layer": row["layer"],
            "gap_m": round(row["gap"] * scale, 4),
            "at": at(row["at"]),
        }
        for row in plan["open"]
    ]
    for shape in plan["shapes"]:
        if len(shape["ring"]) <= _MAX_CROSSING_CORNERS and _crosses(shape["ring"]):
            found.append({"problem": "crosses_itself", "handles": [shape["handle"]], "layer": shape["layer"], "at": at(_middle(shape["ring"]))})  # fmt: skip
    for pair in _overlapping([s for s in plan["shapes"] if s["class"] == "plot"]):
        found.append({"problem": "plots_overlap", "handles": pair["handles"], "part_of_the_smaller": pair["share"], "at": at(pair["at"])})  # fmt: skip
    return found


assert set(TABLES) == set(CLASSES)
