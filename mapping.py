"""
GEOLOGIC mapping utilities.
Tahap 6–7: Folium map view dan raster georeferensi.
"""

from __future__ import annotations

import base64
from html import escape
import json
from pathlib import Path
from typing import Any

import folium
from folium.plugins import Fullscreen, MousePosition


# ============================================================
# TAHAP 6 : MAP VIEW
# ============================================================

# TAHAP 6.1 : Peta interaktif Folium
def create_field_map(
    observations: list[dict[str, Any]],
    user_location: tuple[float, float] | None = None,
    clicked_location: tuple[float, float] | None = None,
    raster_overlay: dict[str, Any] | None = None,
    overlay_opacity: float = 0.65,
    include_basemap: bool = True,
) -> folium.Map:
    """Membuat peta Folium dengan marker observasi, GPS, dan overlay opsional."""
    valid_points = [
        row for row in observations
        if row.get("latitude") is not None and row.get("longitude") is not None
    ]
    if user_location:
        center = user_location
        zoom = 13
    elif valid_points:
        center = (
            float(valid_points[0]["latitude"]),
            float(valid_points[0]["longitude"]),
        )
        zoom = 10
    elif raster_overlay and raster_overlay.get("bounds"):
        bounds = raster_overlay["bounds"]
        center = (
            (bounds[0][0] + bounds[1][0]) / 2,
            (bounds[0][1] + bounds[1][1]) / 2,
        )
        zoom = 10
    else:
        center = (-2.5, 118.0)
        zoom = 4

    field_map = folium.Map(
        location=center,
        zoom_start=zoom,
        tiles=None if not include_basemap else "OpenStreetMap",
        control_scale=True,
    )

    if raster_overlay and raster_overlay.get("image") and raster_overlay.get("bounds"):
        folium.raster_layers.ImageOverlay(
            image=raster_overlay["image"],
            bounds=raster_overlay["bounds"],
            opacity=max(0.0, min(1.0, overlay_opacity)),
            name=raster_overlay.get("name", "Peta georeferensi"),
            interactive=True,
            cross_origin=False,
            zindex=2,
        ).add_to(field_map)

    color_by_type = {
        "Bedding": "#d68b37",
        "Joint": "#47835d",
        "Fault": "#bd5544",
        "Foliation": "#7868a5",
        "Cleavage": "#557ea7",
        "Lineation": "#319b9b",
        "Fold Axis": "#ae6489",
        "Slickenside": "#8c704a",
    }
    for row in valid_points:
        latitude = float(row["latitude"])
        longitude = float(row["longitude"])
        structure_type = row.get("structure_type") or "Observation"
        color = color_by_type.get(structure_type, "#37805b")
        code = folium.Html(
            f"<strong>{escape(str(row.get('code', 'Observation')))}</strong><br>"
            f"Litologi: {escape(str(row.get('lithology') or 'Belum diisi'))}<br>"
            f"Koordinat: {latitude:.6f}, {longitude:.6f}<br>"
            f"Elevasi: {escape(str(row.get('elevation') or '—'))} m<br>"
            f"Jenis: {escape(structure_type)}",
            script=True,
        )
        if structure_type == "Observation":
            folium.Marker(
                [latitude, longitude],
                tooltip=f"{row.get('code', 'Observation')} · Titik pengamatan",
                popup=folium.Popup(code, max_width=260),
                icon=folium.Icon(color="orange", icon="info-sign"),
            ).add_to(field_map)
        else:
            folium.CircleMarker(
                [latitude, longitude],
                radius=7,
                tooltip=f"{row.get('code', 'Structure')} · {structure_type}",
                popup=folium.Popup(code, max_width=260),
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.85,
            ).add_to(field_map)

    if user_location:
        folium.CircleMarker(
            location=user_location,
            radius=8,
            color="#4d75bb",
            fill=True,
            fill_color="#4d75bb",
            fill_opacity=0.8,
            tooltip="Posisi perangkat (diinput pengguna)",
        ).add_to(field_map)

    if clicked_location:
        folium.Marker(
            location=clicked_location,
            tooltip="Lokasi pilihan peta",
            icon=folium.Icon(color="green", icon="map-marker"),
        ).add_to(field_map)

    folium.LayerControl(collapsed=True).add_to(field_map)
    Fullscreen(position="topleft").add_to(field_map)
    MousePosition(
        position="bottomright",
        separator=" | ",
        empty_string="Koordinat kursor",
        lng_first=False,
        num_digits=5,
    ).add_to(field_map)
    return field_map


# AKHIR TAHAP 6.1 : Peta interaktif Folium


# TAHAP 7 : GEOREFERENCED MAP
# TAHAP 7.1 : Membaca metadata raster
def inspect_raster(path: str | Path) -> dict[str, Any]:
    """Membaca CRS, batas koordinat, ukuran, dan transform raster."""
    try:
        import rasterio
    except ImportError as error:
        raise RuntimeError("Rasterio belum terpasang.") from error

    with rasterio.open(path) as dataset:
        if not dataset.crs:
            raise ValueError("Raster tidak memiliki CRS; gunakan koordinat batas manual.")
        return {
            "crs": dataset.crs.to_string(),
            "bounds": tuple(dataset.bounds),
            "width": dataset.width,
            "height": dataset.height,
            "count": dataset.count,
            "transform": tuple(dataset.transform),
            "nodata": dataset.nodata,
        }


# AKHIR TAHAP 7.1 : Membaca metadata raster


# TAHAP 7.2 : Menyiapkan raster untuk overlay basemap
def raster_to_leaflet_overlay(path: str | Path, opacity: float = 0.7) -> dict[str, Any]:
    """Reproyeksi GeoTIFF ke EPSG:4326, lalu menghasilkan overlay PNG Leaflet."""
    try:
        import numpy as np
        import rasterio
        from PIL import Image
        from rasterio.enums import Resampling
        from rasterio.warp import calculate_default_transform, reproject
    except ImportError as error:
        raise RuntimeError(
            "Rasterio, NumPy, dan Pillow diperlukan untuk menampilkan GeoTIFF."
        ) from error

    with rasterio.open(path) as source:
        if source.crs is None:
            raise ValueError("GeoTIFF tidak memiliki CRS terdefinisi.")
        transform, width, height = calculate_default_transform(
            source.crs, "EPSG:4326", source.width, source.height, *source.bounds,
        )
        scale = min(1.0, 1800 / max(width, height))
        target_width = max(1, int(width * scale))
        target_height = max(1, int(height * scale))
        scale_x = width / target_width
        scale_y = height / target_height
        transform = transform @ rasterio.Affine.scale(scale_x, scale_y)

        band_count = min(source.count, 3)
        if band_count == 0:
            raise ValueError("Raster tidak mempunyai band gambar.")
        destination = np.zeros((band_count, target_height, target_width), dtype=np.float32)
        for band_index in range(1, band_count + 1):
            reproject(
                source=rasterio.band(source, band_index),
                destination=destination[band_index - 1],
                src_transform=source.transform,
                src_crs=source.crs,
                dst_transform=transform,
                dst_crs="EPSG:4326",
                resampling=Resampling.bilinear,
            )
        left, bottom, right, top = rasterio.transform.array_bounds(
            target_height, target_width, transform,
        )
        nodata = source.nodata

    bands = []
    for band in destination:
        valid = np.isfinite(band)
        if nodata is not None:
            valid &= band != nodata
        if valid.any():
            low, high = np.percentile(band[valid], [2, 98])
            if high <= low:
                high = low + 1
            scaled = np.clip((band - low) / (high - low), 0, 1)
            scaled[~valid] = 0
        else:
            scaled = np.zeros_like(band)
        bands.append((scaled * 255).astype(np.uint8))

    if len(bands) == 1:
        rgb = np.stack([bands[0], bands[0], bands[0]], axis=-1)
    else:
        rgb = np.stack(bands, axis=-1)
    image = Image.fromarray(rgb, mode="RGB")
    image_stream = __import__("io").BytesIO()
    image.save(image_stream, format="PNG")
    image_data_uri = "data:image/png;base64," + base64.b64encode(
        image_stream.getvalue(),
    ).decode("ascii")
    return {
        "image": image_data_uri,
        "bounds": [[bottom, left], [top, right]],
        "opacity": max(0.0, min(1.0, opacity)),
        "name": Path(path).name,
    }


# AKHIR TAHAP 7.2 : Menyiapkan raster untuk overlay basemap


# TAHAP 7.3 : Membaca GeoPackage / vector
def geopackage_to_geojson(path: str | Path) -> dict[str, Any]:
    """Memuat GeoPackage melalui GeoPandas dan menormalkan geometri ke WGS84."""
    try:
        import geopandas as gpd
    except ImportError as error:
        raise RuntimeError("GeoPandas belum terpasang untuk membuka GeoPackage.") from error
    frame = gpd.read_file(path)
    if frame.crs is None:
        raise ValueError("GeoPackage tidak memiliki sistem koordinat terdefinisi.")
    return json.loads(frame.to_crs("EPSG:4326").to_json())


# AKHIR TAHAP 7.3 : Membaca GeoPackage / vector

# AKHIR TAHAP 7 : GEOREFERENCED MAP
