"""
GEOLOGIC page: Strike & Dip calculator
Tahap 5: Kalkulasi orientasi bidang dan visualisasi.
"""

import sqlite3

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

from database import fetch_all, save_structure
from utils.geological_calculation import plane_orientation
from utils.ui import render_page_heading


# ============================================================
# TAHAP 5 : KALKULATOR STRIKE DAN DIP
# ============================================================

# TAHAP 5.1 : Input dan konversi orientasi
render_page_heading(
    "Tahap 5 · Kalkulator orientasi",
    "Strike & Dip",
    "Gunakan konvensi right-hand rule (RHR): dip direction berada 90° searah dari strike.",
)

points = fetch_all("observation_points")
with st.form("strike_dip_form"):
    first_row = st.columns(3)
    with first_row[0]:
        strike = st.number_input("Strike (0–360°)", 0.0, 360.0, 0.0, step=1.0)
    with first_row[1]:
        dip = st.number_input("Dip (0–90°)", 0.0, 90.0, 30.0, step=1.0)
    with first_row[2]:
        use_manual_direction = st.checkbox("Input dip direction manual")

    manual_direction = None
    if use_manual_direction:
        manual_direction = st.number_input(
            "Dip direction (azimuth 0–360°)",
            min_value=0.0,
            max_value=360.0,
            value=90.0,
            step=1.0,
        )
    selected_azimuth = st.number_input(
        "Azimuth lapangan (opsional)",
        min_value=0.0,
        max_value=360.0,
        value=float(st.session_state.get("field_azimuth", 0.0)),
        step=1.0,
    )
    selected_point = st.selectbox(
        "Titik pengamatan terkait",
        options=[None] + [point["id"] for point in points],
        format_func=lambda value: (
            "Tidak dihubungkan"
            if value is None
            else next(point["code"] for point in points if point["id"] == value)
        ),
    )
    calculate = st.form_submit_button("Hitung orientasi", type="primary")

if calculate:
    try:
        result = plane_orientation(strike, dip, manual_direction)
        st.session_state["plane_orientation"] = result
        st.session_state["plane_values"] = (strike, dip, result["dip_direction"])
        st.session_state["plane_selected_point"] = selected_point
        st.session_state["plane_azimuth"] = selected_azimuth
    except ValueError as error:
        st.error(str(error))

orientation = st.session_state.get("plane_orientation")
if orientation:
    result_columns = st.columns(3)
    result_columns[0].metric("Strike", f'{orientation["strike"]:.0f}°')
    result_columns[1].metric("Dip", f'{orientation["dip"]:.0f}°')
    result_columns[2].metric("Dip direction", f'{orientation["dip_direction"]:.0f}°')
    st.success(f"Format bidang: **{orientation['notation']}** · {orientation['right_hand_rule']}")

    measured_strike, measured_dip, dip_direction = st.session_state["plane_values"]
    figure, axis = plt.subplots(figsize=(7, 3.2))
    horizontal = np.linspace(-1, 1, 120)
    slope = np.tan(np.radians(measured_dip))
    vertical = -horizontal * slope
    axis.plot(horizontal, vertical, color="#377b59", linewidth=4)
    axis.axhline(0, color="#8f9b93", linewidth=1)
    axis.fill_between(horizontal, vertical, -1.2, color="#83a98e", alpha=0.17)
    axis.annotate(
        f"Arah dip {dip_direction:.0f}°",
        xy=(0.72, -0.72 * slope),
        xytext=(0.2, -1.05),
        arrowprops={"arrowstyle": "->", "color": "#dd8b3c"},
        color="#34483a",
    )
    axis.set_title(
        f"Penampang searah dip · Strike {measured_strike:.0f}° / Dip {measured_dip:.0f}°",
        fontsize=10,
    )
    axis.set_xlabel("Arah kemiringan bidang →")
    axis.set_ylabel("Relief skematis")
    axis.set_ylim(-1.25, 1.0)
    axis.set_yticks([])
    axis.grid(axis="x", color="#e5ece6", linewidth=0.7)
    st.pyplot(figure, use_container_width=True)
    plt.close(figure)
    st.caption(
        "Sketsa menunjukkan arah dan kemiringan secara konseptual, bukan penampang berskala. "
        "Pastikan konvensi RHR sesuai protokol proyek."
    )

    if st.button("Simpan sebagai struktur Bedding"):
        code = f"ST-{len(fetch_all('geological_structures')) + 1:03d}"
        try:
            save_structure({
                "code": code,
                "point_id": st.session_state.get("plane_selected_point"),
                "structure_type": "Bedding",
                "strike": measured_strike,
                "dip": measured_dip,
                "dip_direction": dip_direction,
                "azimuth": st.session_state.get("plane_azimuth"),
                "description": "Disimpan dari kalkulator strike dan dip.",
            })
            st.success(f"Orientasi disimpan sebagai {code}.")
        except sqlite3.IntegrityError:
            st.error("Kode struktur sudah digunakan. Buka kembali kalkulator lalu coba lagi.")

# AKHIR TAHAP 5.1 : Input dan konversi orientasi

# AKHIR TAHAP 5 : KALKULATOR STRIKE DAN DIP
