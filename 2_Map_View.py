"""
GEOLOGIC page: Map View
Tahap 6: Peta interaktif dan input titik dari peta.
"""

from datetime import datetime
import sqlite3

import streamlit as st
from streamlit_folium import st_folium

from database import fetch_all, fetch_joined_observations, save_observation
from utils.mapping import create_field_map
from utils.ui import render_page_heading


# ============================================================
# TAHAP 6 : MAP VIEW
# ============================================================

# TAHAP 6.1 : Peta dan marker data lapangan
render_page_heading(
    "Tahap 6 · Peta lapangan",
    "Map View",
    "Jelajahi titik pengamatan pada peta dan pilih koordinat dengan klik.",
)

observations = fetch_joined_observations()
structures = fetch_all("geological_structures")
point_by_id = {row["id"]: row for row in observations}
map_items = list(observations)
for structure in structures:
    latitude = structure.get("latitude")
    longitude = structure.get("longitude")
    related_point = point_by_id.get(structure.get("point_id"))
    if latitude is None and related_point:
        latitude = related_point.get("latitude")
        longitude = related_point.get("longitude")
    if latitude is not None and longitude is not None:
        map_items.append({
            "code": structure["code"],
            "latitude": latitude,
            "longitude": longitude,
            "structure_type": structure["structure_type"],
            "lithology": "",
            "elevation": None,
        })

user_location = st.session_state.get("field_location")
raster_overlay = st.session_state.get("active_raster_overlay")
field_map = create_field_map(
    map_items,
    user_location=user_location,
    raster_overlay=raster_overlay,
    overlay_opacity=st.session_state.get("overlay_opacity", 0.65),
    include_basemap=st.session_state.get("map_basemap", True),
)
map_result = st_folium(
    field_map,
    key="mapping_field_map",
    height=470,
    use_container_width=True,
    returned_objects=["last_clicked"],
)

last_clicked = map_result.get("last_clicked") if map_result else None
if last_clicked:
    clicked_latitude = float(last_clicked["lat"])
    clicked_longitude = float(last_clicked["lng"])
    st.session_state["map_selected_coordinates"] = (
        clicked_latitude,
        clicked_longitude,
    )
    st.info(
        f"Koordinat pilihan peta: {clicked_latitude:.6f}, "
        f"{clicked_longitude:.6f}. Isi formulir untuk menyimpan titik."
    )

# AKHIR TAHAP 6.1 : Peta dan marker data lapangan


# TAHAP 6.2 : Menambahkan titik melalui peta atau formulir
selected_coordinates = st.session_state.get("map_selected_coordinates")
default_latitude = selected_coordinates[0] if selected_coordinates else 0.0
default_longitude = selected_coordinates[1] if selected_coordinates else 0.0
default_code = f"GP-{len(observations) + 1:03d}"
default_latitude_text = f"{default_latitude:.6f}" if selected_coordinates else ""
default_longitude_text = f"{default_longitude:.6f}" if selected_coordinates else ""
with st.expander(
    "＋ Tambahkan titik pengamatan",
    expanded=st.session_state.pop("open_add_point", False),
):
    with st.form("map_add_observation", clear_on_submit=True):
        st.caption("Pilih lokasi pada peta atau masukkan koordinat hasil pengukuran. Koordinat tidak dibuat otomatis.")
        code = st.text_input("Kode pengamatan", value=default_code)
        coordinate_columns = st.columns(2)
        with coordinate_columns[0]:
            latitude_text = st.text_input(
                "Latitude",
                value=default_latitude_text,
                placeholder="Opsional",
            )
        with coordinate_columns[1]:
            longitude_text = st.text_input(
                "Longitude",
                value=default_longitude_text,
                placeholder="Opsional",
            )
        elevation_text = st.text_input("Elevasi (meter, opsional)", placeholder="Kosongkan jika belum diukur")
        save_point = st.form_submit_button("Simpan titik", type="primary")
    if save_point:
        try:
            if not code.strip():
                st.error("Kode pengamatan wajib diisi.")
            else:
                latitude = float(latitude_text) if latitude_text.strip() else None
                longitude = float(longitude_text) if longitude_text.strip() else None
                elevation = float(elevation_text) if elevation_text.strip() else None
                if (latitude is None) != (longitude is None):
                    raise ValueError("Latitude dan longitude harus diisi bersama.")
                if latitude is not None and not -90 <= latitude <= 90:
                    raise ValueError("Latitude harus berada pada rentang -90 sampai 90.")
                if longitude is not None and not -180 <= longitude <= 180:
                    raise ValueError("Longitude harus berada pada rentang -180 sampai 180.")
                if elevation is not None and elevation < -500:
                    raise ValueError("Elevasi tampak tidak valid.")
                save_observation({
                    "code": code.strip(),
                    "latitude": latitude,
                    "longitude": longitude,
                    "elevation": elevation,
                    "observed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                })
                st.session_state.pop("map_selected_coordinates", None)
                st.success(f"Titik {code.strip()} berhasil disimpan.")
                st.rerun()
        except sqlite3.IntegrityError:
            st.error("Kode titik sudah digunakan. Pilih kode yang berbeda.")
        except ValueError as error:
            st.error(str(error))

if not observations:
    st.info("Belum ada titik berkoordinat. Tambahkan titik melalui formulir di atas.")
else:
    st.caption(f"{len(observations)} titik pengamatan telah tersimpan di database lokal.")

# AKHIR TAHAP 6.2 : Menambahkan titik melalui peta atau formulir

# AKHIR TAHAP 6 : MAP VIEW
