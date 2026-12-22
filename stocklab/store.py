"""Step 2: load the prices into DuckDB and run the SQL files in order."""
import duckdb
import pandas as pd

from .config import DB, RAW, SQL


def build(raw: pd.DataFrame, con: duckdb.DuckDBPyConnection) -> None:
    con.register("raw_frame", raw)
    con.execute("create or replace table raw as select * replace (date::date as date) from raw_frame")
    for file in sorted(SQL.glob("*.sql")):
        con.execute(file.read_text(encoding="utf-8"))


def main() -> duckdb.DuckDBPyConnection:
    files = sorted(RAW.glob("*.csv"))
    if not files:
        raise SystemExit("No data yet. Run: python -m stocklab fetch")
    con = duckdb.connect(str(DB))
    build(pd.concat([pd.read_csv(f) for f in files], ignore_index=True), con)
    return con
