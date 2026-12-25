"""DuckDB scans for the offline trainer, adapted from stip_firebase."""
import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb


COLUMNS = ("city", "detid", "day", "interval", "flow", "speed", "error")


@contextmanager
def session():
    with TemporaryDirectory(prefix="stip-query-") as spill:
        config = {"threads": 2, "memory_limit": "512MB", "temp_directory": spill,
                  "preserve_insertion_order": False}
        with duckdb.connect(":memory:", config=config) as con:
            yield con


def source_query(con, path, sep=None):
    src = Path(path).resolve(strict=True)
    if not src.is_file() or any(ch in str(src) for ch in "*?[]"):
        raise ValueError("Choose a single local file without glob characters.")
    params = [str(src)]
    if src.suffix.lower() == ".parquet":
        scan = "read_parquet(?, hive_partitioning=false)"
    elif src.suffix.lower() == ".csv":
        options = "header=true, all_varchar=true, hive_partitioning=false"
        if sep is not None:
            if len(sep) != 1:
                raise ValueError("Choose a one-character delimiter.")
            options += ", delim=?"
            params.append(sep)
        scan = f"read_csv(?, {options})"
    else:
        raise ValueError("Select a .csv or .parquet file.")

    desc = con.execute("SELECT * FROM " + scan + " LIMIT 0", params).description
    names = {col[0].strip().lower(): col[0] for col in desc}
    if not set(COLUMNS).issubset(names) or len(names) != len(desc):
        raise ValueError("Check the delimiter and source columns. Expected " + ", ".join(COLUMNS))
    cols = []
    for col in COLUMNS:
        label = names[col].replace('"', '""')
        cols.append(f"""COALESCE(CAST("{label}" AS VARCHAR), '') AS "{col}" """)
    return "SELECT " + ", ".join(cols) + " FROM " + scan, params


def profile(path, sep=None, city=None):
    """Rank city/detector pairs by the number of rows with usable flow and speed."""
    with session() as con:
        src, params = source_query(con, path, sep)
        clause = ""
        if city is not None:
            clause = "AND city = ?"
            params.append(city)
        return con.execute(f"""
            WITH source_data AS ({src}), numeric_data AS (
                SELECT city, detid, TRY_CAST(flow AS DOUBLE) AS f,
                       TRY_CAST(speed AS DOUBLE) AS v FROM source_data
            )
            SELECT city, detid, count(*) AS paired_rows FROM numeric_data
            WHERE isfinite(f) AND isfinite(v) AND f >= 0 AND v >= 0
              AND trim(city) <> '' AND trim(detid) <> '' {clause}
            GROUP BY city, detid
            ORDER BY paired_rows DESC, city, detid LIMIT 15
        """, params).fetchall()


def select_detector(path, city, detector, sep=None, export=None):
    """Filter in DuckDB. Retain raw measurements, identifiers and quality flags."""
    with session() as con:
        src, params = source_query(con, path, sep)
        query = f"SELECT * FROM ({src}) t WHERE city = ? AND detid = ?"
        params.extend([city, detector])
        if export is None:
            frame = con.execute(query, params).fetchdf()
            if frame.empty:
                raise ValueError("No match. Check the city and detector, including leading zeros.")
            return frame
        out = Path(export).resolve()
        if out.suffix.lower() != ".parquet" or out.exists():
            raise ValueError("Choose a new .parquet output file.")
        out.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix="stip-export-", dir=out.parent) as tmp:
            staged = Path(tmp) / "detector.parquet"
            n = con.execute(f"COPY ({query}) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)",
                            [*params, str(staged)]).fetchone()[0]
            if n < 1:
                raise ValueError("No matching observations to export.")
            # Publish a complete file, without overwriting another concurrent export.
            os.link(staged, out)
        return n
