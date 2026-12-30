"""The coordinate system of an export: its definition, and whether the drawing is really on it."""

from __future__ import annotations

from backends.capability import UnsupportedCapabilityError
from engineering.errors import InvalidArgsError

__all__ = ["Grid"]

#: Degrees around a system's own area that still count as inside it.
_AROUND = 1.0


class Grid:
    """One projected EPSG system."""

    def __init__(self, epsg: int):
        try:
            from pyproj import CRS, Transformer
            from pyproj.exceptions import CRSError
        except ImportError:
            raise UnsupportedCapabilityError(
                "gis_export",
                "the coordinate systems need pyproj: pip install urban-cad-civil3d-mcp[gis]",
            ) from None
        try:
            crs = CRS.from_epsg(epsg)
        except CRSError:
            raise InvalidArgsError(f"epsg: {epsg} is not a known coordinate system") from None
        if not crs.is_projected or len(crs.axis_info) != 2:
            raise InvalidArgsError(
                f"epsg: {epsg} ({crs.name}) is not a plane grid; a plan needs a projected system, such as 32637 "
                "(WGS 84 / UTM zone 37N) or 9357 (KSA-GRF17 / UTM zone 37N)"
            )
        self.epsg, self.name, self.crs = epsg, crs.name, crs
        #: Metres in one unit of the system.
        self.unit = crs.axis_info[0].unit_conversion_factor
        self._to_degrees = Transformer.from_crs(crs, crs.geodetic_crs, always_xy=True)

    @property
    def wkt(self) -> str:
        from pyproj.enums import WktVersion

        return self.crs.to_wkt(WktVersion.WKT1_GDAL)

    def check(self, x: float, y: float) -> dict:
        """Where the point is on Earth; refused when that is outside the area the system is for."""
        lon, lat = self._to_degrees.transform(x, y)
        area = self.crs.area_of_use
        inside = abs(lat) <= 90 and abs(lon) <= 180
        if inside and area is not None:
            west, east = area.west - _AROUND, area.east + _AROUND
            inside = area.south - _AROUND <= lat <= area.north + _AROUND
            inside = inside and (west <= lon <= east if area.west <= area.east else not east < lon < west)  # fmt: skip
        if not inside:
            place = f"{lat:.2f}, {lon:.2f}" if abs(lat) <= 90 else "nowhere on Earth"
            raise InvalidArgsError(
                f"the drawing is not on {self.name}: its middle ({x:.1f}, {y:.1f}) would be at latitude, longitude "
                f"{place}, outside the area of EPSG:{self.epsg}"
                + (f" ({area.name})" if area is not None else "")
                + ". Check the zone, or move the drawing to its real coordinates first."
            )
        return {"latitude": round(lat, 6), "longitude": round(lon, 6)}
