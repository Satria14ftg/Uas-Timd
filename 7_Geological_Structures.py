"""
GEOLOGIC page: Geological Structures
Tahap 10: Pencatatan struktur bidang dan garis.
"""

import sqlite3

import pandas as pd
import streamlit as st

from database import delete_record, fetch_all, save_structure
from utils.geological_calculation import validate_plane
from utils.ui import render_page_heading


# ============================================================
# TAHAP 10 : GEOLOGICAL STRUCTURE RECORDING
# ============================================================

# TAHAP 10.1 : Pemilihan tipe dan parameter pengukuran
render_page_heading(
    "Tahap 10 · Pengukuran struktur",
    "Geological Structures",
    "Catat struktur bidang atau garis; isian orientasi berubah mengikuti jenisnya.",
)
planar_types = ["Bedding", "Joint", "Fault", "Foliation", "Cleavage"]
linear_types = ["Lineation", "Fold Axis", "Slickenside"]
structure_types = planar_types + linear_types
points = fetch_all("observation_points")
photos = fetch_all("photos")
stored_structures = fetch_all("geological_structures")
selected_structure_id = st.selectbox(
    "Pilih pengukuran untuk diedit atau tambah data baru",
    options=[None] + [item["id"] for item in stored_structures],
    format_func=lambda value: (
        "＋ Pengukuran baru"
        if value is None
        else next(item["code"] for item in stored_structures if item["id"] == value)
    ),
)
editing = next(
    (item for item in stored_structures if item["id"] == selected_structure_id),
    {},
)

with st.form(f"structure_record_form_{selected_structure_id or 'new'}"):
    structure_type = st.selectbox(
        "Jenis struktur",
        structure_types,
        index=structure_types.index(editing["structure_type"])
        if editing.get("structure_type") in structure_types else 0,
    )
    code = st.text_input(
        "Kode struktur",
        value=editing.get("code") or f"ST-{len(stored_structures) + 1:03d}",
        key=f"structure_code_{selected_structure_id or 'new'}",
    )
    point_options = [None] + [point["id"] for point in points]
    point_labels = {None: "Tidak dihubungkan"}
    point_labels.update({point["id"]: point["code"] for point in points})
    point_id = st.selectbox(
        "Titik pengamatan",
        options=point_options,
        index=point_options.index(editing["point_id"])
        if editing.get("point_id") is not None
        and editing.get("point_id") in point_options else 0,
        format_func=lambda value: point_labels[value],
    )

    planar = structure_type in planar_types
    measurement_columns = st.columns(3)
    strike = dip = dip_direction = trend = plunge = rake = azimuth = None
    if planar:
        with measurement_columns[0]:
            strike = st.number_input(
                "Strike (0–360°)", 0.0, 360.0,
                float(editing.get("strike") or 0.0), step=1.0,
            )
        with measurement_columns[1]:
            dip = st.number_input(
                "Dip (0–90°)", 0.0, 90.0,
                float(editing.get("dip") or 0.0), step=1.0,
            )
        with measurement_columns[2]:
            dip_direction = st.number_input(
                "Dip direction (0–360°)",
                min_value=0.0,
                max_value=360.0,
                value=float(editing.get("dip_direction") or 0.0),
                step=1.0,
            )
        include_rake = structure_type == "Fault" and st.checkbox(
            "Catat rake",
            value=editing.get("rake") is not None,
        )
        if include_rake:
            rake = st.number_input(
                "Rake pada bidang sesar (0–360°)",
                0.0,
                360.0,
                float(editing.get("rake") or 0.0),
            )
    else:
        with measurement_columns[0]:
            trend = st.number_input(
                "Trend (0–360°)", 0.0, 360.0,
                float(editing.get("trend") or 0.0), step=1.0,
            )
        with measurement_columns[1]:
            plunge = st.number_input(
                "Plunge (0–90°)", 0.0, 90.0,
                float(editing.get("plunge") or 0.0), step=1.0,
            )
        include_rake = False

    if structure_type == "Fault":
        kinematic_sense = st.selectbox(
            "Indikator gerak / sense of slip",
            [
                "Belum diketahui",
                "Blok gantung turun",
                "Blok gantung naik",
                "Sinistral",
                "Dekstral",
                "Oblique",
            ],
        )
    else:
        kinematic_sense = "Belum diketahui"
    azimuth = st.number_input(
        "Azimuth tambahan (opsional)",
        0.0,
        360.0,
        float(editing.get("azimuth") or 0.0),
    )
    latitude_text = st.text_input(
        "Latitude manual (opsional)",
        value="" if editing.get("latitude") is None else str(editing["latitude"]),
        placeholder="Kosong = gunakan titik terkait",
    )
    longitude_text = st.text_input(
        "Longitude manual (opsional)",
        value="" if editing.get("longitude") is None else str(editing["longitude"]),
        placeholder="Kosong = gunakan titik terkait",
    )
    photo_id_options = [None] + [photo["id"] for photo in photos]
    photo_labels = {None: "Tanpa foto"}
    photo_labels.update({
        photo["id"]: photo.get("caption") or photo["file_name"]
        for photo in photos
    })
    photo_id = st.selectbox(
        "Foto dokumentasi terkait",
        options=photo_id_options,
        index=photo_id_options.index(editing["photo_id"])
        if editing.get("photo_id") is not None
        and editing.get("photo_id") in photo_id_options else 0,
        format_func=lambda value: photo_labels[value],
    )
    description = st.text_area(
        "Keterangan pengukuran",
        value=editing.get("description") or "",
    )
    save_measurement = st.form_submit_button(
        "Simpan perubahan" if editing else "Simpan pengukuran",
        type="primary",
    )

if save_measurement:
    try:
        if not code.strip():
            raise ValueError("Kode struktur wajib diisi.")
        if planar:
            validate_plane(float(strike), float(dip), float(dip_direction))
        elif not 0 <= trend <= 360 or not 0 <= plunge <= 90:
            raise ValueError("Trend harus 0–360° dan plunge harus 0–90°.")

        latitude = float(latitude_text) if latitude_text.strip() else None
        longitude = float(longitude_text) if longitude_text.strip() else None
        if (latitude is None) != (longitude is None):
            raise ValueError("Latitude dan longitude harus diisi bersama.")
        if latitude is not None and (
            not -90 <= latitude <= 90 or not -180 <= longitude <= 180
        ):
            raise ValueError("Koordinat berada di luar rentang geografis.")
        linked_point = next((point for point in points if point["id"] == point_id), None)
        if latitude is None and linked_point:
            latitude = linked_point.get("latitude")
            longitude = linked_point.get("longitude")
        save_structure({
            "code": code.strip(),
            "point_id": point_id,
            "structure_type": structure_type,
            "strike": strike if planar else None,
            "dip": dip if planar else None,
            "dip_direction": dip_direction if planar else None,
            "trend": trend if not planar else None,
            "plunge": plunge if not planar else None,
            "rake": rake if include_rake else None,
            "azimuth": azimuth,
            "kinematic_sense": (
                None if kinematic_sense == "Belum diketahui" else kinematic_sense
            ),
            "description": description.strip(),
            "latitude": latitude,
            "longitude": longitude,
            "photo_id": photo_id,
        }, record_id=editing.get("id"))
        st.success(
            f"Struktur {code} berhasil "
            f"{'diperbarui' if editing else 'disimpan'}."
        )
        st.rerun()
    except (ValueError, sqlite3.IntegrityError) as error:
        st.error(f"Pengukuran tidak dapat disimpan: {error}")

# AKHIR TAHAP 10.1 : Pemilihan tipe dan parameter pengukuran


# TAHAP 10.2 : Tabel pengukuran dan penghapusan
st.divider()
structures = fetch_all("geological_structures")
st.subheader("Data struktur tersimpan")
if structures:
    st.dataframe(
        pd.DataFrame([
            {
                "Kode": item["code"],
                "Jenis": item["structure_type"],
                "Strike": item["strike"],
                "Dip": item["dip"],
                "Dip direction": item["dip_direction"],
                "Trend": item["trend"],
                "Plunge": item["plunge"],
                "Rake": item["rake"],
                "Koordinat": (
                    f'{item["latitude"]:.5f}, {item["longitude"]:.5f}'
                    if item.get("latitude") is not None else "—"
                ),
                "Catatan": item["description"],
            }
            for item in structures
        ]),
        use_container_width=True,
        hide_index=True,
    )
    selected_delete = st.selectbox(
        "Pilih struktur untuk dihapus",
        options=[item["id"] for item in structures],
        format_func=lambda value: next(item["code"] for item in structures if item["id"] == value),
    )
    if st.button("Hapus struktur terpilih"):
        delete_record("geological_structures", selected_delete)
        st.success("Struktur dihapus.")
        st.rerun()
else:
    st.info("Belum ada data struktur geologi.")

# AKHIR TAHAP 10.2 : Tabel pengukuran dan penghapusan

# AKHIR TAHAP 10 : GEOLOGICAL STRUCTURE RECORDING
