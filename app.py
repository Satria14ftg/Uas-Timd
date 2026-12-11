"""
GEOLOGIC — Geological Field Mapping Application
Tahap 1: Inisialisasi aplikasi dan dashboard utama.
"""

from datetime import datetime
import base64
from pathlib import Path

import streamlit as st
import pandas as pd

from database import (
    dashboard_counts,
    fetch_all,
    fetch_joined_observations,
    initialize_database,
    recent_activity,
)
from utils.mapping import create_field_map


# ============================================================
# TAHAP 1 : INISIALISASI APLIKASI
# ============================================================

# TAHAP 1.1 : Konfigurasi halaman
st.set_page_config(
    page_title="GEOLOGIC | Field Mapping",
    page_icon="⛰️",
    layout="wide",
    initial_sidebar_state="auto",
)


# TAHAP 1.2 : Gaya visual aplikasi
def apply_app_styles() -> None:
    """Menerapkan tema visual GEOLOGIC pada komponen Streamlit."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

        :root {
            --geo-green: #153d32;
            --geo-green-light: #245b47;
            --geo-orange: #e99a46;
            --geo-ink: #263a31;
            --geo-muted: #829087;
            --geo-line: #e8eeea;
            --geo-background: #f5f7f5;
        }
        html, body, [class*="css"] {
            font-family: 'DM Sans', sans-serif;
        }
        .stApp {
            background: var(--geo-background);
            color: var(--geo-ink);
        }
        [data-testid="stHeader"] {
            background: rgba(245, 247, 245, 0.94);
        }
        [data-testid="stSidebar"] {
            background: var(--geo-green);
            border-right: 1px solid rgba(255,255,255,.08);
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] span {
            color: #d7e4dc;
        }
        [data-testid="stSidebar"] [data-testid="stRadio"] label {
            color: #d7e4dc;
        }
        [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
            color: #ffffff;
        }
        .geo-brand {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 8px 0 22px;
        }
        .geo-brand-mark {
            height: 42px;
            width: 42px;
            display: grid;
            place-items: center;
            border: 1px solid rgba(255,255,255,.18);
            border-radius: 12px;
            color: #f0a750;
            background: rgba(255,255,255,.07);
            font-size: 23px;
        }
        .geo-brand-mark img {
            width: 31px;
            height: 31px;
            object-fit: cover;
            border-radius: 8px;
        }
        .geo-brand-name {
            color: #ffffff;
            font: 800 17px 'Manrope', sans-serif;
            letter-spacing: 1.7px;
            line-height: 1.2;
        }
        .geo-brand-caption {
            color: #a7bdb0;
            font-size: 9px;
            letter-spacing: 1.45px;
            margin-top: 4px;
        }
        .geo-sidebar-label {
            color: #92aa9b;
            font-size: 9px;
            font-weight: 700;
            letter-spacing: 1.4px;
            margin: 18px 0 8px;
        }
        .geo-sidebar-project {
            border: 1px solid rgba(255,255,255,.12);
            border-radius: 10px;
            background: rgba(255,255,255,.06);
            color: #eff5f0;
            padding: 11px 12px;
            font-size: 11px;
            line-height: 1.55;
        }
        .geo-sidebar-project span {
            color: #a6b9ad !important;
            font-size: 9px;
        }
        .geo-sidebar-status {
            display: flex;
            align-items: center;
            gap: 8px;
            border: 1px solid rgba(255,255,255,.12);
            border-radius: 9px;
            color: #c9d8cf;
            padding: 10px 11px;
            font-size: 10px;
            margin-top: 22px;
        }
        .geo-status-dot {
            height: 7px;
            width: 7px;
            border-radius: 50%;
            background: #eaa04d;
            box-shadow: 0 0 0 4px rgba(234,160,77,.14);
        }
        .geo-hero {
            position: relative;
            overflow: hidden;
            min-height: 205px;
            display: flex;
            align-items: center;
            border-radius: 15px;
            padding: 27px 32px;
            color: #ffffff;
            background: linear-gradient(112deg, #173f33 0%, #205441 70%, #26513f 100%);
        }
        .geo-hero-copy {
            position: relative;
            z-index: 1;
            max-width: 650px;
        }
        .geo-eyebrow {
            color: #98a69e;
            font-size: 9px;
            font-weight: 700;
            letter-spacing: 1.35px;
        }
        .geo-eyebrow-light {
            color: #b6cabc;
        }
        .geo-hero h1 {
            color: #ffffff;
            font: 700 26px 'Manrope', sans-serif;
            letter-spacing: -.7px;
            margin: 10px 0 7px;
        }
        .geo-hero p {
            color: #c3d1c8;
            font-size: 11px;
            line-height: 1.65;
            margin: 0;
            max-width: 510px;
        }
        .geo-hero-orbit {
            position: absolute;
            top: -72px;
            right: 20px;
            height: 285px;
            width: 285px;
            border: 1px solid rgba(231,241,233,.10);
            border-radius: 48% 52% 47% 53%;
            transform: rotate(28deg);
        }
        .geo-hero-orbit::before, .geo-hero-orbit::after {
            content: '';
            position: absolute;
            inset: 20px;
            border: 1px solid rgba(231,241,233,.10);
            border-radius: inherit;
        }
        .geo-hero-orbit::after { inset: 42px; }
        .geo-hero-compass {
            position: absolute;
            right: 109px;
            top: 61px;
            display: grid;
            place-items: center;
            height: 74px;
            width: 74px;
            border: 1px solid rgba(237,164,76,.45);
            border-radius: 50%;
            color: #efa84f;
            background: rgba(255,255,255,.035);
            font-size: 33px;
        }
        .geo-stat {
            min-height: 105px;
            border: 1px solid var(--geo-line);
            border-radius: 11px;
            background: #ffffff;
            padding: 15px 15px 12px;
        }
        .geo-stat-top {
            display: flex;
            align-items: center;
            gap: 9px;
        }
        .geo-stat-icon {
            display: grid;
            place-items: center;
            width: 32px;
            height: 32px;
            border-radius: 9px;
            font-size: 16px;
        }
        .geo-stat-label {
            color: #78867e;
            font-size: 9px;
        }
        .geo-stat-value {
            color: var(--geo-ink);
            font: 800 23px 'Manrope', sans-serif;
            margin-top: 8px;
            line-height: 1;
        }
        .geo-stat-note {
            color: #9aa59e;
            font-size: 8px;
            margin-top: 5px;
        }
        .geo-panel {
            border: 1px solid var(--geo-line);
            border-radius: 11px;
            background: #ffffff;
            padding: 17px;
        }
        .geo-panel-title {
            color: #293d32;
            font: 700 14px 'Manrope', sans-serif;
            margin: 5px 0 0;
        }
        .geo-map-preview {
            position: relative;
            height: 205px;
            overflow: hidden;
            border-radius: 8px;
            margin-top: 14px;
            background-color: #edf2eb;
            background-image:
                linear-gradient(34deg, transparent 46%, rgba(205,183,131,.40) 47%, rgba(205,183,131,.40) 48%, transparent 49%),
                linear-gradient(145deg, transparent 39%, rgba(255,255,255,.88) 40%, rgba(255,255,255,.88) 41%, transparent 42%),
                linear-gradient(82deg, transparent 67%, rgba(199,216,198,.8) 68%, rgba(199,216,198,.8) 74%, transparent 75%),
                repeating-linear-gradient(15deg, transparent 0, transparent 22px, rgba(255,255,255,.28) 23px, rgba(255,255,255,.28) 24px);
        }
        .geo-map-label {
            position: absolute;
            top: 12px;
            left: 12px;
            border: 1px solid rgba(255,255,255,.85);
            border-radius: 6px;
            background: rgba(255,255,255,.9);
            color: #748078;
            padding: 6px 8px;
            font-size: 8px;
        }
        .geo-map-center {
            position: absolute;
            left: 51%;
            top: 48%;
            display: grid;
            place-items: center;
            width: 31px;
            height: 31px;
            border: 2px solid #fff;
            border-radius: 50% 50% 50% 0;
            background: #e99745;
            box-shadow: 0 2px 8px rgba(34,58,43,.23);
            color: #fff;
            font-size: 13px;
            transform: translate(-50%, -50%) rotate(-45deg);
        }
        .geo-map-center span { transform: rotate(45deg); }
        .geo-map-caption {
            position: absolute;
            right: 11px;
            bottom: 10px;
            border-radius: 5px;
            background: rgba(255,255,255,.88);
            color: #738078;
            padding: 5px 7px;
            font-size: 8px;
        }
        .geo-activity-item {
            display: flex;
            gap: 10px;
            border-bottom: 1px solid #eff2f0;
            padding: 11px 0;
        }
        .geo-activity-item:last-child { border-bottom: 0; }
        .geo-activity-icon {
            display: grid;
            place-items: center;
            flex: 0 0 29px;
            height: 29px;
            border-radius: 8px;
            background: #eaf3ed;
            color: #478363;
            font-size: 14px;
        }
        .geo-activity-copy strong {
            display: block;
            color: #415349;
            font-size: 9px;
            font-weight: 600;
        }
        .geo-activity-copy span {
            display: block;
            color: #9aa49d;
            font-size: 8px;
            margin-top: 4px;
        }
        .geo-empty {
            border: 1px dashed #dfe7e1;
            border-radius: 8px;
            color: #859188;
            font-size: 9px;
            line-height: 1.6;
            margin-top: 14px;
            padding: 17px;
            text-align: center;
        }
        .geo-footer {
            display: flex;
            justify-content: space-between;
            gap: 12px;
            border-top: 1px solid var(--geo-line);
            color: #98a29c;
            font-size: 8px;
            margin-top: 23px;
            padding: 13px 0 3px;
        }
        @media (max-width: 700px) {
            .geo-hero { min-height: 190px; padding: 22px 19px; }
            .geo-hero h1 { font-size: 21px; }
            .geo-hero p { max-width: 360px; }
            .geo-hero-orbit { right: -155px; opacity: .65; }
            .geo-hero-compass { right: 40px; opacity: .55; }
            .geo-footer { flex-direction: column; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# AKHIR TAHAP 1.2 : Gaya visual aplikasi


# TAHAP 1.3 : Sidebar navigasi
def render_sidebar() -> None:
    """Menampilkan identitas workspace dan navigasi tahap pertama."""
    logo_path = Path(__file__).resolve().parent / "assets" / "logo.png"
    from pathlib import Path
import base64

logo_path = Path(__file__).resolve().parent / "assets" / "logo.png"

if logo_path.is_file():
    logo_data = base64.b64encode(
        logo_path = Path(__file__).resolve().parent / "assets" / "logo.png"

if logo_path.is_file():
    from pathlib import Path
import base64

logo_path = Path(__file__).resolve().parent / "assets" / "logo.png"

if logo_path.is_file():
    logo_data = base64.b64encode(
       from pathlib import Path
import base64

logo_path = Path(__file__).resolve().parent / "assets" / "logo.png"

if logo_path.is_file():
    logo_data = base64.b64encode(
        from pathlib import Path
import base64

logo_path = Path(__file__).resolve().parent / "assets" / "logo.png"

if logo_path.is_file():
    logo_data = base64.b64encode(
        from pathlib import Path
import base64

logo_path = Path(__file__).resolve().parent / "assets" / "logo.png"

if logo_path.is_file():
    logo_data = base64.b64encode(
        from pathlib import Path
import base64

logo_path = Path(__file__).resolve().parent / "assets" / "logo.png"

if logo_path.is_file():
    logo_data = base64.b64encode(
        lfrom pathlib import Path
import base64

logo_path = Path(__file__).resolve().parent / "assets" / "logo.png"

if logo_path.is_file():
    logo_data = base64.b64encode(
        from pathlib import Path
import base64

logo_path = Path(__file__).resolve().parent / "assets" / "logo.png"

if logo_path.is_file():
    logo_data = base64.b64encode(
        from pathlib import Path
import base64

logo_path = Path(__file__).resolve().parent / "assets" / "logo.png"

if logo_path.is_file():
    logo_data = base64.b64encode(
        logo_path.read_bytes()
    ).decode("ascii")
else:
    logo_data = None
    st.warning("File logo tidak ditemukan: assets/logo.png")
    ).decode("ascii")
else:
    logo_data = None
    st.warning("File logo tidak ditemukan: assets/logo.png")
    ).decode("ascii")
else:
    logo_data = None
    st.warning("File logo tidak ditemukan: assets/logo.png")
    ).decode("ascii")
else:
    logo_data = None
    st.warning("File logo tidak ditemukan: assets/logo.png")
    ).decode("ascii")
else:
    logo_data = None
    st.warning("File logo tidak ditemukan: assets/logo.png")
    ).decode("ascii")
else:
    logo_data = None
    st.warning("File logo tidak ditemukan: assets/logo.png")
    ).decode("ascii")
else:
    logo_data = None
    st.warning("File logo tidak ditemukan: assets/logo.png")
    ).decode("ascii")
else:
    logo_data = None
    st.warning("File logo tidak ditemukan: assets/logo.png")
    ).decode("ascii")
else:
    logo_data = None
    st.warning("File logo tidak ditemukan: assets/logo.png")logo_path = Path(__file__).resolve().parent / "assets" / "logo.png"

if logo_path.is_file():
    logo_data = base64.b64encode(
        logo_path.read_bytes()
    ).decode("ascii")
else:
    logo_data = None
    st.warning("File logo tidak ditemukan: assets/logo.png")
    ).decode("ascii")
else:
    logo_data = None
    st.warning("File logo tidak ditemukan: assets/logo.png")
    with st.sidebar:
        st.markdown(
            f"""
            <div class="geo-brand">
                <div class="geo-brand-mark">
                    <img src="data:image/png;base64,{logo_data}" alt="GEOLOGIC">
                </div>
                <div>
                    <div class="geo-brand-name">GEOLOGIC</div>
                    <div class="geo-brand-caption">FIELD MAPPING</div>
                </div>
            </div>
            <div class="geo-sidebar-label">WORKSPACE</div>
            <div class="geo-sidebar-project">
                <strong>Proyek Pemetaan</strong><br>
                <span>Workspace lapangan · 2026</span>
            </div>
            <div class="geo-sidebar-label">MENU UTAMA</div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            """
            <div class="geo-sidebar-label">MODUL PEMETAAN</div>
            """,
            unsafe_allow_html=True,
        )
        st.caption("Pilih halaman dari menu navigasi Streamlit di atas.")
        st.markdown(
            """
            <div class="geo-sidebar-status">
                <span class="geo-status-dot"></span>
                <span>Mode lokal siap</span>
            </div>
            """,
            unsafe_allow_html=True,
        )


# AKHIR TAHAP 1.3 : Sidebar navigasi


# TAHAP 1.4 : Kartu statistik dashboard
def render_stat_card(icon: str, label: str, value: str, note: str, color: str) -> None:
    """Merender kartu statistik ringkas dengan warna ikon yang konsisten."""
    st.markdown(
        f"""
        <div class="geo-stat">
            <div class="geo-stat-top">
                <div class="geo-stat-icon" style="color:{color};background:{color}18">{icon}</div>
                <div class="geo-stat-label">{label}</div>
            </div>
            <div class="geo-stat-value">{value}</div>
            <div class="geo-stat-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# AKHIR TAHAP 1.4 : Kartu statistik dashboard


# TAHAP 1.5 : Konten dashboard utama
def render_dashboard() -> None:
    """Menampilkan dashboard GEOLOGIC berdasarkan data SQLite tersimpan."""
    counts = dashboard_counts()
    today = datetime.now().strftime("%d %B %Y")
    st.markdown(
        f"""
        <section class="geo-hero">
            <div class="geo-hero-copy">
                <div class="geo-eyebrow geo-eyebrow-light">● &nbsp; WORKSPACE PEMETAAN</div>
                <h1>Selamat datang di lapangan.</h1>
                <p>Ruang kerja pemetaan geologi untuk mengelola pengamatan dan memahami kondisi lapangan.
                Mulai dengan menyiapkan workspace pemetaan Anda.</p>
            </div>
            <div class="geo-hero-orbit"></div>
            <div class="geo-hero-compass">⌖</div>
        </section>
        """,
        unsafe_allow_html=True,
    )
    st.write("")

    statistic_columns = st.columns(4, gap="small")
    statistics = [
        ("📍", "Titik pengamatan", str(counts["observations"]), "Tersimpan di perangkat", "#367b59"),
        ("🪨", "Data singkapan", str(counts["outcrops"]), "Deskripsi tersimpan", "#c17b2e"),
        ("◈", "Struktur geologi", str(counts["structures"]), "Pengukuran tersimpan", "#547ba5"),
        ("▣", "Dokumentasi foto", str(counts["photos"]), "Foto lapangan", "#8067a4"),
    ]
    for column, statistic in zip(statistic_columns, statistics):
        with column:
            render_stat_card(*statistic)

    st.write("")
    map_column, activity_column = st.columns([1.55, 1], gap="medium")
    with map_column:
        st.markdown(
            """
            <div class="geo-panel">
                <div class="geo-eyebrow">RUANG KERJA PEMETAAN</div>
                <div class="geo-panel-title">Peta lokasi pengamatan</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        observations = fetch_joined_observations()
        field_map = create_field_map(observations)
        try:
            from streamlit_folium import st_folium

            st_folium(
                field_map,
                key="dashboard_field_map",
                height=220,
                use_container_width=True,
                returned_objects=[],
            )
        except ImportError:
            st.info("Peta interaktif tersedia setelah dependency tahap peta dipasang.")
    with activity_column:
        activities = recent_activity()
        st.markdown(
            """
            <div class="geo-panel">
                <div class="geo-eyebrow">RINGKASAN WORKSPACE</div>
                <div class="geo-panel-title">Aktivitas pemetaan</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if activities:
            for activity in activities:
                escaped_code = str(activity["code"]).replace("<", "&lt;").replace(">", "&gt;")
                escaped_type = str(activity["activity_type"]).replace("<", "&lt;").replace(">", "&gt;")
                st.markdown(
                    f"""
                    <div class="geo-activity-item">
                      <div class="geo-activity-icon">⌖</div>
                      <div class="geo-activity-copy">
                        <strong>{escaped_code} · {escaped_type}</strong>
                        <span>{activity["activity_time"]}</span>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.markdown(
                """
                <div class="geo-empty">
                    <div style="font-size:20px;margin-bottom:7px">◷</div>
                    Belum ada catatan kegiatan.<br>
                    Aktivitas akan muncul setelah data lapangan mulai dicatat.
                </div>
                """,
                unsafe_allow_html=True,
            )
        if st.button("＋  Tambah titik pengamatan", use_container_width=True):
            st.session_state["open_add_point"] = True
            st.switch_page("pages/2_Map_View.py")

    # TAHAP 12.1 : Grafik distribusi data lapangan
    observation_records = fetch_joined_observations()
    structure_records = fetch_all("geological_structures")
    chart_columns = st.columns(2, gap="medium")
    with chart_columns[0]:
        st.markdown('<div class="geo-eyebrow">LITOLOGI</div>', unsafe_allow_html=True)
        lithology_counts = pd.Series([
            row.get("lithology") or "Belum diklasifikasi"
            for row in observation_records
        ]).value_counts()
        if not lithology_counts.empty:
            st.bar_chart(lithology_counts, color="#377b59")
        else:
            st.caption("Grafik jenis batuan muncul setelah deskripsi singkapan disimpan.")
    with chart_columns[1]:
        st.markdown('<div class="geo-eyebrow">STRUKTUR GEOLOGI</div>', unsafe_allow_html=True)
        structure_counts = pd.Series([
            row.get("structure_type") or "Lainnya"
            for row in structure_records
        ]).value_counts()
        if not structure_counts.empty:
            st.bar_chart(structure_counts, color="#e99443")
        else:
            st.caption("Grafik struktur muncul setelah pengukuran dicatat.")
    # AKHIR TAHAP 12.1 : Grafik distribusi data lapangan

    st.write("")
    st.markdown(
        f"""
        <div class="geo-footer">
            <span>GEOLOGIC &nbsp;·&nbsp; GEOLOGICAL FIELD MAPPING APPLICATION</span>
            <span>TAHAP 1 · INISIALISASI &nbsp;|&nbsp; {today}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


# AKHIR TAHAP 1.5 : Konten dashboard utama


# TAHAP 1.6 : Menjalankan aplikasi
def main() -> None:
    """Menyiapkan gaya, navigasi, dan halaman dashboard GEOLOGIC."""
    initialize_database()
    pages = st.navigation(
        {
            "WORKSPACE": [
                st.Page(_render_dashboard_page, title="Dashboard", icon="🏠", default=True),
            ],
            "PEMETAAN LAPANGAN": [
                st.Page("pages/2_Map_View.py", title="Map View", icon="🗺️"),
                st.Page("pages/3_GPS_Compass.py", title="GPS & Compass", icon="🧭"),
                st.Page("pages/4_Strike_Dip.py", title="Strike & Dip", icon="📐"),
                st.Page("pages/5_Outcrop_Description.py", title="Outcrop Description", icon="🪨"),
                st.Page("pages/6_Photo_Documentation.py", title="Photo Documentation", icon="📷"),
                st.Page("pages/7_Geological_Structures.py", title="Geological Structures", icon="📐"),
                st.Page("pages/8_Joint_Fault_Analysis.py", title="Joint & Fault Analysis", icon="📊"),
                st.Page("pages/9_Georeferenced_Map.py", title="Georeferenced Map", icon="🌐"),
                st.Page("pages/10_Data_Management.py", title="Data Management", icon="🗂️"),
            ],
        }
    )
    apply_app_styles()
    render_sidebar()
    pages.run()


def _render_dashboard_page() -> None:
    """Merender halaman dashboard ketika dipilih dari navigasi utama."""
    render_dashboard()


if __name__ == "__main__":
    main()


# AKHIR TAHAP 1 : INISIALISASI APLIKASI DAN DASHBOARD
