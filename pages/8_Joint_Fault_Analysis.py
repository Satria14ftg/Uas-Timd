"""
GEOLOGIC page: Joint & Fault Analysis
Tahap 11–12: Orientasi kekar/sesar dan visualisasi awal.
"""

import pandas as pd
import streamlit as st

from database import fetch_all
from utils.geological_calculation import classify_fault, group_joint_strikes
from utils.stereonet import make_rosette, make_stereonet
from utils.ui import render_page_heading


# ============================================================
# TAHAP 11 : ANALISIS KEKAR DAN SESAR
# ============================================================

# TAHAP 11.1 : Pengelompokan orientasi kekar
render_page_heading(
    "Tahap 11 · Analisis struktur",
    "Joint & Fault Analysis",
    "Eksplorasi set kekar dan indikasi kinematik sesar; seluruh hasil perlu diverifikasi.",
)
structures = fetch_all("geological_structures")
joints = [
    item for item in structures
    if item["structure_type"] == "Joint" and item.get("strike") is not None
]
faults = [item for item in structures if item["structure_type"] == "Fault"]
tolerance = st.slider("Toleransi pengelompokan strike (derajat)", 5, 30, 15)

if joints:
    joint_strikes = [float(item["strike"]) for item in joints]
    groups = group_joint_strikes(joint_strikes, tolerance=float(tolerance))
    st.subheader("Orientasi set kekar")
    group_frame = pd.DataFrame([
        {
            "Set": f"J{index + 1}",
            "Strike rerata (°)": group["mean_strike"],
            "Jumlah pengukuran": group["count"],
            "Perkiraan persentase": round(group["count"] / len(joints) * 100, 1),
        }
        for index, group in enumerate(groups)
    ])
    st.dataframe(group_frame, use_container_width=True, hide_index=True)
    plot_columns = st.columns(2)
    with plot_columns[0]:
        st.image(make_rosette(joint_strikes), caption="Diagram roset strike kekar")
    with plot_columns[1]:
        joint_dips = [float(item.get("dip") or 0) for item in joints]
        st.image(
            make_stereonet(joint_strikes, joint_dips),
            caption="Stereonet hemisfer bawah, pole bidang",
        )
    st.caption(
        "Pengelompokan menggunakan jarak azimuth modulo 180° dengan rata-rata sirkular. "
        "Jumlah set dan ambang toleransi bersifat eksploratif."
    )
else:
    st.info("Belum ada data Joint dengan strike. Tambahkan pada halaman Geological Structures.")

# AKHIR TAHAP 11.1 : Pengelompokan orientasi kekar


# TAHAP 11.2 : Interpretasi sesar berbasis kinematika
st.divider()
st.subheader("Interpretasi awal sesar")
st.markdown(
    "Strike dan dip saja **tidak dapat menentukan jenis sesar**. Klasifikasi awal di bawah "
    "memerlukan rake dan sense of slip. Tanpa data tersebut, status tetap sementara."
)
if faults:
    fault_rows = []
    for fault in faults:
        result = classify_fault(
            fault.get("rake"),
            fault.get("kinematic_sense"),
        )
        fault_rows.append({
            "Kode": fault["code"],
            "Strike": fault.get("strike"),
            "Dip": fault.get("dip"),
            "Rake": fault.get("rake"),
            "Sense of slip": fault.get("kinematic_sense") or "Belum diketahui",
            "Interpretasi": result["classification"],
            "Dasar": result["basis"],
        })
    st.dataframe(pd.DataFrame(fault_rows), use_container_width=True, hide_index=True)
else:
    st.info("Belum ada pengukuran struktur bertipe Fault.")

st.markdown("#### Konteks tegasan Anderson (opsional)")
st.caption("Masukkan trend/plunge hasil inversi tegasan independen. Sumbu yang plunging ≥75° dianggap mendekati vertikal.")
stress_columns = st.columns(3)
stress_orientations = {}
for column, (axis_name, axis_label) in zip(
    stress_columns,
    [("sigma1", "σ1 maksimum"), ("sigma2", "σ2 menengah"), ("sigma3", "σ3 minimum")],
):
    with column:
        stress_plunge = st.number_input(
            f"Plunge {axis_label} (°)",
            min_value=0.0,
            max_value=90.0,
            value=0.0,
            key=f"stress_plunge_{axis_name}",
        )
        stress_trend = st.number_input(
            f"Trend {axis_label} (°)",
            min_value=0.0,
            max_value=360.0,
            value=0.0,
            key=f"stress_trend_{axis_name}",
        )
    stress_orientations[axis_name] = (stress_trend, stress_plunge)

vertical_axes = [
    name for name, (_, plunge) in stress_orientations.items() if plunge >= 75
]
if len(vertical_axes) == 1:
    anderson_interpretation = {
        "sigma1": "Indikasi rezim normal (σ1 mendekati vertikal).",
        "sigma2": "Indikasi rezim mendatar / strike-slip (σ2 mendekati vertikal).",
        "sigma3": "Indikasi rezim naik / reverse (σ3 mendekati vertikal).",
    }
    st.info(
        f"{anderson_interpretation[vertical_axes[0]]} "
        "Interpretasi berdasarkan orientasi tegasan yang dimasukkan pengguna; "
        "verifikasi orthogonalitas dan asumsi Anderson."
    )
elif len(vertical_axes) > 1:
    st.warning("Data tegasan tidak konsisten: lebih dari satu sumbu plunging ≥75°.")
else:
    st.caption(
        "Belum ada sumbu tegasan yang mendekati vertikal. Klasifikasi Anderson tidak diberikan."
    )

# AKHIR TAHAP 11.2 : Interpretasi sesar berbasis kinematika


# ============================================================
# TAHAP 12 : VISUALISASI DATA GEOLOGI
# ============================================================

# TAHAP 12.1 : Ringkasan visual jenis struktur
st.divider()
st.subheader("Ringkasan pengukuran struktur")
if structures:
    structure_counts = (
        pd.DataFrame(structures)["structure_type"]
        .value_counts()
        .rename_axis("Jenis struktur")
        .rename("Jumlah data")
    )
    st.bar_chart(structure_counts, color="#377b59")
else:
    st.info("Grafik distribusi akan tersedia setelah data struktur dicatat.")

# AKHIR TAHAP 12.1 : Ringkasan visual jenis struktur

# AKHIR TAHAP 11–12 : ANALISIS DAN VISUALISASI STRUKTUR
