"""The ``arcgis_*`` tools. Each asks the add-in for one command (``arcgis-addin/Install/urban_cad.py``)."""

from __future__ import annotations

import asyncio
import shutil
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Any, Literal

from fastmcp import Context
from fastmcp.tools import Tool
from fastmcp.tools.tool import ToolResult
from fastmcp.utilities.types import Image
from mcp.types import TextContent
from pydantic import Field

from blender_link.tools import LinkTool
from engineering.errors import InvalidArgsError
from security import validate_path

from . import bridge

PACK = "arcgis"

Layer = Annotated[str, "Layer name; 'Group\\\\Layer' when two have it"]
Map = Annotated[str | None, "Map name; the one in front when left out"]
Where = Annotated[str | None, "SQL condition on the rows, like area_m2 > 500 AND landuse = 'x'"]
Colour = Annotated[str, Field(description="Like #C8B89A", pattern=r"^#?[0-9A-Fa-f]{6}$")]
Value = str | int | float | None

#: Set by server.py: the drawing's backend of a request.
backend_of: Callable[[Context], Any] | None = None


async def _ask(command: str, timeout: float = 120.0, **args) -> dict:
    """Arguments left out stay out, so the add-in's own defaults hold."""
    given = {key: value for key, value in args.items() if value is not None}
    return {"ok": True, **await asyncio.to_thread(bridge.call, command, given, timeout)}


def _work_folder() -> Path:
    """Outside AppData: a Store app such as Claude Desktop has a private copy of that, which ArcGIS Pro can't see."""
    folder = Path.home() / ".urban-cad-mcp" / "work" / uuid.uuid4().hex[:12]
    folder.mkdir(parents=True)
    return folder


async def _status(ctx: Context) -> dict:
    """The ArcGIS Pro that is open and linked: release, project, maps with their coordinate system, layouts.

    Call it first. `instances` has more than one row when several are open.
    """
    found = await asyncio.to_thread(bridge.instances)
    if not found:
        raise bridge.not_here()
    return {"ok": True, "instances": found}


async def _plan_import(
    ctx: Context,
    epsg: Annotated[
        int, "EPSG number of the drawing's coordinate system. Ask the user, never guess"
    ],
    name: Annotated[
        str | None, "Name of the plan in the project; the drawing's own when left out"
    ] = None,
    map: Map = None,
    layers: Annotated[
        dict[str, list[str]] | None,
        "Layers of each class (plot, building, road, paving, green, water, tree), * allowed. Omit to guess",
    ] = None,
    unit: Annotated[str | None, "m, cm, mm, ft or in, when the drawing does not say"] = None,
    renew: Annotated[bool, "Bring a plan that is in the project up to date"] = False,
    ignore_problems: Annotated[bool, "In spite of problems; only after the user agreed"] = False,
) -> dict:
    """Bring the open AutoCAD or Civil 3D plan into the open ArcGIS Pro project, as coloured layers with their data.

    Reviewed first as with drawing_export_gis, which stops at open or overlapping plots; have the user confirm the
    place `middle` names. The features go to the project's geodatabase, and a map still on Web Mercator is put on the
    plan's system. `renew` replaces the features and keeps the layers' look and every field added in ArcGIS Pro, by
    the object's handle in the drawing. The drawing is not changed.
    """  # fmt: skip
    from engineering.gis.export import export_gis

    await asyncio.to_thread(
        bridge.call, "status"
    )  # before the drawing is read: it answers, and it is one
    backend = backend_of(ctx)
    if name is None:
        info = await backend.drawing_info()
        name = Path(str(getattr(info, "name", "") or "drawing")).stem
    folder = await asyncio.to_thread(_work_folder)
    try:
        file = folder / "plan.gpkg"
        built = await export_gis(
            backend, str(file), epsg, layers=layers, unit=unit, ignore_problems=ignore_problems
        )
        put = await _ask("plan_import", 600, file=str(file), title=name, map=map, renew=renew)
    finally:
        await asyncio.to_thread(shutil.rmtree, folder, ignore_errors=True)
    kept = ("crs", "middle", "layers", "layers_guessed", "problems", "omitted", "omitted_total")
    return {**put, **{key: built[key] for key in kept}}


async def _layers(
    ctx: Context, layer: Annotated[str | None, "One layer: its fields, count and extent"] = None, map: Map = None
) -> dict:  # fmt: skip
    """The layers of a map in ArcGIS Pro, or one layer's fields, geometry, count, extent and source."""
    return await _ask("layers", layer=layer, map=map)


async def _query(
    ctx: Context,
    layer: Layer,
    where: Where = None,
    fields: Annotated[list[str] | None, "Fields to return; every one when left out"] = None,
    order_by: Annotated[str | None, "A field, with ASC or DESC after it"] = None,
    summarize: Annotated[
        str | None, "Count, and add up the area, for each value of this field instead"
    ] = None,
    limit: Annotated[int, Field(ge=1, le=1000)] = 100,
    map: Map = None,
) -> dict:
    """Read rows of a layer in ArcGIS Pro, or count and area by the values of one field. `total` counts them all."""
    return await _ask("query", layer=layer, where=where, fields=fields, order_by=order_by, summarize=summarize, limit=limit, map=map)  # fmt: skip


async def _edit(
    ctx: Context,
    layer: Annotated[str | None, "Layer name; not needed for undo"] = None,
    values: Annotated[
        dict[str, Value] | None, "New values: {'landuse': 'Commercial', 'floors': 3}"
    ] = None,
    where: Annotated[str | None, "Which rows, as SQL; '1=1' for all"] = None,
    expected_rows: Annotated[int | None, "The `rows` of the preview: makes the change"] = None,
    undo: Annotated[str | None, "The `undo` of an earlier edit: puts the old values back"] = None,
    map: Map = None,
) -> dict:
    """Change values in a layer's table in ArcGIS Pro, in two calls.

    The first, without `expected_rows`, changes nothing: it says how many rows and shows the first with their old
    values. Show the user, then call again with that number. The old values are kept, and `undo` brings them back.
    Shapes and what ArcGIS keeps itself are not edited, nor web layers.
    """
    if undo is not None:
        return await _ask("edit_undo", undo=undo)
    if not layer or not values or not where:
        raise InvalidArgsError("an edit needs layer, values and where")
    if expected_rows is None:
        return {"changed": False, **await _ask("edit_preview", layer=layer, values=values, where=where, map=map)}  # fmt: skip
    return await _ask("edit_apply", 600, layer=layer, values=values, where=where, expected_rows=expected_rows, map=map)  # fmt: skip


async def _field_add(
    ctx: Context,
    layer: Layer,
    name: Annotated[str, Field(min_length=1, max_length=60)],
    type: Literal["TEXT", "LONG", "SHORT", "DOUBLE", "DATE"] = "TEXT",
    length: Annotated[int | None, Field(description="Characters of a TEXT", ge=1, le=4000)] = None,
    alias: str | None = None,
    map: Map = None,
) -> dict:
    """Add a field to a layer's table in ArcGIS Pro, such as land use or number of floors. Fill it with arcgis_edit."""
    return await _ask("field_add", layer=layer, name=name, type=type, length=length, alias=alias, map=map)  # fmt: skip


async def _style(
    ctx: Context,
    layer: Layer,
    colour: Annotated[str | None, Field(description="One colour for all, like #C8B89A", pattern=r"^#?[0-9A-Fa-f]{6}$")] = None,
    field: Annotated[str | None, "Colour by the values of this field"] = None,
    colours: Annotated[dict[str, Colour] | None, "Colour of each value; the others get their own"] = None,
    classes: Annotated[int | None, Field(description="Colour a number field in this many classes", ge=2, le=12)] = None,
    ramp: Annotated[str | None, "Colour ramp of ArcGIS Pro for classes"] = None,
    outline: Colour | None = None,
    size: Annotated[float | None, Field(description="Points, for a point layer", gt=0, le=100)] = None,
    map: Map = None,
) -> dict:  # fmt: skip
    """Colour a layer in ArcGIS Pro: one colour, a colour for each value of a field such as land use, or classes."""
    return await _ask("style", layer=layer, colour=colour, field=field, colours=colours, classes=classes, ramp=ramp, outline=outline, size=size, map=map)  # fmt: skip


async def _labels(
    ctx: Context,
    layer: Layer,
    fields: Annotated[list[str] | None, Field(description="Written under each other", max_length=5)] = None,
    size: Annotated[float, Field(ge=3, le=72)] = 8,
    show: bool = True,
    map: Map = None,
) -> dict:  # fmt: skip
    """Write fields on the features of a layer in ArcGIS Pro, such as plot number and area, or turn labels off."""
    return await _ask("labels", layer=layer, fields=fields, size=size, show=show, map=map)


async def _layer_set(
    ctx: Context,
    layer: Layer,
    visible: bool | None = None,
    transparency: Annotated[int | None, Field(description="Percent", ge=0, le=100)] = None,
    query: Annotated[str | None, "Show only the rows of this SQL condition; '' shows all"] = None,
    rename: str | None = None,
    on_top: Annotated[bool | None, "Draw it over the others"] = None,
    remove: Annotated[bool, "Take the layer out of the map; its data stays"] = False,
    map: Map = None,
) -> dict:
    """Show, hide, fade, filter, rename, raise or remove a layer of a map in ArcGIS Pro."""
    return await _ask("layer_set", layer=layer, visible=visible, transparency=transparency, query=query, rename=rename, on_top=on_top, remove=remove, map=map)  # fmt: skip


async def _data_add(
    ctx: Context,
    path: Annotated[str, "Shapefile, geodatabase feature class, GeoPackage layer, raster, .lyrx or service URL"],
    name: Annotated[str | None, "Name of the layer"] = None,
    map: Map = None,
) -> dict:  # fmt: skip
    """Add data that exists already to a map in ArcGIS Pro."""
    return await _ask("data_add", path=path, name=name, map=map)


async def _analysis(
    ctx: Context,
    operation: Literal["buffer", "clip", "erase", "intersect", "union", "dissolve", "spatial_join", "select_near"],
    layer: Layer,
    output: Annotated[str, Field(description="Name of the new layer", min_length=1, max_length=80)],
    other: Annotated[str | None, "The second layer; not for buffer and dissolve"] = None,
    distance: Annotated[float | None, Field(description="Metres, for buffer and select_near", gt=0)] = None,
    fields: Annotated[list[str] | None, "For dissolve: join the features with the same values"] = None,
    map: Map = None,
) -> dict:  # fmt: skip
    """Make a new layer from one or two in ArcGIS Pro; the ones used are not changed.

    select_near takes the features of `layer` within `distance` of `other`, such as plots within 500 m of a school.
    """
    return await _ask("analysis", 900, operation=operation, layer=layer, output=output, other=other, distance=distance, fields=fields, map=map)  # fmt: skip


async def _zoom(
    ctx: Context,
    layer: Annotated[str | None, "Show this layer, or the rows of `where` in it"] = None,
    where: Where = None,
    scale: Annotated[float | None, Field(description="500 for 1:500", gt=0)] = None,
    map: Map = None,
) -> dict:
    """Bring a map to the front in ArcGIS Pro and show a layer, some of its features, or a scale."""
    return await _ask("zoom", layer=layer, where=where, scale=scale, map=map)


async def _look(
    ctx: Context,
    layout: Annotated[str | None, "A layout instead of the map in front"] = None,
    max_px: Annotated[int, Field(ge=300, le=2400)] = 1200,
) -> ToolResult:
    """A picture of the map in front in ArcGIS Pro, or of a layout. Look after a change, and before exporting."""
    folder = await asyncio.to_thread(_work_folder)
    try:
        file = folder / "look.png"
        found = await _ask("picture", output=str(file), layout=layout, width=max_px)
        png = await asyncio.to_thread(file.read_bytes)
    finally:
        await asyncio.to_thread(shutil.rmtree, folder, ignore_errors=True)
    found.pop("ok")
    said = ", ".join(f"{key}: {value}" for key, value in found.items())
    return ToolResult(
        content=[Image(data=png, format="png").to_image_content(), TextContent(type="text", text=said)]
    )  # fmt: skip


async def _layout_create(
    ctx: Context,
    title: Annotated[str, Field(min_length=1, max_length=120)],
    layer: Annotated[str | None, "Fit the map to this layer, or to the rows of `where` in it"] = None,
    where: Where = None,
    scale: Annotated[float | None, Field(description="500 for 1:500; the next round scale when left out", gt=0)] = None,
    size: Literal["A4", "A3", "A2", "A1", "A0"] = "A3",
    portrait: bool = False,
    subtitle: str | None = None,
    legend: bool = True,
    name: Annotated[str | None, "Name in the project; the title when left out"] = None,
    map: Map = None,
) -> dict:  # fmt: skip
    """Make a sheet in ArcGIS Pro: map, title, legend, scale bar, north arrow, scale and coordinate system.

    Every part stays editable in ArcGIS Pro. Look at it with arcgis_look before you export it.
    """
    return await _ask("layout_create", 300, title=title, layer=layer, where=where, scale=scale, size=size, portrait=portrait, subtitle=subtitle, legend=legend, name=name, map=map)  # fmt: skip


SHEETS = (".pdf", ".png", ".jpg", ".tif", ".svg")
DATA = (".gpkg", ".shp", ".geojson", ".csv", ".xlsx", ".dwg")


async def _layout_export(
    ctx: Context,
    output: Annotated[str, "File to write: .pdf, .png, .jpg, .tif or .svg"],
    layout: Annotated[str | None, "Layout name; not needed when there is one"] = None,
    dpi: Annotated[int, Field(ge=50, le=1200)] = 300,
    ignore_problems: Annotated[bool, "Although a part reaches past the page; only after the user agreed"] = False,
) -> dict:  # fmt: skip
    """Write a layout of ArcGIS Pro as a PDF or a picture. Stops when a part of it reaches past the page."""
    target = validate_path(output, allow_write=True, kinds=SHEETS)
    done = await _ask("layout_export", 900, output=str(target), layout=layout, dpi=dpi, ignore_problems=ignore_problems)  # fmt: skip
    return {**done, "output": str(target)}


async def _export_data(
    ctx: Context,
    layer: Layer,
    output: Annotated[str, "File to write: .gpkg, .shp, .geojson, .xlsx, .csv, or .dwg for AutoCAD"],
    where: Where = None,
    map: Map = None,
) -> dict:  # fmt: skip
    """Write a layer of ArcGIS Pro, or some of its rows, to a new file. A file that exists is not overwritten."""
    target = validate_path(output, allow_write=True, kinds=DATA)
    if target.exists() and target.suffix.lower() != ".gpkg":  # a GeoPackage takes one more layer
        raise InvalidArgsError(f"{target} exists; give another name")
    done = await _ask("export_data", 900, layer=layer, output=str(target), where=where, map=map)
    return {**done, "output": str(target)}


async def _save(ctx: Context) -> dict:
    """Save the open ArcGIS Pro project in its file. Only when the user wants the changes kept."""
    return await _ask("project_save", 300)


TOOLS = (
    LinkTool("arcgis_status", _status, "read", ("is arcgis pro open", "arcgis connection", "maps and layouts of the project")),
    LinkTool("arcgis_plan_import", _plan_import, "mutate", ("send the drawing to arcgis pro", "plan to the open project", "live link to arcgis", "update the plan in arcgis")),
    LinkTool("arcgis_layers", _layers, "read", ("list arcgis layers", "fields of a layer")),
    LinkTool("arcgis_query", _query, "read", ("attribute table", "area by land use", "count features")),
    LinkTool("arcgis_edit", _edit, "mutate", ("edit attributes", "change land use of plots", "calculate field", "undo an attribute edit")),
    LinkTool("arcgis_field_add", _field_add, "mutate", ("add a column to a layer",)),
    LinkTool("arcgis_style", _style, "mutate", ("colour a layer by land use", "symbology", "land use colours", "choropleth")),
    LinkTool("arcgis_labels", _labels, "mutate", ("label plots with number and area",)),
    LinkTool("arcgis_layer_set", _layer_set, "mutate", ("hide a layer in arcgis", "definition query", "layer transparency")),
    LinkTool("arcgis_data_add", _data_add, "mutate", ("add a shapefile to the map", "add data to arcgis")),
    LinkTool("arcgis_analysis", _analysis, "mutate", ("buffer clip intersect", "plots within a distance", "geoprocessing")),
    LinkTool("arcgis_zoom", _zoom, "safe", ("zoom to a layer in arcgis",)),
    LinkTool("arcgis_look", _look, "read", ("arcgis screenshot", "picture of the map")),
    LinkTool("arcgis_layout_create", _layout_create, "mutate", ("map sheet with legend and scale bar", "make a layout in arcgis")),
    LinkTool("arcgis_layout_export", _layout_export, "mutate", ("export the map to pdf", "print the arcgis layout")),
    LinkTool("arcgis_export_data", _export_data, "mutate", ("layer to shapefile", "layer to excel", "gis layer to dwg")),
    LinkTool("arcgis_save", _save, "mutate", ("save the aprx",)),
)  # fmt: skip


def as_tool(spec: LinkTool) -> Tool:
    from blender_link.tools import as_link_tool

    return as_link_tool(spec, PACK, "ArcGIS")
