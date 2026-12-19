"""Lapisan penyimpanan data (SQLite) untuk aplikasi Catatan Pengeluaran."""
import datetime as dt
import random
import sqlite3


def _iso(d):
    return d.isoformat() if isinstance(d, dt.date) else str(d)


class Store:
    def __init__(self, path):
        self.con = sqlite3.connect(path)
        self.con.row_factory = sqlite3.Row
        self.con.execute(
            """CREATE TABLE IF NOT EXISTS expenses(
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   amount INTEGER NOT NULL,
                   category TEXT NOT NULL,
                   note TEXT DEFAULT '',
                   date TEXT NOT NULL)"""
        )
        self.con.execute("CREATE INDEX IF NOT EXISTS idx_exp_date ON expenses(date)")
        self.con.execute(
            "CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)"
        )
        self.con.commit()

    # ---------- CRUD ----------
    def add(self, amount, category, note, date):
        cur = self.con.execute(
            "INSERT INTO expenses(amount, category, note, date) VALUES (?,?,?,?)",
            (int(amount), category, note.strip(), _iso(date)),
        )
        self.con.commit()
        return cur.lastrowid

    def update(self, id_, amount, category, note, date):
        self.con.execute(
            "UPDATE expenses SET amount=?, category=?, note=?, date=? WHERE id=?",
            (int(amount), category, note.strip(), _iso(date), id_),
        )
        self.con.commit()

    def delete(self, id_):
        self.con.execute("DELETE FROM expenses WHERE id=?", (id_,))
        self.con.commit()

    def get(self, id_):
        return self.con.execute("SELECT * FROM expenses WHERE id=?", (id_,)).fetchone()

    def clear(self):
        self.con.execute("DELETE FROM expenses")
        self.con.commit()

    # ---------- Query ----------
    def between(self, d1, d2):
        return self.con.execute(
            "SELECT * FROM expenses WHERE date BETWEEN ? AND ? ORDER BY date DESC, id DESC",
            (_iso(d1), _iso(d2)),
        ).fetchall()

    def sum_between(self, d1, d2):
        r = self.con.execute(
            "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE date BETWEEN ? AND ?",
            (_iso(d1), _iso(d2)),
        ).fetchone()
        return r[0]

    def totals_by_day(self, d1, d2):
        rows = self.con.execute(
            "SELECT date, SUM(amount) FROM expenses WHERE date BETWEEN ? AND ? GROUP BY date",
            (_iso(d1), _iso(d2)),
        ).fetchall()
        return {r[0]: r[1] for r in rows}

    def by_category(self, d1, d2):
        rows = self.con.execute(
            """SELECT category, SUM(amount) AS total, COUNT(*) AS n FROM expenses
               WHERE date BETWEEN ? AND ? GROUP BY category ORDER BY total DESC""",
            (_iso(d1), _iso(d2)),
        ).fetchall()
        return [(r["category"], r["total"], r["n"]) for r in rows]

    def count_all(self):
        return self.con.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]

    def total_all(self):
        return self.con.execute(
            "SELECT COALESCE(SUM(amount),0) FROM expenses"
        ).fetchone()[0]

    # ---------- Settings ----------
    def get_setting(self, key, default=""):
        r = self.con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r[0] if r else default

    def set_setting(self, key, value):
        self.con.execute(
            "INSERT INTO settings(key, value) VALUES(?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )
        self.con.commit()

    # ---------- Data contoh (untuk demo) ----------
    def seed_demo(self, today):
        rnd = random.Random(7)
        plan = {
            "Makanan": (10000, 45000, [
                "Makan siang kantin", "Nasi goreng", "Ayam geprek", "Kopi susu",
                "Bakso", "Sarapan", "Mie ayam", "Es teh + gorengan"]),
            "Transport": (5000, 30000, [
                "Ojek online", "Bensin motor", "Angkot", "Parkir kampus"]),
            "Belanja": (25000, 220000, [
                "Kebutuhan kos", "Alat tulis", "Sabun & sampo", "Baju"]),
            "Hiburan": (20000, 120000, [
                "Nonton bioskop", "Top up game", "Langganan streaming"]),
            "Pendidikan": (15000, 250000, [
                "Fotokopi modul", "Beli buku", "Kursus online"]),
            "Kesehatan": (15000, 150000, ["Vitamin", "Obat flu", "Periksa dokter"]),
            "Tagihan": (30000, 120000, ["Paket data", "Token listrik", "Air galon"]),
            "Lainnya": (10000, 80000, ["Patungan", "Donasi", "Hadiah teman"]),
        }
        weights = {"Makanan": 9, "Transport": 5, "Belanja": 2, "Hiburan": 2,
                   "Pendidikan": 1.5, "Kesehatan": 0.6, "Tagihan": 1, "Lainnya": 1}
        cats = list(plan)
        w = [weights[c] for c in cats]
        rows = []
        for i in range(75):
            d = today - dt.timedelta(days=i)
            for _ in range(rnd.randint(1, 4)):
                c = rnd.choices(cats, w)[0]
                lo, hi, notes = plan[c]
                amt = round(rnd.randint(lo, hi) / 1000) * 1000
                rows.append((amt, c, rnd.choice(notes), d.isoformat()))
            if d.day == 1:
                rows.append((900000, "Tagihan", "Bayar kos bulanan", d.isoformat()))
        self.con.executemany(
            "INSERT INTO expenses(amount, category, note, date) VALUES (?,?,?,?)", rows
        )
        self.con.commit()
