"""
CyberShield AI — SQLite → MySQL Data Migration
===============================================
Run this ONCE to copy existing cybershield.db data into MySQL.
Make sure MySQL is running and the 'cybershield' database exists first.

Usage:
    python migrate_sqlite_to_mysql.py
"""
import sqlite3
import pymysql
import pymysql.cursors
import json
import sys
import os

SQLITE_DB = "cybershield.db"

MYSQL_CONFIG = {
    "host":        "localhost",
    "port":        3306,
    "user":        "cs_user",        # ← your MySQL user
    "password":    "u1s2m3a4n5@@",  # ← your MySQL password
    "database":    "cybershield",
    "charset":     "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}

def migrate():
    if not os.path.exists(SQLITE_DB):
        print(f"⚠  '{SQLITE_DB}' not found — nothing to migrate.")
        sys.exit(0)

    print(f"📂 Opening {SQLITE_DB} ...")
    sqlite_conn = sqlite3.connect(SQLITE_DB)
    sqlite_conn.row_factory = sqlite3.Row

    print("🔌 Connecting to MySQL ...")
    mysql_conn = pymysql.connect(**MYSQL_CONFIG)

    # ── Migrate detections ────────────────────────────────────────────────────
    rows = sqlite_conn.execute("SELECT * FROM detections ORDER BY id").fetchall()
    print(f"   Found {len(rows)} rows in 'detections'")

    if rows:
        with mysql_conn.cursor() as cur:
            for r in rows:
                cur.execute("""
                    INSERT INTO detections
                        (message_text, label, confidence, flags,
                         classifier, latency_ms, platform, severity, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (r["message_text"], r["label"], r["confidence"], r["flags"],
                      r["classifier"], r["latency_ms"], r["platform"],
                      r["severity"], r["created_at"]))
        mysql_conn.commit()
        print(f"   ✅ Migrated {len(rows)} detections")

    # ── Migrate classifier_metrics ────────────────────────────────────────────
    try:
        metrics = sqlite_conn.execute("SELECT * FROM classifier_metrics").fetchall()
        print(f"   Found {len(metrics)} rows in 'classifier_metrics'")
        if metrics:
            with mysql_conn.cursor() as cur:
                for m in metrics:
                    cur.execute("""
                        INSERT INTO classifier_metrics
                            (name, accuracy, precision_score, recall, f1_score, trained_at)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        ON DUPLICATE KEY UPDATE
                            accuracy        = VALUES(accuracy),
                            precision_score = VALUES(precision_score),
                            recall          = VALUES(recall),
                            f1_score        = VALUES(f1_score),
                            trained_at      = VALUES(trained_at)
                    """, (m["name"], m["accuracy"], m["precision_score"],
                          m["recall"], m["f1_score"], m["trained_at"]))
            mysql_conn.commit()
            print(f"   ✅ Migrated {len(metrics)} classifier metrics")
    except Exception as e:
        print(f"   ℹ  classifier_metrics table skipped: {e}")

    sqlite_conn.close()
    mysql_conn.close()
    print("\n🎉 Migration complete! You can now delete cybershield.db")

if __name__ == "__main__":
    migrate()
