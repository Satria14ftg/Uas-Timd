"""
GEOLOGIC page: Outcrop Description
Tahap 8: Form deskripsi singkapan dan operasi CRUD.
"""

from datetime import datetime
import sqlite3

import pandas as pd
import streamlit as st

from database import (
    delete_record,
    fetch_all,
    fetch_joined_observations,
    save_observation,
    save_outcrop,
)
from utils.coordinate import validate_coordinates
from utils.ui import render_page_heading


# ============================================================
# TAHAP 8 : OUTCROP DESCRIPTION
# ============================================================

# TAHAP 8.1 : Daftar, pencarian, dan pemilihan singkapan
render_page_heading(
    "Tahap 8 · Deskripsi singkapan",
    "Outcrop Description",
    "Catat litologi dan karakter singkapan, lalu hubungkan dengan titik pengamatan.",
)

all_points = fetch_all("observation_points")
all_outcrops = [
    row for row in fetch_joined_observations()
    if row.get("outcrop_id") is not None
]
search = st.text_input("Cari kode atau jenis batuan", key="outcrop_search")
filtered_outcrops = [
    row for row in all_outcrops
    if search.lower() in (
        f"{row.get('code', '')} {row.get('lithology', '')} "
        f"{row.get('description', '')}"
    ).lower()
]
if filtered_outcrops:
    preview = pd.DataFrame([
        {
            "Kode": row["code"],
            "Jenis batuan": row.get("lithology") or "—",
            "Warna": row.get("color") or "—",
            "Tekstur": row.get("texture") or "—",
            "Koordinat": (
                f"{row['latitude']:.6f}, {row['longitude']:.6f}"
                if row.get("latitude") is not None and row.get("longitude") is not None
                else "—"
            ),
            "Kondisi": row.get("condition") or "—",
        }
        for row in filtered_outcrops
    ])
    st.dataframe(preview, use_container_width=True, hide_index=True)
else:
    st.info("Belum ada deskripsi singkapan yang cocok. Gunakan formulir di bawah untuk menambah data.")

point_options = [None] + [point["id"] for point in all_points]
edit_options = [None] + [row["outcrop_id"] for row in all_outcrops]
edit_id = st.selectbox(
    "Pilih deskripsi untuk diedit (atau pilih tambah baru)",
    options=edit_options,
    format_func=lambda value: (
        "＋ Tambah deskripsi baru"
        if value is None
        else next(row["code"] for row in all_outcrops if row["outcrop_id"] == value)
    ),
)
editing = next(
    (row for row in all_outcrops if row.get("outcrop_id") == edit_id),
    {},
)

# AKHIR TAHAP 8.1 : Daftar, pencarian, dan pemilihan singkapan


# TAHAP 8.2 : Form pencatatan dan penyimpanan
with st.form("outcrop_description_form"):
    st.subheader("Uraian singkapan")
    target_point = st.selectbox(
        "Titik pengamatan terkait",
        options=point_options,
        index=point_options.index(editing.get("id")) if editing.get("id") in point_options else 0,
        format_func=lambda value: (
            "Buat titik baru dari kode di bawah"
            if value is None
            else next(point["code"] for point in all_points if point["id"] == value)
        ),
    )
    existing_point = next(
        (point for point in all_points if point["id"] == target_point),
        None,
    )
    code = st.text_input(
        "Kode pengamatan",
        value=editing.get("code", existing_point["code"] if existing_point else ""),
    )
    coordinates = st.columns(3)
    with coordinates[0]:
        latitude_text = st.text_input(
            "Latitude",
            value=(
                str(editing["latitude"])
                if editing.get("latitude") is not None else ""
            ),
            placeholder="Opsional",
        )
    with coordinates[1]:
        longitude_text = st.text_input(
            "Longitude",
            value=(
                str(editing["longitude"])
                if editing.get("longitude") is not None else ""
            ),
            placeholder="Opsional",
        )
    with coordinates[2]:
        elevation_text = st.text_input(
            "Elevasi (m)",
            value=(
                str(editing["elevation"])
                if editing.get("elevation") is not None else ""
            ),
            placeholder="Opsional",
        )

    lithology_row = st.columns(3)
    with lithology_row[0]:
        lithology = st.text_input("Jenis batuan", value=editing.get("lithology") or "")
    with lithology_row[1]:
        color = st.text_input("Warna batuan", value=editing.get("color") or "")
    with lithology_row[2]:
        texture = st.text_input("Tekstur", value=editing.get("texture") or "")
    structure_row = st.columns(2)
    with structure_row[0]:
        rock_structure = st.text_input(
            "Struktur batuan",
            value=editing.get("rock_structure") or "",
        )
    with structure_row[1]:
        mineral_composition = st.text_input(
            "Komposisi mineral",
            value=editing.get("mineral_composition") or "",
        )
    condition = st.selectbox(
        "Kondisi singkapan",
        ["Baik", "Sedang", "Lapuk", "Tertutup"],
        index=(
            ["Baik", "Sedang", "Lapuk", "Tertutup"].index(editing["condition"])
            if editing.get("condition") in ["Baik", "Sedang", "Lapuk", "Tertutup"]
            else 0
        ),
    )
    description = st.text_area(
        "Deskripsi geologi",
        value=editing.get("description") or "",
        height=115,
    )
    notes = st.text_area(
        "Catatan tambahan",
        value=editing.get("notes") or "",
        height=75,
    )
    save_description = st.form_submit_button("Simpan deskripsi", type="primary")

if save_description:
    try:
        if not code.strip():
            raise ValueError("Kode pengamatan wajib diisi.")
        latitude = float(latitude_text) if latitude_text.strip() else None
        longitude = float(longitude_text) if longitude_text.strip() else None
        elevation = float(elevation_text) if elevation_text.strip() else None
        if (latitude is None) != (longitude is None):
            raise ValueError("Latitude dan longitude harus diisi bersama.")
        if latitude is not None and longitude is not None:
            validate_coordinates(latitude, longitude)

        point = existing_point
        if point is None:
            point = next((item for item in all_points if item["code"] == code.strip()), None)
        if point is None:
            point_id = save_observation({
                "code": code.strip(),
                "latitude": latitude,
                "longitude": longitude,
                "elevation": elevation,
                "observed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            })
        else:
            point_id = point["id"]
            save_observation({
                "code": code.strip(),
                "latitude": latitude if latitude is not None else point.get("latitude"),
                "longitude": longitude if longitude is not None else point.get("longitude"),
                "elevation": elevation if elevation is not None else point.get("elevation"),
                "observed_at": point.get("observed_at") or datetime.now().astimezone().isoformat(timespec="seconds"),
            }, record_id=point_id)

        save_outcrop({
            "observation_id": point_id,
            "lithology": lithology.strip(),
            "color": color.strip(),
            "texture": texture.strip(),
            "rock_structure": rock_structure.strip(),
            "mineral_composition": mineral_composition.strip(),
            "condition": condition,
            "description": description.strip(),
            "notes": notes.strip(),
        }, record_id=editing.get("outcrop_id"))
        st.success(f"Deskripsi singkapan {code.strip()} berhasil disimpan.")
        st.rerun()
    except (ValueError, sqlite3.IntegrityError) as error:
        st.error(f"Data belum tersimpan: {error}")

# AKHIR TAHAP 8.2 : Form pencatatan dan penyimpanan


# TAHAP 8.3 : Penghapusan singkapan
if editing:
    if st.button(f"Hapus deskripsi {editing['code']}", type="secondary"):
        delete_record("outcrop_descriptions", editing["outcrop_id"])
        st.success(f"Deskripsi {editing['code']} dihapus. Titik pengamatannya tetap tersimpan.")
        st.rerun()

# AKHIR TAHAP 8.3 : Penghapusan singkapan

# AKHIR TAHAP 8 : OUTCROP DESCRIPTION
