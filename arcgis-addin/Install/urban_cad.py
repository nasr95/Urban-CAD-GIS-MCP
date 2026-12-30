"""The commands of the MCP server in ArcGIS Pro, with arcpy as it is from release 3.3.

``run(command, args)`` is what ``UrbanCad.pyt`` calls. A test passes a saved project instead of the open one.
A new command that changes nothing has to be named in ``Permission.Reads`` too (LinkModule.cs).
"""

import copy
import json
import os
import re
import sys
import time
import traceback
import uuid
from contextlib import contextmanager

import arcpy

GROUP = "CAD plan"
PREFIX = "UrbanCad_"
#: The plan's layers from the bottom up: colour, transparency in %, outline, field written on them.
PLAN = (
    ("green", (183, 214, 160), 0, None, None),
    ("water", (158, 202, 225), 0, None, None),
    ("paving", (226, 220, 208), 0, None, None),
    ("roads", (178, 178, 178), 0, None, None),
    ("plots", (255, 243, 191), 0, (110, 110, 110), "label"),
    ("buildings", (190, 140, 110), 0, (90, 60, 45), None),
    ("trees", (84, 140, 78), 0, None, None),
)
#: Colours for the values of a field: told apart by eye, and in print.
PALETTE = (
    (102, 153, 204), (238, 153, 102), (136, 190, 120), (204, 120, 150), (240, 208, 100), (140, 120, 190),
    (100, 190, 185), (190, 150, 110), (215, 105, 95), (170, 195, 90), (120, 130, 145), (225, 165, 205),
)  # fmt: skip
GREY = (225, 225, 225)
EMPTY = (None, "", " ")
PAGES = {"A4": (210, 297), "A3": (297, 420), "A2": (420, 594), "A1": (594, 841), "A0": (841, 1189)}
BACKUPS = os.path.join(os.path.expanduser("~"), ".urban-cad-mcp", "arcgis-edits")
MAX_EDIT = 100000


class CommandError(Exception):
    """The request can't be done as asked; the text says why."""


def run(command, args, project=None):
    if command not in COMMANDS:
        return {"ok": False, "kind": "args", "error": "no command named " + repr(command)}
    try:
        aprx = project or arcpy.mp.ArcGISProject("CURRENT")
        with arcpy.EnvManager(addOutputsToMap=False, overwriteOutput=False):
            return {"ok": True, "result": COMMANDS[command](aprx, **args)}
    except CommandError as exc:
        return {"ok": False, "kind": "args", "error": str(exc)}
    except arcpy.ExecuteError:
        return {
            "ok": False,
            "kind": "failed",
            "error": (arcpy.GetMessages(2) or str(sys.exc_info()[1])).strip(),
        }
    except Exception as exc:
        where = traceback.extract_tb(exc.__traceback__)[-1]
        return {"ok": False, "kind": "failed", "error": f"{type(exc).__name__}: {exc} ({where.name}, line {where.lineno})"}  # fmt: skip


# -- finding things ---------------------------------------------------------


def _one(rows, name, what, key):
    found = [r for r in rows if key(r) == name] or [
        r for r in rows if key(r).casefold() == str(name).casefold()
    ]
    if len(found) == 1:
        return found[0]
    names = sorted({key(r) for r in rows})
    problem = f"no {what} named" if not found else f"several {what}s are named"
    raise CommandError(
        "{} {!r}. There are: {}".format(problem, name, ", ".join(names[:40]) or "none")
    )


def _map(aprx, name=None):
    maps = aprx.listMaps()
    if name:
        return _one(maps, name, "map", lambda m: m.name)
    here = aprx.activeMap or (maps[0] if maps else None)
    if here is None:
        raise CommandError("the project has no map")
    return here


def _layer(m, name, features=True):
    layers = [x for x in m.listLayers() if not features or x.isFeatureLayer]
    by_path = [x for x in layers if x.longName == name]
    layer = by_path[0] if len(by_path) == 1 else _one(layers, name, "layer", lambda x: x.name)
    if features and layer.isBroken:
        raise CommandError(f"the layer {layer.name!r} has lost its data source")
    return layer


def _layout(aprx, name=None):
    layouts = aprx.listLayouts()
    if not name and len(layouts) == 1:
        return layouts[0]
    if not name:
        raise CommandError(
            "name the layout: %s" % (", ".join(x.name for x in layouts) or "the project has none")
        )
    return _one(layouts, name, "layout", lambda x: x.name)


def _fields(layer):
    """By the data: inside ArcGIS Pro a tool finds a layer by its name, and not one that is in a group."""
    return arcpy.ListFields(layer.dataSource)


def _field(layer, name):
    return _one(_fields(layer), name, "field", lambda f: f.name)


@contextmanager
def _rows(layer, where=None):
    """The layer's features as a layer of our own, with its filter and ``where``.

    A tool on the user's layer would take only what they happen to have selected, or drop their selection.
    """
    base = layer.definitionQuery
    both = " AND ".join(f"({q})" for q in (base, where) if q)
    name = "urbancad_" + uuid.uuid4().hex[:8]
    # Raised outside the handler: the exception would keep the layer, and with it a lock on the data.
    try:
        arcpy.management.MakeFeatureLayer(layer.dataSource, name, both or None)
        with arcpy.da.SearchCursor(name, ["OID@"]) as rows:
            next(rows, None)
        wrong = False
    except Exception:
        wrong = True
    try:
        if wrong:
            raise CommandError(
                f"the condition {where or base!r} is not valid SQL for {layer.name!r}"
            )
        yield name
    finally:
        if arcpy.Exists(name):
            arcpy.management.Delete(name)


def _gdb(aprx):
    gdb = aprx.defaultGeodatabase
    if not gdb or not arcpy.Exists(gdb):
        raise CommandError("the project has no default geodatabase to write to")
    return gdb


def _new_path(aprx, name):
    gdb = _gdb(aprx)
    path = os.path.join(gdb, arcpy.ValidateTableName(name, gdb))
    if arcpy.Exists(path):
        raise CommandError(
            f"{os.path.basename(path)} is in the geodatabase already; choose another name"
        )
    return path


def _rgb(colour, alpha=100):
    if isinstance(colour, str):
        text = colour.lstrip("#")
        if not re.fullmatch("[0-9A-Fa-f]{6}", text):
            raise CommandError(f"a colour is written like #C8B89A, not {colour!r}")
        colour = tuple(int(text[i : i + 2], 16) for i in (0, 2, 4))
    return {"RGB": [*colour, alpha]}


# -- reading ----------------------------------------------------------------


def _system(sr):
    return {"name": sr.name, "epsg": sr.factoryCode or None} if sr and sr.name else None


def status(aprx):
    here = aprx.activeMap
    return {
        "arcgis_pro": arcpy.GetInstallInfo()["Version"],
        "project": aprx.filePath,
        "default_geodatabase": aprx.defaultGeodatabase,
        "active_map": here.name if here else None,
        "maps": [{"name": m.name, "type": m.mapType, "layers": len(m.listLayers()), "crs": _system(m.spatialReference)} for m in aprx.listMaps()],
        "layouts": [{"name": x.name, "size": [round(x.pageWidth, 2), round(x.pageHeight, 2)], "units": x.pageUnits} for x in aprx.listLayouts()],
    }  # fmt: skip


def layers(aprx, map=None, layer=None):
    m = _map(aprx, map)
    if layer is not None:
        found = _layer(m, layer)
        about = arcpy.da.Describe(found.dataSource)
        box = about["extent"]
        with _rows(found) as mine:
            count = int(arcpy.management.GetCount(mine)[0])
        return {
            "map": m.name,
            "layer": found.longName,
            "geometry": about["shapeType"],
            "crs": _system(about["spatialReference"]),
            "count": count,
            "extent": [box.XMin, box.YMin, box.XMax, box.YMax] if box else None,
            "source": found.dataSource,
            "fields": [{"name": f.name, "type": f.type, "alias": f.aliasName, "editable": f.editable} for f in about["fields"]],
        }  # fmt: skip
    rows = []
    for x in m.listLayers():
        kind = (
            "group"
            if x.isGroupLayer
            else "features"
            if x.isFeatureLayer
            else "raster"
            if x.isRasterLayer
            else "other"
        )
        row = {
            "name": x.longName,
            "kind": kind,
            "visible": x.visible if x.supports("VISIBLE") else None,
        }
        if x.isFeatureLayer:
            row["query"] = x.definitionQuery or None
            row["broken"] = x.isBroken
        rows.append(row)
    return {"map": m.name, "layers": rows, "tables": [t.name for t in m.listTables()]}


def query(aprx, layer, map=None, where=None, fields=None, order_by=None, limit=100, summarize=None):
    found = _layer(_map(aprx, map), layer)
    if summarize:
        field = _field(found, summarize).name
        groups = {}
        area = arcpy.da.Describe(found.dataSource)["shapeType"] == "Polygon"
        with (
            _rows(found, where) as mine,
            arcpy.da.SearchCursor(mine, [field, "SHAPE@AREA" if area else "OID@"]) as rows,
        ):
            for value, size in rows:
                row = groups.setdefault(value, [0, 0.0])
                row[0] += 1
                row[1] += (size or 0) if area else 0
        order = sorted(groups.items(), key=lambda kv: -kv[1][0])
        return {
            "field": field,
            "groups": [{"value": v, "count": n, **({"area": round(a, 3)} if area else {})} for v, (n, a) in order[:limit]],
            "groups_total": len(order),
        }  # fmt: skip
    names = [_field(found, f).name for f in fields] if fields else [
        f.name for f in _fields(found) if f.type not in ("Geometry", "Blob", "Raster")
    ]  # fmt: skip
    if order_by:
        word = order_by.split()
        if len(word) > 2 or (len(word) == 2 and word[1].upper() not in ("ASC", "DESC")):
            raise CommandError("order_by is a field, with ASC or DESC after it")
        order_by = "ORDER BY " + " ".join([_field(found, word[0]).name, *word[1:]])
    out, total = [], 0
    with (
        _rows(found, where) as mine,
        arcpy.da.SearchCursor(mine, names, sql_clause=(None, order_by)) as rows,
    ):
        for row in rows:
            total += 1
            if total <= limit:
                out.append(dict(zip(names, row, strict=False)))
    return {"layer": found.name, "rows": out, "total": total}


def picture(aprx, output, layout=None, width=1200):
    if layout:
        sheet = _layout(aprx, layout)
        inches = (
            sheet.pageWidth
            / {"INCH": 1, "CENTIMETER": 2.54, "MILLIMETER": 25.4, "POINT": 72}[sheet.pageUnits]
        )
        sheet.exportToPNG(output, resolution=max(24, round(width / inches)))
        return {"layout": sheet.name}
    view = aprx.activeView
    if view is None or not hasattr(view, "camera"):
        raise CommandError(
            "no map is in front in ArcGIS Pro; use zoom to open one, or name a layout"
        )
    view.exportToPNG(output, width, round(width * 0.66))
    return {"map": view.map.name, "scale": round(view.camera.scale)}


# -- the view ---------------------------------------------------------------


def zoom(aprx, layer=None, map=None, where=None, scale=None):
    m = _map(aprx, map)
    found = _layer(m, layer) if layer else None
    if (
        aprx.activeMap is None
        or aprx.activeMap.name != m.name
        or not hasattr(aprx.activeView, "camera")
    ):
        m.openView()
    view = aprx.activeView
    if view is None:
        raise CommandError(f"the map {m.name!r} could not be brought to the front")
    if found is not None:
        box = _extent(found, where, m.spatialReference)
        view.camera.setExtent(box)
    if scale:
        view.camera.scale = scale
    return {"map": m.name}


def _extent(layer, where, sr):
    """The box around the features, a little wider, on the map's own system."""
    with (
        _rows(layer, where) as mine,
        arcpy.da.SearchCursor(mine, ["SHAPE@"], spatial_reference=sr) as rows,
    ):
        boxes = [row[0].extent for row in rows if row[0] is not None]
    if not boxes:
        raise CommandError(f"no feature of {layer.name!r} to show")
    x0, y0 = min(b.XMin for b in boxes), min(b.YMin for b in boxes)
    x1, y1 = max(b.XMax for b in boxes), max(b.YMax for b in boxes)
    margin = 0.05 * max(x1 - x0, y1 - y0) or 50
    return arcpy.Extent(x0 - margin, y0 - margin, x1 + margin, y1 + margin, spatial_reference=sr)


# -- the plan and other data ------------------------------------------------


_TYPES = {"String": "TEXT", "Double": "DOUBLE", "Integer": "LONG", "BigInteger": "LONG"}


def _own_fields(source):
    return [
        f
        for f in arcpy.ListFields(source)
        if f.type not in ("OID", "Geometry", "GlobalID") and f.editable
    ]


def _table_for(gdb, name, source):
    """An empty copy of a plan layer. Made by hand: a copied one gets 64-bit row numbers, which a shapefile refuses."""
    about = arcpy.da.Describe(source)
    path = os.path.join(gdb, name)
    arcpy.management.CreateFeatureclass(
        gdb, name, about["shapeType"].upper(), spatial_reference=about["spatialReference"], oid_type="32_BIT"
    )  # fmt: skip
    for field in _own_fields(source):
        arcpy.management.AddField(
            path,
            field.name,
            _TYPES.get(field.type, "TEXT"),
            field_length=max(field.length, 255) if field.type == "String" else None,
        )
    return path


def _fill(path, source):
    """Puts the plan's features in, in place of the ones there.

    A field the user added keeps its value for every object that is still in the drawing, found by its handle.
    Returns how many objects with such a value are gone from the drawing.
    """
    names = [f.name for f in _own_fields(source)] if source else []
    added = [
        f.name
        for f in _own_fields(path)
        if f.name not in names and not f.name.lower().startswith("shape_")
    ]
    if not source:
        names, added = (
            [],
            [
                n
                for n in added
                if n
                not in (
                    "handle",
                    "cad_layer",
                    "area_m2",
                    "perimeter_m",
                    "label",
                    "block",
                    "radius_m",
                )
            ],
        )
    kept = {}
    if added:
        with arcpy.da.SearchCursor(path, ["handle", *added]) as rows:
            kept = {row[0]: row[1:] for row in rows if any(v is not None for v in row[1:])}
    workspace = os.path.dirname(path)
    editor = arcpy.da.Editor(workspace)
    editor.startEditing(False, False)
    try:
        with arcpy.da.UpdateCursor(path, ["OID@"]) as rows:
            for _ in rows:
                rows.deleteRow()
        if source:
            at = names.index("handle")
            with (
                arcpy.da.SearchCursor(source, [*names, "SHAPE@"]) as rows,
                arcpy.da.InsertCursor(path, [*names, *added, "SHAPE@"]) as out,
            ):
                for row in rows:
                    mine = kept.pop(row[at], None) or (None,) * len(added)
                    out.insertRow([*row[:-1], *mine, row[-1]])
    except BaseException:
        editor.stopEditing(False)
        raise
    editor.stopEditing(True)
    return len(kept)


def plan_import(aprx, file, title, map=None, renew=False):
    m = _map(aprx, map)
    gdb = _gdb(aprx)
    arcpy.env.workspace = file
    there = {name.split(".")[-1] for name in arcpy.ListFeatureClasses()}
    arcpy.env.workspace = None
    system = arcpy.da.Describe(os.path.join(file, "main." + min(there)))["spatialReference"]
    stem = arcpy.ValidateTableName(PREFIX + title, gdb)[:80]
    names = {part: f"{stem}_{part}" for part, *_ in PLAN}
    taken = {part for part, name in names.items() if arcpy.Exists(os.path.join(gdb, name))}
    if taken and not renew:
        raise CommandError(
            f"the plan {title!r} is in the project already; renew=True brings it up to date with the drawing"
        )
    for part in taken:
        old = arcpy.da.Describe(os.path.join(gdb, names[part]))["spatialReference"]
        if old.factoryCode != system.factoryCode:
            raise CommandError(
                f"the plan {title!r} in the project is on {old.name}, not {system.name}; give the new one another name"
            )
    # A new map is on Web Mercator, which is no system to measure or print a plan on.
    here = m.spatialReference
    turned = here is None or here.factoryCode in (0, 3857) or not here.name
    if turned:
        m.spatialReference = system
    label_of = f"{GROUP}: {title}"
    group = next(
        (x for x in m.listLayers() if x.isGroupLayer and x.longName == label_of), None
    ) or m.createGroupLayer(label_of)
    shown = {
        os.path.basename(x.dataSource)
        for x in m.listLayers()
        if x.isFeatureLayer and not x.isBroken
    }
    counts, lost = {}, 0
    for part, colour, transparency, outline, label in PLAN:
        source = os.path.join(file, "main." + part) if part in there else None
        if source is None and part not in taken:
            continue
        path = (
            os.path.join(gdb, names[part])
            if part in taken
            else _table_for(gdb, names[part], source)
        )
        lost += _fill(path, source)
        counts[part] = int(arcpy.management.GetCount(path)[0])
        if names[part] in shown:
            continue  # it keeps the look the user gave it
        # Added to the map first: a layer made in the group directly has no settings to give.
        layer = m.addDataFromPath(path)
        layer.name = part.capitalize()
        _single(layer, colour, outline)
        layer.transparency = transparency
        if label:
            _write_on(layer, "$feature." + label, 7)
        m.addLayerToGroup(group, layer, "TOP")
        m.removeLayer(layer)
    return {
        "map": m.name, "group": group.name, "counts": counts, "geodatabase": gdb, "renewed": bool(taken),
        "map_system": _system(m.spatialReference), "map_system_changed": turned, "values_of_removed_objects": lost,
    }  # fmt: skip


def data_add(aprx, path, map=None, name=None):
    m = _map(aprx, map)
    if not arcpy.Exists(path):
        raise CommandError(f"ArcGIS Pro finds no data at {path}")
    layer = m.addDataFromPath(path)
    if layer is None:
        raise CommandError(f"{path} was not added: it is not a layer")
    if name:
        layer.name = name
    return {"map": m.name, "layer": layer.name}


# -- how layers look --------------------------------------------------------


def _single(layer, colour, outline=None, size=None):
    look = layer.symbology
    if look.renderer.type != "SimpleRenderer":
        look.updateRenderer("SimpleRenderer")
    _paint(look.renderer.symbol, colour, outline, size)
    layer.symbology = look


def _paint(symbol, colour, outline=None, size=None):
    symbol.color = _rgb(colour)
    if hasattr(symbol, "outlineColor"):
        symbol.outlineColor = _rgb(outline) if outline else _rgb((255, 255, 255), 0)
        symbol.outlineWidth = 0.5 if outline else 0
    if size and hasattr(symbol, "size"):
        symbol.size = size


def style(
    aprx,
    layer,
    map=None,
    colour=None,
    outline=None,
    field=None,
    colours=None,
    classes=None,
    ramp=None,
    size=None,
):
    found = _layer(_map(aprx, map), layer)
    if field is None:
        if colour is None:
            raise CommandError("give a colour, or a field to colour by")
        _single(found, colour, outline, size)
        return {"layer": found.name, "style": "one colour"}
    column = _field(found, field)
    look = found.symbology
    if classes:
        if column.type not in ("Double", "Single", "Integer", "SmallInteger", "BigInteger"):
            raise CommandError(f"classes need a number field; {column.name} is {column.type}")
        look.updateRenderer("GraduatedColorsRenderer")
        look.renderer.classificationField = column.name
        look.renderer.breakCount = classes
        ramps = aprx.listColorRamps(ramp or "Yellow-Orange-Red (Continuous)")
        if not ramps:
            raise CommandError(f"no colour ramp named {ramp!r}")
        look.renderer.colorRamp = ramps[0]
        found.symbology = look
        look = found.symbology
        return {
            "layer": found.name,
            "field": column.name,
            "breaks": [b.upperBound for b in look.renderer.classBreaks],
        }
    values = {}
    with _rows(found) as mine, arcpy.da.SearchCursor(mine, [column.name]) as rows:
        for (value,) in rows:
            values[value] = values.get(value, 0) + 1
    if len(values) > 100:
        raise CommandError(
            f"{column.name} has {len(values)} values, too many to colour each; use classes for a number"
        )
    look.updateRenderer("UniqueValueRenderer")
    look.renderer.fields = [column.name]
    # Values by how many features have them, so a layer keeps its colours when a rare value is added.
    real = [v for v in values if v not in EMPTY]
    order = {str(v): i for i, v in enumerate(sorted(real, key=lambda v: (-values[v], str(v))))}
    used, rest = {}, True
    for group in look.renderer.groups:
        for item in group.items:
            value = item.values[0][0]
            if value == "<Null>" or value in EMPTY:
                _paint(item.symbol, GREY, outline or (120, 120, 120), size)
                item.label, rest = "No value", False
                continue
            pick = (colours or {}).get(value) or PALETTE[order.get(value, 0) % len(PALETTE)]
            _paint(item.symbol, pick, outline or (120, 120, 120), size)
            used[value] = "#{:02X}{:02X}{:02X}".format(*_rgb(pick)["RGB"][:3])
    found.symbology = look
    if rest and used:
        _show_the_rest(found)
    missing = sorted(set(colours or {}) - set(used))
    empty = sum(n for value, n in values.items() if value in EMPTY)
    return {"layer": found.name, "field": column.name, "colours": used, "colours_not_used": missing, "without_value": empty}  # fmt: skip


def _show_the_rest(layer):
    """A value that comes later, or none, in grey: left out, a plot would look as if it was not there."""
    definition = layer.getDefinition("V3")
    renderer = definition.renderer
    symbol = copy.deepcopy(renderer.groups[0].classes[0].symbol)
    for part in symbol.symbol.symbolLayers:
        for solid in (
            part,
            *(g.symbol.symbolLayers[0] for g in getattr(part, "markerGraphics", None) or []),
        ):
            if type(solid).__name__ == "CIMSolidFill":
                solid.color.values = [*GREY, 100]
    renderer.defaultSymbol = symbol
    renderer.defaultLabel = "No value"
    renderer.useDefaultSymbol = True
    layer.setDefinition(definition)


def _write_on(layer, expression, size):
    label = layer.listLabelClasses()[0]
    label.expression = expression
    label.visible = True
    layer.showLabels = True
    definition = layer.getDefinition("V3")
    definition.labelClasses[0].textSymbol.symbol.height = size
    layer.setDefinition(definition)


def labels(aprx, layer, map=None, fields=None, size=8, show=True):
    found = _layer(_map(aprx, map), layer)
    if not show:
        found.showLabels = False
        return {"layer": found.name, "labels": False}
    if not fields:
        raise CommandError("name the fields to write")
    names = [_field(found, f).name for f in fields]
    parts = [
        f"Text($feature.{n}, '#,##0.##')"
        if _field(found, n).type in ("Double", "Single")
        else f"$feature.{n}"
        for n in names
    ]
    _write_on(found, " + TextFormatting.NewLine + ".join(parts), size)
    return {"layer": found.name, "labels": names}


def layer_set(
    aprx,
    layer,
    map=None,
    visible=None,
    transparency=None,
    rename=None,
    query=None,
    on_top=None,
    remove=False,
):
    m = _map(aprx, map)
    found = _layer(m, layer, features=False)
    name = found.longName
    if remove:
        m.removeLayer(found)
        return {"map": m.name, "removed": name, "data": "kept"}
    if query is not None:
        if not found.isFeatureLayer:
            raise CommandError(f"{name!r} has no rows to filter")
        before = found.definitionQuery
        found.definitionQuery = query
        try:
            with _rows(found):
                pass
        except CommandError:
            found.definitionQuery = before
            raise
    if visible is not None:
        found.visible = visible
    if transparency is not None:
        found.transparency = transparency
    if on_top:
        first = m.listLayers()[0]
        if first.longName != found.longName:
            m.moveLayer(first, found, "BEFORE")
    if rename:
        found.name = rename
    return {"map": m.name, "layer": found.longName, "visible": found.visible}


# -- values -----------------------------------------------------------------


def _editable(layer, values):
    if getattr(layer, "isWebLayer", False):
        raise CommandError(f"{layer.name!r} is a web layer; only data on this computer is edited")
    names = {}
    for name, value in values.items():
        field = _field(layer, name)
        if not field.editable or field.type in ("OID", "Geometry", "GlobalID"):
            raise CommandError(f"{field.name} is kept by ArcGIS Pro and can't be edited")
        if value is None and not field.isNullable:
            raise CommandError(f"{field.name} can't be empty")
        if (
            value is not None
            and field.type in ("Double", "Single", "Integer", "SmallInteger", "BigInteger")
            and not isinstance(value, (int, float))
        ):
            raise CommandError(f"{field.name} is a number field, not {value!r}")
        if isinstance(value, str) and field.type == "String" and len(value) > field.length:
            raise CommandError(
                f"{value!r} is longer than the {field.length} characters of {field.name}"
            )
        names[field.name] = value
    return names


def _rows_to_edit(layer, values, where):
    if not where:
        raise CommandError("name the rows with where; '1=1' takes them all")
    names = _editable(layer, values)
    with _rows(layer, where) as mine, arcpy.da.SearchCursor(mine, ["OID@", *names]) as rows:
        old = [list(row) for row in rows]
    if len(old) > MAX_EDIT:
        raise CommandError(f"{len(old)} rows is more than {MAX_EDIT} at once")
    return names, old


def edit_preview(aprx, layer, values, where, map=None):
    found = _layer(_map(aprx, map), layer)
    names, old = _rows_to_edit(found, values, where)
    return {
        "layer": found.name,
        "rows": len(old),
        "first": [
            {"oid": row[0], "before": dict(zip(names, row[1:], strict=False)), "after": names}
            for row in old[:10]
        ],
    }


def edit_apply(aprx, layer, values, where, expected_rows, map=None):
    found = _layer(_map(aprx, map), layer)
    names, old = _rows_to_edit(found, values, where)
    if len(old) != expected_rows:
        raise CommandError(
            f"the condition takes {len(old)} rows now, not the {expected_rows} of the preview; look again"
        )
    os.makedirs(BACKUPS, exist_ok=True)
    name = "{}-{}.json".format(time.strftime("%Y%m%d-%H%M%S"), uuid.uuid4().hex[:6])
    with open(os.path.join(BACKUPS, name), "w", encoding="utf-8") as stream:
        json.dump(
            {"source": found.dataSource, "fields": list(names), "rows": old},
            stream,
            ensure_ascii=False,
            default=str,
        )
    changed = _put(found.dataSource, list(names), {row[0]: list(names.values()) for row in old})
    return {"layer": found.name, "rows": changed, "undo": name}


def _put(source, fields, rows):
    """All of it or nothing."""
    done = 0
    workspace = arcpy.da.Describe(source)["path"]
    if arcpy.da.Describe(workspace).get("dataType") == "FeatureDataset":
        workspace = os.path.dirname(workspace)
    editor = arcpy.da.Editor(workspace)
    editor.startEditing(False, False)
    try:
        with arcpy.da.UpdateCursor(source, ["OID@", *fields]) as cursor:
            for row in cursor:
                if row[0] in rows:
                    cursor.updateRow([row[0], *rows[row[0]]])
                    done += 1
    except BaseException:
        editor.stopEditing(False)
        raise
    editor.stopEditing(True)
    return done


def edit_undo(aprx, undo):
    path = os.path.join(BACKUPS, os.path.basename(undo))
    if not os.path.isfile(path):
        raise CommandError(f"no edit named {undo!r}")
    with open(path, encoding="utf-8") as stream:
        kept = json.load(stream)
    if not arcpy.Exists(kept["source"]):
        raise CommandError("{} is not there any more".format(kept["source"]))
    changed = _put(kept["source"], kept["fields"], {row[0]: row[1:] for row in kept["rows"]})
    if not changed:
        raise CommandError(
            "nothing was put back: the plan was renewed, or the rows deleted, since that edit"
        )
    return {"source": kept["source"], "rows": changed, "rows_gone": len(kept["rows"]) - changed}


def field_add(aprx, layer, name, type, map=None, length=None, alias=None):
    found = _layer(_map(aprx, map), layer)
    if getattr(found, "isWebLayer", False):
        raise CommandError(f"{found.name!r} is a web layer; only data on this computer is edited")
    name = arcpy.ValidateFieldName(name, os.path.dirname(found.dataSource))
    if any(f.name.casefold() == name.casefold() for f in _fields(found)):
        raise CommandError(f"{found.name!r} has a field {name} already")
    arcpy.management.AddField(found.dataSource, name, type, field_length=length, field_alias=alias)
    return {"layer": found.name, "field": name}


# -- analysis ---------------------------------------------------------------


def analysis(aprx, operation, layer, output, other=None, distance=None, fields=None, map=None):
    m = _map(aprx, map)
    found = _layer(m, layer)
    path = _new_path(aprx, output)
    second = _layer(m, other) if other else None
    if (
        operation in ("clip", "erase", "intersect", "union", "spatial_join", "select_near")
        and second is None
    ):
        raise CommandError(f"{operation} needs a second layer in other")
    if operation in ("buffer", "select_near") and not distance:
        raise CommandError(f"{operation} needs a distance in metres")
    metres = f"{distance} Meters" if distance else None
    names = [_field(found, f).name for f in fields or []]
    with _rows(found) as a, _rows(second or found) as b:
        if operation == "buffer":
            arcpy.analysis.Buffer(a, path, metres)
        elif operation == "clip":
            arcpy.analysis.Clip(a, b, path)
        elif operation == "erase":
            arcpy.analysis.Erase(a, b, path)
        elif operation == "intersect":
            arcpy.analysis.Intersect([a, b], path)
        elif operation == "union":
            arcpy.analysis.Union([a, b], path)
        elif operation == "spatial_join":
            arcpy.analysis.SpatialJoin(a, b, path)
        elif operation == "dissolve":
            arcpy.management.Dissolve(a, path, names)
        else:  # select_near: what lies within the distance, as a layer of its own
            arcpy.management.SelectLayerByLocation(a, "WITHIN_A_DISTANCE", b, metres)
            arcpy.conversion.ExportFeatures(a, path)
    result = m.addDataFromPath(path)
    return {
        "map": m.name,
        "layer": result.name,
        "source": path,
        "count": int(arcpy.management.GetCount(path)[0]),
    }


# -- sheets and files -------------------------------------------------------


def _rectangle(x, y, width, height):
    corners = [(x, y), (x, y + height), (x + width, y + height), (x + width, y)]
    return arcpy.Polygon(arcpy.Array([arcpy.Point(*c) for c in corners]))


def _nice(value):
    """The next scale a plan is printed at."""
    step = 10 ** (len(str(int(value))) - 1)
    return next(
        int(k * step) for k in (1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 7.5, 8, 10) if k * step >= value
    )


def _legend(sheet, box, frame):
    """The sheet's legend, without the classes that have nothing on the map.

    A layer coloured by a field keeps a grey "No value" for values added later (``_show_the_rest``): listed while
    no feature uses it, it reads as a mistake.
    """
    key = sheet.createMapSurroundElement(box, "LEGEND", frame, name="Legend")
    for item in key.items:
        item.showVisibleFeatures = True


def layout_create(
    aprx,
    title,
    map=None,
    name=None,
    size="A3",
    portrait=False,
    layer=None,
    where=None,
    scale=None,
    subtitle=None,
    legend=True,
):
    m = _map(aprx, map)
    name = name or title
    if any(x.name.casefold() == name.casefold() for x in aprx.listLayouts()):
        raise CommandError(f"the project has a layout {name!r} already; give another name")
    if size not in PAGES:
        raise CommandError("size is one of {}".format(", ".join(PAGES)))
    short, long = PAGES[size]
    width, height = (short, long) if portrait else (long, short)
    unit = short / 297.0  # everything beside the map grows with the sheet; A3 is 1
    edge, head = 10 * unit, 20 * unit
    foot = 24 * unit
    side = 72 * unit if legend and not portrait else 0
    below = 60 * unit if legend and portrait else 0
    sheet = aprx.createLayout(width, height, "MILLIMETER", name)
    try:
        frame = sheet.createMapFrame(
            _rectangle(edge, edge + foot + below, width - 2 * edge - side, height - 2 * edge - head - foot - below), m, "Map"
        )  # fmt: skip
        if layer:
            found = _layer(m, layer)
            frame.camera.setExtent(_extent(found, where, m.spatialReference))
        elif scale is None:
            frame.zoomToAllLayers()
        frame.camera.scale = scale or _nice(frame.camera.scale)

        def text(words, x, y, points, tag):
            return aprx.createTextElement(
                sheet,
                arcpy.Point(x, y),
                "POINT",
                words,
                points * unit,
                "Tahoma",
                "Regular",
                name=tag,
            )

        def heading(words, y, points, tag):
            element = text(words, edge, y, points, tag)
            if re.search("[\u0590-\u08ff]", words):  # Arabic starts at the right edge
                element.setAnchor("BOTTOM_RIGHT_CORNER")
                element.elementPositionX = width - edge

        heading(title, height - edge - 9 * unit, 22, "Title")
        if subtitle:
            heading(subtitle, height - edge - 17 * unit, 12, "Subtitle")
        bar = sheet.createMapSurroundElement(
            arcpy.Point(edge, edge + 5 * unit), "SCALE_BAR", frame, name="Scale bar"
        )
        _in_metres(bar, frame.camera.scale)
        sheet.createMapSurroundElement(
            arcpy.Point(width - edge - 14 * unit, edge + 2 * unit),
            "NORTH_ARROW",
            frame,
            name="North arrow",
        )
        system = m.spatialReference.name.replace("_", " ") if m.spatialReference else ""
        text(
            f"1:{round(frame.camera.scale):,}    {system}",
            width / 2 - 40 * unit,
            edge + 6 * unit,
            9,
            "Scale",
        )
        if legend:
            box = (
                _rectangle(
                    width - edge - side + 4 * unit,
                    edge + foot,
                    side - 4 * unit,
                    height - 2 * edge - head - foot,
                )
                if side
                else _rectangle(edge, edge + foot, width - 2 * edge, below - 4 * unit)
            )
            _legend(sheet, box, frame)
        problems = _outside(sheet)
    except BaseException:
        aprx.deleteItem(sheet)
        raise
    try:
        sheet.openView()
    except Exception:  # a project without its window
        pass
    if m.spatialReference and m.spatialReference.factoryCode == 3857:
        problems.append(
            "the map is on Web Mercator, so the scale and the bar are not true; put it on the plan's system"
        )
    return {
        "layout": name,
        "size_mm": [width, height],
        "scale": round(frame.camera.scale),
        "map": m.name,
        "problems": problems,
    }


def _in_metres(bar, scale):
    """A bar of about a quarter of an A3 sheet, in metres or kilometres."""
    definition = bar.getDefinition("V3")
    far = scale * 0.08 >= 5000
    definition.units = {"uwkid": 9036 if far else 9001}
    definition.unitLabel = "km" if far else "m"
    definition.divisions = 2
    definition.subdivisions = 0
    definition.divisionsBeforeZero = (
        False if isinstance(definition.divisionsBeforeZero, bool) else 0
    )
    definition.division = _nice(max(1, scale * 0.04 / (1000 if far else 1)))
    bar.setDefinition(definition)


def _outside(sheet):
    """Elements that reach past the page."""
    slack = 0.005 * sheet.pageWidth
    found = []
    for e in sheet.listElements():
        w, h, anchor = e.elementWidth, e.elementHeight, e.anchor
        left = e.elementPositionX - (w if "RIGHT" in anchor else 0 if "LEFT" in anchor else w / 2)
        low = e.elementPositionY - (h if "TOP" in anchor else 0 if "BOTTOM" in anchor else h / 2)
        if (
            left < -slack
            or low < -slack
            or left + w > sheet.pageWidth + slack
            or low + h > sheet.pageHeight + slack
        ):
            found.append(f"{e.name} reaches past the page")
    return found


def layout_export(aprx, output, layout=None, dpi=300, ignore_problems=False):
    sheet = _layout(aprx, layout)
    problems = _outside(sheet)
    if problems and not ignore_problems:
        raise CommandError(
            "nothing was written: {}. Correct it, or ask the user and pass ignore_problems=True".format(
                "; ".join(problems)
            )
        )
    kind = os.path.splitext(output)[1].lower()
    write = {
        ".pdf": sheet.exportToPDF,
        ".png": sheet.exportToPNG,
        ".jpg": sheet.exportToJPEG,
        ".tif": sheet.exportToTIFF,
        ".svg": sheet.exportToSVG,
    }[kind]
    write(output, resolution=dpi)
    return {"layout": sheet.name, "bytes": os.path.getsize(output), "problems": problems}


def export_data(aprx, layer, output, map=None, where=None):
    found = _layer(_map(aprx, map), layer)
    kind = os.path.splitext(output)[1].lower()
    with _rows(found, where) as mine:
        if kind == ".gpkg":
            if not os.path.isfile(output):
                arcpy.management.CreateSQLiteDatabase(output, "GEOPACKAGE_1.3")
            table = re.sub(r"\W+", "_", found.name).strip("_") or "features"
            arcpy.conversion.ExportFeatures(mine, os.path.join(output, "main." + table))
        elif kind == ".shp":
            arcpy.conversion.ExportFeatures(mine, output)
        elif kind == ".geojson":
            # By way of a new name: beside a shapefile of the same name it says the file exists.
            part = os.path.join(os.path.dirname(output), f"part_{uuid.uuid4().hex[:8]}.geojson")
            arcpy.conversion.FeaturesToJSON(mine, part, geoJSON="GEOJSON", outputToWGS84="WGS84")
            os.replace(part, output)
        elif kind == ".csv":
            arcpy.conversion.ExportTable(mine, output)
        elif kind == ".xlsx":
            arcpy.conversion.TableToExcel(mine, output)
        elif kind == ".dwg":
            arcpy.conversion.ExportCAD(
                mine, "DWG_R2018", output, "IGNORE_FILENAMES_IN_TABLES", "OVERWRITE_EXISTING_FILES"
            )
        else:
            raise CommandError(
                f"a layer is written as .gpkg, .shp, .geojson, .csv, .xlsx or .dwg, not {kind}"
            )
        return {"layer": found.name, "rows": int(arcpy.management.GetCount(mine)[0])}


def project_save(aprx):
    if aprx.isReadOnly:
        raise CommandError(
            "the project is open read-only; the user has to save it under another name"
        )
    aprx.save()
    return {"project": aprx.filePath}


COMMANDS = {
    f.__name__: f
    for f in (
        status, layers, query, picture, zoom, plan_import, data_add, style, labels, layer_set, edit_preview, edit_apply,
        edit_undo, field_add, analysis, layout_create, layout_export, export_data, project_save,
    )
}  # fmt: skip
