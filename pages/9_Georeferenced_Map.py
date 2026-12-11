"""
GEOLOGIC page: Georeferenced Map
Tahap 7: Raster georeferensi, reproyeksi, dan overlay peta lokal.
"""

import json
import hashlib
import uuid
from pathlib import Path

import folium
import streamlit as st
from streamlit_folium import st_folium

from database import DATA_DIRECTORY, fetch_all, save_map
from utils.mapping import (
    create_field_map,
    geopackage_to_geojson,
    inspect_raster,
    raster_to_leaflet_overlay,
)
from utils.ui import render_page_heading


# ============================================================
# TAHAP 7 : GEOREFERENCED MAP
# ============================================================

# TAHAP 7.1 : Unggah dan inspeksi file peta lokal
render_page_heading(
    "Tahap 7 · Peta dasar georeferensi",
    "Georeferenced Map",
    "Unggah GeoTIFF atau gambar biasa. Raster dengan CRS akan direproyeksi ke EPSG:4326.",
)
st.info(
    "GeoTIFF diproses dengan Rasterio. Peta tanpa metadata CRS memerlukan koordinat batas manual. "
    "GeoPackage vektor ditampilkan sebagai layer GeoJSON pada peta."
)
uploaded_map = st.file_uploader(
    "Pilih GeoTIFF, gambar peta, atau GeoPackage",
    type=["tif", "tiff", "png", "jpg", "jpeg", "webp", "gpkg"],
    key="georef_upload",
)

if uploaded_map and hashlib.sha256(uploaded_map.getvalue()).hexdigest() != st.session_state.get("last_georef_upload"):
    st.session_state["last_georef_upload"] = hashlib.sha256(uploaded_map.getvalue()).hexdigest()
    map_directory = DATA_DIRECTORY / "maps"
    map_directory.mkdir(parents=True, exist_ok=True)
    suffix = Path(uploaded_map.name).suffix.lower()
    safe_name = f"{Path(uploaded_map.name).stem[:50]}-{uuid.uuid4().hex[:8]}{suffix}"
    saved_path = map_directory / safe_name
    saved_path.write_bytes(uploaded_map.getvalue())

    if suffix in {".tif", ".tiff"}:
        try:
            raster_info = inspect_raster(saved_path)
            st.success(
                f"Raster terbaca · CRS {raster_info['crs']} · "
                f"{raster_info['width']} × {raster_info['height']} px · "
                f"{raster_info['count']} band"
            )
            st.json({
                "CRS": raster_info["crs"],
                "Batas sumber": raster_info["bounds"],
                "Proyeksi tampilan": "EPSG:4326",
            })
            with st.spinner("Menyiapkan overlay peta..."):
                overlay = raster_to_leaflet_overlay(
                    saved_path,
                    opacity=st.session_state.get("overlay_opacity", 0.7),
                )
            st.session_state["active_raster_overlay"] = overlay
            save_map({
                "name": uploaded_map.name,
                "file_path": str(saved_path),
                "crs": raster_info["crs"],
                "bounds_json": json.dumps(overlay["bounds"]),
            })
            st.success("GeoTIFF disimpan lokal dan overlay peta siap digunakan.")
        except (ValueError, RuntimeError, OSError) as error:
            st.error(f"Peta tidak dapat diproses: {error}")
            if suffix in {".tif", ".tiff"}:
                st.session_state["georef_manual_image_path"] = str(saved_path)
                st.info(
                    "Coba alternatif gambar dengan koordinat sudut manual. "
                    "Fitur ini tidak mempertahankan CRS asli raster."
                )
    elif suffix == ".gpkg":
        try:
            geojson = geopackage_to_geojson(saved_path)
            st.session_state["active_geopackage_geojson"] = geojson
            save_map({
                "name": uploaded_map.name,
                "file_path": str(saved_path),
                "crs": "Reprojected to EPSG:4326",
                "bounds_json": "",
            })
            st.success(f"GeoPackage terbaca: {len(geojson.get('features', []))} fitur.")
        except (ValueError, RuntimeError, OSError) as error:
            st.error(f"GeoPackage tidak dapat dibaca: {error}")
    else:
        st.session_state["georef_manual_image_path"] = str(saved_path)
        st.caption("Gambar tanpa georeferensi: masukkan batas geografis manual.")

# AKHIR TAHAP 7.1 : Unggah dan inspeksi file peta lokal


# TAHAP 7.1.1 : Memuat ulang peta yang telah disimpan
saved_maps = fetch_all("georeferenced_maps")
if saved_maps:
    selected_map_id = st.selectbox(
        "Peta lokal tersimpan",
        options=[item["id"] for item in saved_maps],
        format_func=lambda value: next(item["name"] for item in saved_maps if item["id"] == value),
    )
    if st.button("Muat peta tersimpan"):
        selected_map = next(item for item in saved_maps if item["id"] == selected_map_id)
        map_path = Path(selected_map["file_path"])
        if not map_path.is_file():
            st.error("Berkas peta tidak ditemukan pada perangkat ini.")
        elif map_path.suffix.lower() in {".tif", ".tiff"}:
            try:
                st.session_state["active_raster_overlay"] = raster_to_leaflet_overlay(map_path)
                st.success("Peta GeoTIFF lokal dimuat kembali.")
            except (ValueError, RuntimeError, OSError) as error:
                st.error(f"Peta tidak dapat dimuat: {error}")
        elif map_path.suffix.lower() == ".gpkg":
            try:
                st.session_state["active_geopackage_geojson"] = geopackage_to_geojson(map_path)
                st.success("Layer GeoPackage lokal dimuat kembali.")
            except (ValueError, RuntimeError, OSError) as error:
                st.error(f"GeoPackage tidak dapat dimuat: {error}")
        else:
            st.session_state["georef_manual_image_path"] = str(map_path)
            st.success("Gambar lokal dimuat. Masukkan batas koordinat secara manual.")

# AKHIR TAHAP 7.1.1 : Memuat ulang peta yang telah disimpan


# TAHAP 7.2 : Kalibrasi manual gambar peta
manual_path = st.session_state.get("georef_manual_image_path")
if manual_path and Path(manual_path).exists():
    st.subheader("Kalibrasi gambar dengan batas koordinat")
    manual_coordinates = st.columns(4)
    with manual_coordinates[0]:
        north_text = st.text_input("Latitude utara")
    with manual_coordinates[1]:
        south_text = st.text_input("Latitude selatan")
    with manual_coordinates[2]:
        east_text = st.text_input("Longitude timur")
    with manual_coordinates[3]:
        west_text = st.text_input("Longitude barat")
    if st.button("Terapkan koordinat manual"):
        try:
            north = float(north_text)
            south = float(south_text)
            east = float(east_text)
            west = float(west_text)
        except ValueError:
            st.error("Isi keempat koordinat batas gambar dengan angka yang valid.")
            north = south = east = west = None
        if north is None:
            pass
        elif not (-90 <= south < north <= 90):
            st.error("Latitude batas harus memenuhi -90 ≤ selatan < utara ≤ 90.")
        elif not (-180 <= west < east <= 180):
            st.error("Longitude batas harus memenuhi -180 ≤ barat < timur ≤ 180.")
        else:
            from base64 import b64encode
            from PIL import Image

            image = Image.open(manual_path).convert("RGB")
            import io

            image_buffer = io.BytesIO()
            image.thumbnail((1800, 1800))
            image.save(image_buffer, format="PNG")
            data_uri = "data:image/png;base64," + b64encode(image_buffer.getvalue()).decode("ascii")
            st.session_state["active_raster_overlay"] = {
                "image": data_uri,
                "bounds": [[south, west], [north, east]],
                "name": Path(manual_path).name,
            }
            st.success("Koordinat gambar manual diterapkan.")

# AKHIR TAHAP 7.2 : Kalibrasi manual gambar peta


# TAHAP 7.3 : Basemap dan layer file vektor
observations = fetch_all("observation_points")
active_overlay = st.session_state.get("active_raster_overlay")
if active_overlay:
    overlay_opacity = st.slider(
        "Transparansi layer georeferensi",
        min_value=0.1,
        max_value=1.0,
        value=float(st.session_state.get("overlay_opacity", 0.7)),
        step=0.05,
        key="georef_overlay_opacity",
    )
    st.session_state["overlay_opacity"] = overlay_opacity
include_basemap = st.checkbox(
    "Tampilkan basemap OpenStreetMap (memerlukan internet)",
    value=True,
    key="georef_basemap",
)
field_map = create_field_map(
    observations,
    user_location=st.session_state.get("field_location"),
    raster_overlay=active_overlay,
    overlay_opacity=st.session_state.get("overlay_opacity", 0.65),
    include_basemap=include_basemap,
)
geojson = st.session_state.get("active_geopackage_geojson")
if geojson:
    folium.GeoJson(
        geojson,
        name="GeoPackage",
        style_function=lambda _: {
            "color": "#8f553c",
            "weight": 2,
            "fillOpacity": 0.12,
        },
    ).add_to(field_map)
    folium.LayerControl(collapsed=True).add_to(field_map)
st_folium(
    field_map,
    key="georeferenced_field_map",
    height=500,
    use_container_width=True,
    returned_objects=[],
)

# AKHIR TAHAP 7.3 : Basemap dan layer file vektor

# AKHIR TAHAP 7 : GEOREFERENCED MAP
