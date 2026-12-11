"""
GEOLOGIC page: GPS & Compass
Tahap 3–4: Koordinat manual, konversi UTM, dan azimuth.
"""

from datetime import datetime
import sqlite3

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

from database import fetch_all, save_observation
from utils.coordinate import geographic_to_utm, validate_coordinates
from utils.ui import render_page_heading


# ============================================================
# TAHAP 3 : GPS DAN KOORDINAT LOKASI
# ============================================================

# TAHAP 3.1 : Input koordinat
render_page_heading(
    "Tahap 3–4 · Orientasi lapangan",
    "GPS & Digital Compass",
    "Masukkan koordinat hasil GPS/perangkat lapangan dan azimuth kompas.",
)
st.warning(
    "Streamlit berjalan di server Python dan tidak dapat membaca GPS atau sensor kompas "
    "browser secara langsung tanpa komponen JavaScript. Masukkan hasil perangkat secara manual; "
    "aplikasi tidak mengarang koordinat atau elevasi."
)

with st.form("coordinate_form"):
    coordinate_columns = st.columns(2)
    with coordinate_columns[0]:
        latitude_text = st.text_input(
            "Latitude (WGS84)",
            value=str(st.session_state.get("gps_latitude", "")),
            placeholder="-7.1234567",
        )
    with coordinate_columns[1]:
        longitude_text = st.text_input(
            "Longitude (WGS84)",
            value=str(st.session_state.get("gps_longitude", "")),
            placeholder="110.1234567",
        )
    altitude_input = st.text_input(
        "Elevasi (meter, opsional)",
        placeholder="Kosongkan bila tidak diukur",
    )
    apply_coordinates = st.form_submit_button("Konversi koordinat", type="primary")

if apply_coordinates:
    try:
        if not latitude_text.strip() or not longitude_text.strip():
            raise ValueError("Latitude dan longitude harus diisi sebelum konversi.")
        latitude = float(latitude_text)
        longitude = float(longitude_text)
        validate_coordinates(latitude, longitude)
        utm = geographic_to_utm(latitude, longitude)
        st.session_state["gps_latitude"] = latitude
        st.session_state["gps_longitude"] = longitude
        st.session_state["field_location"] = (latitude, longitude)
        st.session_state["utm_result"] = utm
        st.session_state["gps_altitude"] = (
            float(altitude_input) if altitude_input.strip() else None
        )
        st.success("Koordinat berhasil dikonversi ke UTM.")
    except (ValueError, RuntimeError) as error:
        st.error(str(error))

if st.session_state.get("utm_result"):
    utm_result = st.session_state["utm_result"]
    stored_latitude = float(st.session_state["gps_latitude"])
    stored_longitude = float(st.session_state["gps_longitude"])
    utm_columns = st.columns(4)
    utm_columns[0].metric("Latitude", f"{stored_latitude:.6f}°")
    utm_columns[1].metric("Longitude", f"{stored_longitude:.6f}°")
    utm_columns[2].metric("Zona UTM", utm_result["zone"])
    utm_columns[3].metric("Easting", f'{utm_result["easting"]:,.2f} m')
    st.metric("Northing", f'{utm_result["northing"]:,.2f} m')
    st.caption(f"Proyeksi: {utm_result['epsg']} · Elevasi: {st.session_state.get('gps_altitude') or 'tidak tersedia'}")

with st.expander("Simpan koordinat sebagai titik pengamatan"):
    points = fetch_all("observation_points")
    with st.form("save_gps_observation"):
        point_code = st.text_input("Kode titik", value=f"GP-{len(points) + 1:03d}")
        latitude_to_save = st.text_input(
            "Latitude",
            value=str(st.session_state.get("gps_latitude", "")),
        )
        longitude_to_save = st.text_input(
            "Longitude",
            value=str(st.session_state.get("gps_longitude", "")),
        )
        save_gps_point = st.form_submit_button("Simpan titik")
    if save_gps_point:
        try:
            if not latitude_to_save.strip() or not longitude_to_save.strip():
                raise ValueError("Masukkan latitude dan longitude terlebih dahulu.")
            saved_latitude = float(latitude_to_save)
            saved_longitude = float(longitude_to_save)
            validate_coordinates(saved_latitude, saved_longitude)
            if not point_code.strip():
                raise ValueError("Kode titik wajib diisi.")
            save_observation({
                "code": point_code.strip(),
                "latitude": saved_latitude,
                "longitude": saved_longitude,
                "elevation": st.session_state.get("gps_altitude"),
                "observed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            })
            st.success(f"Koordinat {point_code} disimpan.")
        except sqlite3.IntegrityError:
            st.error("Kode titik sudah digunakan.")
        except (ValueError, TypeError) as error:
            st.error(str(error))

# AKHIR TAHAP 3.1 : Input koordinat


# ============================================================
# TAHAP 4 : DIGITAL COMPASS DAN AZIMUTH
# ============================================================

# TAHAP 4.1 : Input azimuth manual dan kompas
st.divider()
st.subheader("Kompas digital")
st.caption(
    "Sensor perangkat tidak dapat diakses dari antarmuka Streamlit Python murni. "
    "Masukkan azimuth dari kompas lapangan; angka 0° berarti utara, meningkat searah jarum jam."
)
compass_columns = st.columns([1, 1.1])
with compass_columns[0]:
    azimuth = st.number_input(
        "Azimuth manual (0–360°)",
        min_value=0.0,
        max_value=360.0,
        value=float(st.session_state.get("field_azimuth", 0.0)),
        step=1.0,
    )
    cardinal = ("U", "TL", "T", "TG", "S", "BD", "B", "BL")
    compass_label = cardinal[int((azimuth + 22.5) // 45) % 8]
    st.metric("Arah mata angin", compass_label, f"{azimuth:.1f}° azimuth")
    if st.button("Gunakan azimuth ini pada kalkulator"):
        st.session_state["field_azimuth"] = azimuth
        st.success("Azimuth siap digunakan pada halaman Strike & Dip.")
with compass_columns[1]:
    compass_figure = plt.figure(figsize=(3.3, 3.0))
    compass_axis = compass_figure.add_subplot(111, projection="polar")
    compass_axis.set_theta_zero_location("N")
    compass_axis.set_theta_direction(-1)
    compass_axis.set_yticks([])
    compass_axis.set_xticks(np.radians(np.arange(0, 360, 45)))
    compass_axis.set_xticklabels(["U", "TL", "T", "TG", "S", "BD", "B", "BL"])
    compass_axis.set_ylim(0, 1)
    compass_axis.annotate(
        "",
        xy=(np.radians(azimuth), 0.82),
        xytext=(np.radians(azimuth + 180), 0.18),
        arrowprops={"arrowstyle": "-|>", "color": "#e99443", "lw": 3},
    )
    compass_axis.set_title(f"AZIMUTH {azimuth:.0f}°", pad=18, fontsize=11, color="#263a31")
    st.pyplot(compass_figure, use_container_width=False)
    plt.close(compass_figure)

# AKHIR TAHAP 4.1 : Input azimuth manual dan kompas

# AKHIR TAHAP 3–4 : GPS DAN DIGITAL COMPASS
