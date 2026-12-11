"""
GEOLOGIC page: Photo Documentation
Tahap 9: Upload foto, kamera perangkat, metadata, dan galeri.
"""

from datetime import datetime

import pandas as pd
import streamlit as st

from database import delete_photo, fetch_all, fetch_photo, save_photo
from utils.coordinate import validate_coordinates
from utils.ui import render_page_heading


# ============================================================
# TAHAP 9 : PHOTO DOCUMENTATION
# ============================================================

# TAHAP 9.1 : Upload atau mengambil foto
render_page_heading(
    "Tahap 9 · Dokumentasi foto",
    "Photo Documentation",
    "Simpan dokumentasi dengan titik terkait, waktu, koordinat opsional, dan caption.",
)
points = fetch_all("observation_points")
point_by_id = {point["id"]: point for point in points}
point_labels = {None: "Tidak ditautkan"}
point_labels.update({
    point["id"]: f'{point["code"]} · {point.get("latitude") or "tanpa koordinat"}'
    for point in points
})

with st.form("photo_metadata_form"):
    selected_point_id = st.selectbox(
        "Titik pengamatan terkait",
        options=[None] + [point["id"] for point in points],
        format_func=lambda value: point_labels[value],
    )
    caption = st.text_input("Keterangan foto")
    coordinates = st.columns(2)
    with coordinates[0]:
        latitude_text = st.text_input(
            "Latitude foto (opsional)",
            value=str(st.session_state.get("gps_latitude", "")),
        )
    with coordinates[1]:
        longitude_text = st.text_input(
            "Longitude foto (opsional)",
            value=str(st.session_state.get("gps_longitude", "")),
        )
    save_metadata = st.form_submit_button("Terapkan metadata")
if save_metadata:
    st.session_state["photo_metadata"] = {
        "point_id": selected_point_id,
        "caption": caption.strip(),
        "latitude": float(latitude_text) if latitude_text.strip() else None,
        "longitude": float(longitude_text) if longitude_text.strip() else None,
    }
    if (latitude_text.strip() == "") != (longitude_text.strip() == ""):
        st.error("Latitude dan longitude foto harus diisi bersama.")
    elif latitude_text.strip():
        try:
            validate_coordinates(
                float(latitude_text),
                float(longitude_text),
            )
            st.success("Metadata foto siap diterapkan pada foto berikutnya.")
        except ValueError as error:
            st.error(str(error))
    else:
        st.success("Metadata foto siap diterapkan.")

photo_metadata = st.session_state.get(
    "photo_metadata",
    {"point_id": None, "caption": "", "latitude": None, "longitude": None},
)
upload_column, camera_column = st.columns(2)
with upload_column:
    uploaded_file = st.file_uploader(
        "Pilih foto dari perangkat",
        type=["jpg", "jpeg", "png", "webp"],
        key="photo_upload",
    )
with camera_column:
    camera_file = st.camera_input("Ambil foto dengan kamera perangkat", key="photo_camera")

photo_source = camera_file or uploaded_file
if photo_source:
    st.image(photo_source.getvalue(), caption=photo_metadata["caption"] or photo_source.name, width=320)
    if st.button("Simpan foto ke database lokal", type="primary"):
        try:
            photo_lat = photo_metadata.get("latitude")
            photo_lon = photo_metadata.get("longitude")
            if photo_lat is not None and photo_lon is not None:
                validate_coordinates(float(photo_lat), float(photo_lon))
            point = point_by_id.get(photo_metadata.get("point_id"))
            if photo_lat is None and point:
                photo_lat = point.get("latitude")
                photo_lon = point.get("longitude")
            save_photo({
                "point_id": photo_metadata.get("point_id"),
                "file_name": photo_source.name or "kamera.jpg",
                "mime_type": photo_source.type or "image/jpeg",
                "image_data": photo_source.getvalue(),
                "caption": photo_metadata.get("caption", ""),
                "latitude": photo_lat,
                "longitude": photo_lon,
                "captured_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            })
            st.success("Foto tersimpan di SQLite lokal.")
            st.rerun()
        except (ValueError, TypeError) as error:
            st.error(f"Metadata foto tidak valid: {error}")

# AKHIR TAHAP 9.1 : Upload atau mengambil foto


# TAHAP 9.2 : Galeri dan penghapusan foto
st.divider()
st.subheader("Galeri dokumentasi")
photos = fetch_all("photos")
if not photos:
    st.info("Belum ada foto tersimpan.")
else:
    for start in range(0, len(photos), 3):
        image_columns = st.columns(3)
        for column, photo in zip(image_columns, photos[start:start + 3]):
            with column:
                point = point_by_id.get(photo.get("point_id"))
                label = (
                    f'{point["code"]} · {photo.get("caption") or photo["file_name"]}'
                    if point else photo.get("caption") or photo["file_name"]
                )
                st.image(photo["image_data"], caption=label, use_container_width=True)
                st.caption(
                    f'{photo["captured_at"]} · '
                    f'{photo.get("latitude") if photo.get("latitude") is not None else "Koordinat tidak tersedia"}'
                )
                if st.button("Hapus foto", key=f"delete_photo_{photo['id']}"):
                    delete_photo(photo["id"])
                    st.success("Foto dihapus.")
                    st.rerun()

# AKHIR TAHAP 9.2 : Galeri dan penghapusan foto

# AKHIR TAHAP 9 : PHOTO DOCUMENTATION
