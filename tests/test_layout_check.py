"""``layout_check``, and that a sheet with a fault is not printed by accident."""

from __future__ import annotations

import ezdxf
import pytest
from fastmcp import Client

import server

pytestmark = pytest.mark.asyncio


def _sheet(tmp_path, *draw):
    doc = ezdxf.new("R2018", setup=True)
    layout = doc.layouts.get("Layout1")
    layout.page_setup(size=(420, 297), margins=(10, 10, 10, 10), units="mm")
    layout.add_lwpolyline([(0, 0), (400, 0), (400, 277), (0, 277)], close=True)
    layout.add_text("SITE PLAN", height=5).set_placement((20, 20))
    layout.add_viewport(center=(200, 150), size=(300, 200), view_center_point=(0, 0), view_height=200)  # fmt: skip
    for add in draw:
        add(layout)
    path = tmp_path / "sheet.dxf"
    doc.saveas(path)
    return str(path)


async def _check(tmp_path, *draw):
    async with Client(server.mcp) as client:
        await client.call_tool("drawing_open", {"path": _sheet(tmp_path, *draw)})
        answer = await client.call_tool("layout_check", {"layout": "Layout1"})
        return answer.structured_content["sheets"][0]


async def test_a_good_sheet_is_ready(tmp_path) -> None:
    def key_map(layout):
        layout.add_viewport(center=(80, 80), size=(40, 40), view_center_point=(0, 0), view_height=900)  # fmt: skip

    report = await _check(tmp_path, key_map)
    assert (report["ready"], report["problems"], report["not_checked"]) == (True, [], [])


async def test_what_the_paper_cuts_is_a_problem_and_what_lies_beside_it_is_not(tmp_path) -> None:
    report = await _check(
        tmp_path,
        lambda layout: layout.add_line((380, 100), (430, 100)),
        lambda layout: layout.add_text("old notes", height=5).set_placement((600, 100)),
        lambda layout: layout.add_line((100, -5), (120, -5)),
    )
    (problem,) = report["problems"]
    assert problem["problem"] == "cut_by_the_paper" and problem["past_edge_mm"] == {"right": 20.0}
    assert {w["problem"] for w in report["warnings"]} == {
        "beside_the_paper",
        "in_the_printer_margin",
    }


async def test_text_on_text_and_viewports_on_each_other(tmp_path) -> None:
    report = await _check(
        tmp_path,
        lambda layout: layout.add_text("SCALE 1:500", height=5).set_placement((24, 21)),
        lambda layout: layout.add_text("BELOW", height=5).set_placement((20, 12)),
        lambda layout: layout.add_viewport(
            center=(350, 150), size=(90, 90), view_center_point=(0, 0), view_height=90
        ),  # fmt: skip
    )
    assert report["counts"] == {"text_over_text": 1, "viewports_overlap": 1}
    texts = next(p for p in report["problems"] if p["problem"] == "text_over_text")
    assert {item["text"] for item in texts["items"]} == {"SITE PLAN", "SCALE 1:500"}


async def test_a_layer_that_does_not_plot_is_left_out(tmp_path) -> None:
    def hidden(layout):
        layout.doc.layers.add("NOTES").dxf.plot = 0
        layout.add_line((380, 100), (430, 100), dxfattribs={"layer": "NOTES"})

    assert (await _check(tmp_path, hidden))["ready"]


@pytest.mark.parametrize("tool", ["drawing_export_pdf", "batch_plot"])
async def test_a_sheet_with_a_fault_is_not_printed_until_the_user_agrees(tmp_path, tool) -> None:
    source = _sheet(tmp_path, lambda layout: layout.add_line((380, 100), (430, 100)))
    out = tmp_path / "out"
    out.mkdir()
    args = (
        {"path": str(out / "a.pdf"), "layout": "Layout1"}
        if tool == "drawing_export_pdf"
        else {"output_dir": str(out)}
    )
    async with Client(server.mcp) as client:
        await client.call_tool("drawing_open", {"path": source})
        refused = await client.call_tool(tool, args, raise_on_error=False)
        assert refused.is_error and "cut_by_the_paper" in str(refused.content)
        assert list(out.iterdir()) == []
        await client.call_tool(tool, {**args, "ignore_problems": True})
        assert [p.suffix for p in out.iterdir()] == [".pdf"]


async def test_our_own_sheets_lie_on_the_paper(tmp_path) -> None:
    """A layout's origin is the printable corner: a frame drawn at (0, 0) lost its upper border."""
    async with Client(server.mcp) as client:
        await client.call_tool("drawing_new", {})
        await client.call_tool("layout_create", {"name": "S"})
        await client.call_tool(
            "page_setup_apply",
            {
                "layout": "S",
                "paper": "A3",
                "orientation": "landscape",
                "margins_mm": [12, 18, 6, 6],
            },
        )
        block = {"title": "SITE PLAN", "drawing_no": "1", "size": "A3", "layout": "S"}
        drawn = (await client.call_tool("titleblock_apply", block)).structured_content
        assert drawn["bbox"] == {"min": [-6.0, -18.0], "max": [414.0, 279.0]}
        await client.call_tool(
            "revision_add",
            {
                "rev": "A",
                "description": "Issued",
                "date": "2026-12-30",
                "size": "A3",
                "layout": "S",
            },
        )
        sheet = (await client.call_tool("layout_check", {"layout": "S"})).structured_content
        assert sheet["ready"], sheet
        moved = (await client.call_tool("sheet_frame", {"layout": "S", "origin_x": 0, "origin_y": 0})).structured_content  # fmt: skip
        assert moved["bbox"]["min"] == [0.0, 0.0]
        assert not (await client.call_tool("layout_check", {"layout": "S"})).structured_content["ready"]  # fmt: skip
