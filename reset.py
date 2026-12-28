"""python reset.py: fresh tables, new keys, sample data. app.py does this by itself on the
first start; run it to start over."""
import os

import db
import sample
import signing


def reset(data):
    """Reset the data folder `data`. The rest of this program then uses that folder too."""
    os.environ["DUMROO_DATA_DIR"] = str(data)
    keys = {agent[0]: signing.new_key() for agent in sample.AGENTS}
    conn = db.connect()
    try:
        # Tables are emptied, not the file deleted: a server may have it open.
        with db.transaction(conn):
            for table in db.TABLES:
                conn.execute(f"DROP TABLE IF EXISTS {table}")
            db.create_tables(conn)
            sample.load(conn, {name: signing.public_text(key) for name, key in keys.items()})
            # Last step before saving, so a failure above leaves the old keys alone.
            for name, key in keys.items():
                signing.save_key(name, key)
    finally:
        conn.close()


if __name__ == "__main__":
    reset(db.data_dir())
    print("Data folder:", db.data_dir())
    print("Scores from SAMPLE DATA (all made up):")
    conn = db.connect()
    for row in conn.execute("SELECT name, score, status FROM agents ORDER BY rowid"):
        print(f"  {row['name']:<30} {row['score']:>3}  ({row['status']})")
    conn.close()
