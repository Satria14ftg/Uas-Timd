"""
GEOLOGIC — persistence layer
Tahap 2: Database SQLite dan manajemen data.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator


# ============================================================
# TAHAP 2 : DATABASE DAN MANAJEMEN DATA
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIRECTORY = PROJECT_ROOT / "data"
DATABASE_PATH = DATA_DIRECTORY / "geologic.db"


# TAHAP 2.1 : Koneksi database
def get_connection() -> sqlite3.Connection:
    """Membuka koneksi SQLite dan mengaktifkan foreign key."""
    DATA_DIRECTORY.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


@contextmanager
def connection_scope() -> Iterator[sqlite3.Connection]:
    """Menjamin transaksi selesai dan koneksi SQLite selalu ditutup."""
    connection = get_connection()
    try:
        with connection:
            yield connection
    finally:
        connection.close()


# AKHIR TAHAP 2.1 : Koneksi database


# TAHAP 2.2 : Pembuatan tabel
def initialize_database() -> None:
    """Membuat tabel data lapangan secara idempoten."""
    schema = """
    CREATE TABLE IF NOT EXISTS observation_points (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT NOT NULL UNIQUE,
        latitude REAL,
        longitude REAL,
        elevation REAL,
        observed_at TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS outcrop_descriptions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        observation_id INTEGER UNIQUE,
        lithology TEXT,
        color TEXT,
        texture TEXT,
        rock_structure TEXT,
        mineral_composition TEXT,
        condition TEXT,
        description TEXT,
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (observation_id) REFERENCES observation_points(id)
            ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS geological_structures (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT NOT NULL UNIQUE,
        point_id INTEGER,
        structure_type TEXT NOT NULL,
        strike REAL,
        dip REAL,
        dip_direction REAL,
        trend REAL,
        plunge REAL,
        rake REAL,
        azimuth REAL,
        kinematic_sense TEXT,
        description TEXT,
        latitude REAL,
        longitude REAL,
        photo_id INTEGER,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (point_id) REFERENCES observation_points(id)
            ON DELETE SET NULL,
        FOREIGN KEY (photo_id) REFERENCES photos(id)
            ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS photos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        point_id INTEGER,
        file_name TEXT NOT NULL,
        mime_type TEXT NOT NULL,
        image_data BLOB NOT NULL,
        caption TEXT,
        latitude REAL,
        longitude REAL,
        captured_at TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (point_id) REFERENCES observation_points(id)
            ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS georeferenced_maps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        file_path TEXT NOT NULL,
        crs TEXT,
        bounds_json TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """
    with connection_scope() as connection:
        connection.executescript(schema)
        structure_columns = {
            row["name"] for row in connection.execute(
                "PRAGMA table_info(geological_structures)",
            ).fetchall()
        }
        for column, sql_type in (
            ("latitude", "REAL"),
            ("longitude", "REAL"),
            ("photo_id", "INTEGER"),
        ):
            if column not in structure_columns:
                connection.execute(
                    f"ALTER TABLE geological_structures ADD COLUMN {column} {sql_type}",
                )


# AKHIR TAHAP 2.2 : Pembuatan tabel


# TAHAP 2.3 : Fungsi penyimpanan dan perubahan data
def _insert_record(
    table: str,
    values: dict[str, Any],
    allowed_tables: dict[str, tuple[str, ...]],
    record_id: int | None = None,
) -> int:
    """Menyimpan satu baris ke tabel yang telah masuk daftar aman."""
    if table not in allowed_tables:
        raise ValueError(f"Tabel tidak diizinkan: {table}")
    columns = allowed_tables[table]
    clean_values = {key: value for key, value in values.items() if key in columns}
    if not clean_values:
        raise ValueError("Tidak ada kolom yang dapat disimpan.")

    with connection_scope() as connection:
        if record_id is not None:
            assignments = ", ".join(f"{key} = ?" for key in clean_values)
            connection.execute(
                f"UPDATE {table} SET {assignments} WHERE id = ?",
                (*clean_values.values(), record_id),
            )
            return record_id

        names = ", ".join(clean_values)
        placeholders = ", ".join("?" for _ in clean_values)
        cursor = connection.execute(
            f"INSERT INTO {table} ({names}) VALUES ({placeholders})",
            tuple(clean_values.values()),
        )
        return int(cursor.lastrowid)


OBSERVATION_COLUMNS = (
    "code", "latitude", "longitude", "elevation", "observed_at",
)
OUTCROP_COLUMNS = (
    "observation_id", "lithology", "color", "texture", "rock_structure",
    "mineral_composition", "condition", "description", "notes",
)
STRUCTURE_COLUMNS = (
    "code", "point_id", "structure_type", "strike", "dip", "dip_direction",
    "trend", "plunge", "rake", "azimuth", "kinematic_sense", "description",
    "latitude", "longitude", "photo_id",
)
PHOTO_COLUMNS = (
    "point_id", "file_name", "mime_type", "image_data", "caption",
    "latitude", "longitude", "captured_at",
)
MAP_COLUMNS = ("name", "file_path", "crs", "bounds_json")


def save_observation(values: dict[str, Any], record_id: int | None = None) -> int:
    """Menambahkan atau memperbarui titik pengamatan."""
    return _insert_record(
        "observation_points", values, {"observation_points": OBSERVATION_COLUMNS},
        record_id,
    )


def save_outcrop(values: dict[str, Any], record_id: int | None = None) -> int:
    """Menambahkan atau memperbarui deskripsi singkapan."""
    return _insert_record(
        "outcrop_descriptions", values, {"outcrop_descriptions": OUTCROP_COLUMNS},
        record_id,
    )


def save_structure(values: dict[str, Any], record_id: int | None = None) -> int:
    """Menambahkan atau memperbarui data struktur geologi."""
    return _insert_record(
        "geological_structures", values, {"geological_structures": STRUCTURE_COLUMNS},
        record_id,
    )


def save_photo(values: dict[str, Any]) -> int:
    """Menyimpan berkas foto beserta metadata ke SQLite."""
    return _insert_record("photos", values, {"photos": PHOTO_COLUMNS})


def save_map(values: dict[str, Any]) -> int:
    """Menyimpan metadata peta georeferensi."""
    return _insert_record("georeferenced_maps", values, {"georeferenced_maps": MAP_COLUMNS})


# AKHIR TAHAP 2.3 : Fungsi penyimpanan dan perubahan data


# TAHAP 2.4 : Fungsi pengambilan dan penghapusan data
def fetch_all(table: str) -> list[dict[str, Any]]:
    """Membaca semua baris dari salah satu tabel data yang diizinkan."""
    allowed_tables = {
        "observation_points", "outcrop_descriptions", "geological_structures",
        "photos", "georeferenced_maps",
    }
    if table not in allowed_tables:
        raise ValueError(f"Tabel tidak diizinkan: {table}")
    with connection_scope() as connection:
        rows = connection.execute(f"SELECT * FROM {table} ORDER BY id DESC").fetchall()
    return [dict(row) for row in rows]


def fetch_joined_observations(search: str = "") -> list[dict[str, Any]]:
    """Membaca titik pengamatan bersama deskripsi singkapannya."""
    query = """
        SELECT p.*, o.id AS outcrop_id, o.lithology, o.color, o.texture,
               o.rock_structure, o.mineral_composition, o.condition,
               o.description, o.notes
        FROM observation_points AS p
        LEFT JOIN outcrop_descriptions AS o ON o.observation_id = p.id
    """
    parameters: tuple[Any, ...] = ()
    if search.strip():
        query += " WHERE p.code LIKE ? OR o.lithology LIKE ? OR o.description LIKE ?"
        pattern = f"%{search.strip()}%"
        parameters = (pattern, pattern, pattern)
    query += " ORDER BY p.id DESC"
    with connection_scope() as connection:
        rows = connection.execute(query, parameters).fetchall()
    return [dict(row) for row in rows]


def fetch_photo(photo_id: int) -> dict[str, Any] | None:
    """Membaca satu foto termasuk data biner untuk ditampilkan atau diunduh."""
    with connection_scope() as connection:
        row = connection.execute(
            "SELECT * FROM photos WHERE id = ?", (photo_id,),
        ).fetchone()
    return dict(row) if row else None


def delete_record(table: str, record_id: int) -> None:
    """Menghapus satu record dari tabel yang telah masuk daftar aman."""
    allowed_tables = {
        "observation_points", "outcrop_descriptions", "geological_structures",
        "photos", "georeferenced_maps",
    }
    if table not in allowed_tables:
        raise ValueError(f"Tabel tidak diizinkan: {table}")
    with connection_scope() as connection:
        connection.execute(f"DELETE FROM {table} WHERE id = ?", (record_id,))


def dashboard_counts() -> dict[str, int]:
    """Mengambil jumlah titik, singkapan, struktur, dan foto untuk dashboard."""
    with connection_scope() as connection:
        return {
            "observations": connection.execute(
                "SELECT COUNT(*) FROM observation_points",
            ).fetchone()[0],
            "outcrops": connection.execute(
                "SELECT COUNT(*) FROM outcrop_descriptions",
            ).fetchone()[0],
            "structures": connection.execute(
                "SELECT COUNT(*) FROM geological_structures",
            ).fetchone()[0],
            "photos": connection.execute(
                "SELECT COUNT(*) FROM photos",
            ).fetchone()[0],
        }


def recent_activity(limit: int = 8) -> list[dict[str, Any]]:
    """Mengambil aktivitas titik pengamatan terbaru."""
    with connection_scope() as connection:
        rows = connection.execute(
            """
            SELECT code, observed_at AS activity_time, 'Titik pengamatan' AS activity_type
            FROM observation_points
            UNION ALL
            SELECT code, created_at AS activity_time, structure_type AS activity_type
            FROM geological_structures
            ORDER BY activity_time DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def delete_photo(photo_id: int) -> None:
    """Menghapus foto berdasarkan identitasnya."""
    delete_record("photos", photo_id)


def delete_map(map_id: int) -> None:
    """Menghapus metadata peta berdasarkan identitasnya."""
    delete_record("georeferenced_maps", map_id)


# AKHIR TAHAP 2.4 : Fungsi pengambilan dan penghapusan data

# AKHIR TAHAP 2 : DATABASE DAN MANAJEMEN DATA
