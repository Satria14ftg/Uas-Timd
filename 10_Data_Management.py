"""
GEOLOGIC page: Data Management
Tahap 13–14: Filter, unduh laporan, dan indikator penyimpanan lokal.
"""

import socket
import sqlite3

import pandas as pd
import streamlit as st

from database import (
    delete_record,
    fetch_all,
    fetch_joined_observations,
    save_observation,
    save_structure,
)
from utils.export import make_pdf_report, records_to_csv, records_to_excel
from utils.coordinate import validate_coordinates
from utils.ui import render_page_heading


# ============================================================
# TAHAP 13 : DATA EXPORT DAN LAPORAN
# ============================================================

# TAHAP 13.1 : Pencarian dan filter data
render_page_heading(
    "Tahap 13–14 · Pengelolaan dan offline",
    "Data Management",
    "Cari data pemetaan, filter tabel, dan unduh hasil kerja untuk laporan.",
)
query = st.text_input("Cari berdasarkan kode atau litologi", key="management_search")
observations = fetch_joined_observations(search=query)
structures = fetch_all("geological_structures")
photos = fetch_all("photos")
pdf_photos = photos
photo_metadata = [
    {key: value for key, value in item.items() if key != "image_data"}
    for item in photos
]

lithologies = sorted({
    row["lithology"] for row in observations if row.get("lithology")
})
filter_columns = st.columns(2)
with filter_columns[0]:
    selected_lithology = st.selectbox(
        "Filter jenis batuan",
        ["Semua"] + lithologies,
    )
with filter_columns[1]:
    structure_types = sorted({
        item["structure_type"] for item in structures
    })
    selected_structure = st.selectbox(
        "Filter struktur geologi",
        ["Semua"] + structure_types,
    )

filtered_observations = [
    row for row in observations
    if selected_lithology == "Semua" or row.get("lithology") == selected_lithology
]
filtered_structures = [
    item for item in structures
    if selected_structure == "Semua" or item["structure_type"] == selected_structure
]
data_tabs = st.tabs(["Titik & singkapan", "Struktur", "Foto"])
with data_tabs[0]:
    if filtered_observations:
        st.dataframe(
            pd.DataFrame([
                {
                    "Kode": row["code"],
                    "Latitude": row["latitude"],
                    "Longitude": row["longitude"],
                    "Elevasi": row["elevation"],
                    "Litologi": row.get("lithology"),
                    "Kondisi": row.get("condition"),
                    "Waktu": row.get("observed_at"),
                }
                for row in filtered_observations
            ]),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("Tidak ada titik yang sesuai dengan filter.")
with data_tabs[1]:
    if filtered_structures:
        st.dataframe(pd.DataFrame(filtered_structures), use_container_width=True, hide_index=True)
    else:
        st.info("Tidak ada data struktur yang sesuai dengan filter.")
with data_tabs[2]:
    if photos:
        st.dataframe(
            pd.DataFrame([
                {
                    "Nama file": item["file_name"],
                    "Titik": item.get("point_id"),
                    "Caption": item.get("caption"),
                    "Latitude": item.get("latitude"),
                    "Longitude": item.get("longitude"),
                    "Tanggal": item.get("captured_at"),
                }
                for item in photos
            ]),
            use_container_width=True,
            hide_index=True,
        )
        st.caption("Foto tersimpan di SQLite lokal. Ekspor Excel memuat metadata, sedangkan PDF menyertakan thumbnail.")
    else:
        st.info("Belum ada dokumentasi foto.")

# AKHIR TAHAP 13.1 : Pencarian dan filter data


# TAHAP 13.2 : Ekspor CSV, Excel, dan PDF
st.subheader("Ekspor dan laporan")
export_columns = st.columns(3)
with export_columns[0]:
    st.download_button(
        "Unduh CSV titik",
        data=records_to_csv(filtered_observations),
        file_name="geologic-observations.csv",
        mime="text/csv",
        use_container_width=True,
    )
with export_columns[1]:
    st.download_button(
        "Unduh Excel",
        data=records_to_excel({
            "Pengamatan": filtered_observations,
            "Struktur": filtered_structures,
            "Foto": photo_metadata,
        }),
        file_name="geologic-data.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
with export_columns[2]:
    try:
        pdf_bytes = make_pdf_report(
            filtered_observations,
            filtered_structures,
            pdf_photos,
        )
        st.download_button(
            "Unduh laporan PDF",
            data=pdf_bytes,
            file_name="geologic-report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    except RuntimeError as error:
        st.warning(str(error))

# AKHIR TAHAP 13.2 : Ekspor CSV, Excel, dan PDF


# TAHAP 13.3 : Edit dan hapus data pokok
st.divider()
st.subheader("Edit atau hapus data")
raw_points = fetch_all("observation_points")
if raw_points:
    with st.expander("Edit / hapus titik pengamatan"):
        point_id = st.selectbox(
            "Pilih titik",
            options=[item["id"] for item in raw_points],
            format_func=lambda value: next(item["code"] for item in raw_points if item["id"] == value),
        )
        point = next(item for item in raw_points if item["id"] == point_id)
        with st.form(f"edit_point_{point_id}"):
            point_code = st.text_input(
                "Kode",
                value=point["code"],
                key=f"management_point_code_{point_id}",
            )
            point_columns = st.columns(3)
            with point_columns[0]:
                point_latitude = st.text_input(
                    "Latitude",
                    value="" if point["latitude"] is None else str(point["latitude"]),
                    key=f"management_point_lat_{point_id}",
                )
            with point_columns[1]:
                point_longitude = st.text_input(
                    "Longitude",
                    value="" if point["longitude"] is None else str(point["longitude"]),
                    key=f"management_point_lon_{point_id}",
                )
            with point_columns[2]:
                point_elevation = st.text_input(
                    "Elevasi (m)",
                    value="" if point["elevation"] is None else str(point["elevation"]),
                    key=f"management_point_elev_{point_id}",
                )
            point_save = st.form_submit_button("Simpan perubahan titik")
        if point_save:
            try:
                latitude = float(point_latitude) if point_latitude.strip() else None
                longitude = float(point_longitude) if point_longitude.strip() else None
                elevation = float(point_elevation) if point_elevation.strip() else None
                if (latitude is None) != (longitude is None):
                    raise ValueError("Latitude dan longitude harus diisi bersama.")
                if latitude is not None and longitude is not None:
                    validate_coordinates(latitude, longitude)
                save_observation({
                    "code": point_code.strip(),
                    "latitude": latitude,
                    "longitude": longitude,
                    "elevation": elevation,
                    "observed_at": point["observed_at"],
                }, record_id=point_id)
                st.success("Titik berhasil diperbarui.")
                st.rerun()
            except (ValueError, sqlite3.IntegrityError) as error:
                st.error(f"Titik tidak dapat diperbarui: {error}")
        if st.button("Hapus titik terpilih", key=f"delete_point_{point_id}"):
            if st.session_state.get("confirm_delete_point") == point_id:
                delete_record("observation_points", point_id)
                st.session_state.pop("confirm_delete_point", None)
                st.success("Titik dihapus. Deskripsi terkait ikut terhapus; struktur dan foto tetap ada tanpa tautan titik.")
                st.rerun()
            else:
                st.session_state["confirm_delete_point"] = point_id
                st.warning("Tekan tombol hapus sekali lagi untuk konfirmasi.")
else:
    st.caption("Belum ada titik pengamatan yang dapat diedit.")

# AKHIR TAHAP 13.3 : Edit dan hapus data pokok


# ============================================================
# TAHAP 14 : OFFLINE MODE DAN FINALISASI
# ============================================================

# TAHAP 14.1 : Indikator konektivitas dan penyimpanan offline
def check_map_connectivity() -> bool:
    """Memeriksa konektivitas server ke OpenStreetMap dengan timeout singkat."""
    try:
        with socket.create_connection(("tile.openstreetmap.org", 443), timeout=1.0):
            return True
    except OSError:
        return False


map_online = check_map_connectivity()
if map_online:
    st.success(
        "Server dapat mengakses OpenStreetMap. Data aplikasi tetap disimpan secara lokal di SQLite."
    )
else:
    st.warning(
        "Server tidak dapat mengakses OpenStreetMap. Input dan penyimpanan SQLite tetap tersedia; "
        "gunakan peta GeoTIFF lokal untuk latar offline."
    )
st.caption(
    "Aplikasi Streamlit harus tetap berjalan pada perangkat/server lokal. "
    "Ketersediaan tile online bergantung pada koneksi; database dan foto tersimpan di folder project."
)

# AKHIR TAHAP 14.1 : Indikator konektivitas dan penyimpanan offline

# AKHIR TAHAP 13–14 : DATA MANAGEMENT DAN FINALISASI
