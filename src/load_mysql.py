"""Optional MySQL loader. Run schema SQL first; refuses a non-empty table."""
import argparse
import csv
import getpass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def main():
    import mysql.connector
    parser = argparse.ArgumentParser()
    parser.add_argument("--user", default="root")
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=3306)
    args = parser.parse_args()
    conn = mysql.connector.connect(user=args.user, host=args.host, port=args.port,
                                    password=getpass.getpass("MySQL password: "),
                                    database="retail_portfolio")
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM fact_transactions")
        fact_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM dim_date")
        if fact_count or cursor.fetchone()[0]:
            raise RuntimeError("Table is not empty. Use a fresh project database or explicitly clear it yourself.")
        path = ROOT / "data/processed/fact_transactions.csv"
        with path.open(encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            columns = next(reader)
            expected = ["line_id","invoice_no","stock_code","description","quantity","invoice_date",
                        "date","month","unit_price_1e4","customer_id","country","line_type",
                        "cancel_flag","value_1e4","high_value_flag"]
            if columns != expected:
                raise ValueError("Unexpected CSV schema")
            query = "INSERT INTO fact_transactions (" + ",".join(f"`{c}`" for c in columns) + ") VALUES (" + ",".join(["%s"]*len(columns)) + ")"
            batch = []
            inserted = 0
            for row in reader:
                batch.append(tuple(v if v != "" else None for v in row))
                if len(batch) == 5000:
                    cursor.executemany(query, batch)
                    inserted += len(batch)
                    batch.clear()
            if batch:
                cursor.executemany(query,batch)
                inserted += len(batch)
        cursor.execute("SELECT COUNT(*) FROM fact_transactions")
        assert cursor.fetchone()[0] == inserted
        with (ROOT/"data/processed/dim_date.csv").open(encoding="utf-8",newline="") as f:
            reader = csv.reader(f)
            if next(reader) != ["date","year","month_number","month"]:
                raise ValueError("Unexpected date dimension schema")
            dates = list(reader)
            cursor.executemany("INSERT INTO dim_date (`date`,`year`,month_number,`month`) VALUES (%s,%s,%s,%s)", dates)
        conn.commit()
        print(f"Loaded {inserted:,} validated lines into MySQL.")
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    main()
