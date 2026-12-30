"""A GeoPackage (OGC 12-128r17) with the standard library: one file ArcGIS Pro and QGIS both read."""

from __future__ import annotations

import os
import sqlite3
import struct
from datetime import UTC, datetime
from pathlib import Path

__all__ = ["write"]

_CORE = """
CREATE TABLE gpkg_spatial_ref_sys (srs_name TEXT NOT NULL, srs_id INTEGER PRIMARY KEY, organization TEXT NOT NULL,
  organization_coordsys_id INTEGER NOT NULL, definition TEXT NOT NULL, description TEXT);
CREATE TABLE gpkg_contents (table_name TEXT NOT NULL PRIMARY KEY, data_type TEXT NOT NULL, identifier TEXT UNIQUE,
  description TEXT DEFAULT '', last_change DATETIME NOT NULL, min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE,
  srs_id INTEGER, CONSTRAINT fk_gc_r_srs_id FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys(srs_id));
CREATE TABLE gpkg_geometry_columns (table_name TEXT NOT NULL, column_name TEXT NOT NULL, geometry_type_name TEXT NOT NULL,
  srs_id INTEGER NOT NULL, z TINYINT NOT NULL, m TINYINT NOT NULL, CONSTRAINT pk_geom_cols PRIMARY KEY (table_name, column_name),
  CONSTRAINT uk_gc_table_name UNIQUE (table_name),
  CONSTRAINT fk_gc_tn FOREIGN KEY (table_name) REFERENCES gpkg_contents(table_name),
  CONSTRAINT fk_gc_srs FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys(srs_id));
"""  # fmt: skip

_WGS84 = (
    'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563,AUTHORITY["EPSG","7030"]],'
    'AUTHORITY["EPSG","6326"]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433],AUTHORITY["EPSG","4326"]]'
)


def _turned(ring, counter_clockwise: bool) -> list:
    twice = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1], strict=True))
    ring = ring if (twice > 0) == counter_clockwise else ring[::-1]
    return [*ring, ring[0]]


def _blob(srs: int, rings=None, point=None) -> tuple[bytes, tuple]:
    points = [point] if point else rings[0]
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    box = (min(xs), max(xs), min(ys), max(ys))
    head = b"GP\x00\x03" + struct.pack("<i4d", srs, *box)
    if point:
        return head + struct.pack("<BI2d", 1, 1, *point), box
    body = struct.pack("<BII", 1, 3, len(rings))
    for i, ring in enumerate(rings):
        closed = _turned(ring, i == 0)
        flat = [v for p in closed for v in p]
        body += struct.pack(f"<I{len(flat)}d", len(closed), *flat)
    return head + body, box


def write(path: str, epsg: int, name: str, wkt: str, tables: dict[str, dict]) -> None:
    """``tables``: ``{name: {point: bool, fields: {field: sql type}, rows: [{rings|p, field: value}]}}``.

    Written beside the target and swapped in whole, so a failure leaves an earlier file as it was.
    """
    target = Path(path)
    part = target.with_name(f"{target.name}.{os.getpid()}.part")
    part.unlink(missing_ok=True)
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    db = sqlite3.connect(part)
    try:
        db.execute("PRAGMA application_id = 1196444487")  # 'GPKG'
        db.execute("PRAGMA user_version = 10300")
        db.executescript(_CORE)
        db.executemany(
            "INSERT INTO gpkg_spatial_ref_sys VALUES (?,?,?,?,?,?)",
            [
                ("Undefined cartesian SRS", -1, "NONE", -1, "undefined", None),
                ("Undefined geographic SRS", 0, "NONE", 0, "undefined", None),
                ("WGS 84 geodetic", 4326, "EPSG", 4326, _WGS84, None),
                (name, epsg, "EPSG", epsg, wkt, None),
            ],
        )
        for table, content in tables.items():
            fields = content["fields"]
            columns = "".join(f', "{field}" {kind}' for field, kind in fields.items())
            kind = "POINT" if content["point"] else "POLYGON"
            db.execute(
                f'CREATE TABLE "{table}" (fid INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, geom {kind}{columns})'
            )
            rows, boxes = [], []
            for row in content["rows"]:
                blob, box = _blob(epsg, row.get("rings"), row.get("p"))
                rows.append((blob, *(row.get(field) for field in fields)))
                boxes.append(box)
            names = "".join(f', "{field}"' for field in fields)
            db.executemany(
                f'INSERT INTO "{table}" (geom{names}) VALUES (?{",?" * len(fields)})', rows
            )
            edges = [f(b[i] for b in boxes) for f, i in ((min, 0), (min, 2), (max, 1), (max, 3))]
            db.execute(
                "INSERT INTO gpkg_contents VALUES (?,'features',?,'',?,?,?,?,?,?)",
                (table, table, now, *edges, epsg),
            )
            db.execute(
                "INSERT INTO gpkg_geometry_columns VALUES (?,'geom',?,?,0,0)", (table, kind, epsg)
            )
        db.commit()
    except BaseException:
        db.close()
        part.unlink(missing_ok=True)
        raise
    db.close()
    os.replace(part, target)
