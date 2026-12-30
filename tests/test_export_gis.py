"""``drawing_export_gis``: the review stops a bad plan, and the file holds what was drawn."""

from __future__ import annotations

import sqlite3
import struct
from importlib.util import find_spec

import ezdxf
import pytest

from backends.ezdxf_backend import EzdxfBackend
from engineering.errors import InvalidArgsError
from engineering.gis.export import export_gis

#: Collected everywhere, so the documented number of tests does not depend on the extras installed.
pytestmark = [
    pytest.mark.asyncio,
    pytest.mark.skipif(find_spec("pyproj") is None, reason="needs the gis extra"),
]

X, Y, UTM37 = 565_000.0, 2_700_000.0, 32637


def _plan(insunits: int = 6, k: float = 1.0):
    doc = ezdxf.new("R2018", setup=True)
    doc.header["$INSUNITS"] = insunits
    msp = doc.modelspace()

    def box(layer, x, y, w, h, close=True):
        pts = [(X + x, Y + y), (X + x + w, Y + y), (X + x + w, Y + y + h), (X + x, Y + y + h)]
        return msp.add_lwpolyline(
            [(px * k, py * k) for px, py in pts], close=close, dxfattribs={"layer": layer}
        )

    def text(words, x, y):
        msp.add_text(words, height=2 * k, dxfattribs={"layer": "PLOT-TEXT"}).set_placement(
            ((X + x) * k, (Y + y) * k)
        )

    for i in range(3):
        box("PLOTS", 25 * i, 0, 25, 30)
        text(f"قطعة {i + 1}", 25 * i + 5, 15)
    box("BUILDING", 5, 5, 12, 14)
    box("ROAD", 0, -20, 75, 20)
    msp.add_circle(((X + 10) * k, (Y - 3) * k), 1.5 * k, dxfattribs={"layer": "TREES"})
    return doc, box


async def _export(tmp_path, doc, output="plan.gpkg", epsg=UTM37, **more):
    source = tmp_path / "plan.dxf"
    doc.saveas(source)
    backend = EzdxfBackend()
    await backend.connect()
    await backend.drawing_open(str(source))
    target = str(tmp_path / output) if output else None
    return await export_gis(backend, target, epsg, **more)


def _rows(path, sql):
    db = sqlite3.connect(path)
    try:
        return db.execute(sql).fetchall()
    finally:
        db.close()


@pytest.mark.parametrize(("insunits", "k"), [(6, 1.0), (4, 1000.0)])
async def test_the_file_holds_the_plan_at_its_place(tmp_path, insunits, k) -> None:
    doc, _ = _plan(insunits, k)
    done = await _export(tmp_path, doc)
    assert done["counts"] == {"plots": 3, "buildings": 1, "roads": 1, "trees": 1}
    assert (done["problems"], done["layers_guessed"]) == ([], True)
    assert 24 < done["middle"]["latitude"] < 25 and 39 < done["middle"]["longitude"] < 40
    path = done["output"]
    plots = _rows(path, "SELECT label, area_m2, perimeter_m, cad_layer FROM plots ORDER BY label")
    assert plots == [(f"قطعة {i}", 750.0, 110.0, "PLOTS") for i in (1, 2, 3)]
    assert _rows(path, "SELECT srs_id, min_x, max_y FROM gpkg_contents WHERE table_name='plots'") == [
        (UTM37, X, Y + 30)
    ]  # fmt: skip
    ((blob,),) = _rows(path, "SELECT geom FROM trees")
    assert blob[:2] == b"GP" and struct.unpack("<2d", blob[-16:]) == pytest.approx((X + 10, Y - 3))
    assert _rows(path, "PRAGMA integrity_check") == [("ok",)]
    assert _rows(path, "PRAGMA foreign_key_check") == []


async def test_an_arc_keeps_its_area_and_a_hole_is_cut_out(tmp_path) -> None:
    doc, _ = _plan()
    msp = doc.modelspace()
    msp.add_circle((X + 200, Y), 20, dxfattribs={"layer": "PARK"})
    hatch = msp.add_hatch(dxfattribs={"layer": "WATER"})
    hatch.paths.add_polyline_path([(X + 300, Y), (X + 340, Y), (X + 340, Y + 40), (X + 300, Y + 40)], flags=1)  # fmt: skip
    hatch.paths.add_polyline_path([(X + 310, Y + 10), (X + 320, Y + 10), (X + 320, Y + 20), (X + 310, Y + 20)], flags=16)  # fmt: skip
    path = (await _export(tmp_path, doc))["output"]
    ((green,),) = _rows(path, "SELECT area_m2 FROM green")
    assert green == pytest.approx(1256.637, rel=5e-4)
    assert _rows(path, "SELECT area_m2 FROM water") == [(1500.0,)]


async def test_an_open_plot_stops_the_export_and_is_named(tmp_path) -> None:
    doc, box = _plan()
    broken = box("PLOTS", 100, 0, 25, 30, close=False)
    broken.append_points([(X + 100, Y + 0.05)])
    review = await _export(tmp_path, doc, output=None)
    (problem,) = review["problems"]
    assert problem["problem"] == "not_closed" and problem["handles"] == [broken.dxf.handle]
    assert problem["gap_m"] == 0.05 and review["output"] is None
    with pytest.raises(InvalidArgsError, match=f"1 not_closed.*{broken.dxf.handle}"):
        await _export(tmp_path, doc)
    assert not (tmp_path / "plan.gpkg").exists()
    done = await _export(tmp_path, doc, ignore_problems=True)
    assert done["counts"]["plots"] == 3 and done["problems_total"] == 1


async def test_overlapping_and_crossing_plots_are_found(tmp_path) -> None:
    doc, box = _plan()
    box("PLOTS", 70, 0, 25, 30)
    doc.modelspace().add_lwpolyline(
        [(X, Y + 100), (X + 20, Y + 120), (X + 20, Y + 100), (X, Y + 125)],
        close=True,
        dxfattribs={"layer": "PLOTS"},
    )
    found = (await _export(tmp_path, doc, output=None))["problems"]
    assert {p["problem"] for p in found} == {"crosses_itself", "plots_overlap"}
    assert next(p for p in found if p["problem"] == "plots_overlap")["part_of_the_smaller"] == 0.21


async def test_a_plan_that_is_not_on_the_grid_is_refused(tmp_path) -> None:
    doc = ezdxf.new("R2018")
    doc.header["$INSUNITS"] = 6
    doc.modelspace().add_lwpolyline([(0, 0), (25, 0), (25, 30)], close=True, dxfattribs={"layer": "PLOTS"})  # fmt: skip
    with pytest.raises(InvalidArgsError, match="the drawing is not on WGS 84 / UTM zone 37N"):
        await _export(tmp_path, doc)
    with pytest.raises(InvalidArgsError, match="not a plane grid"):
        await _export(tmp_path, doc, epsg=4326)
    with pytest.raises(InvalidArgsError, match="not a known"):
        await _export(tmp_path, doc, epsg=1)
