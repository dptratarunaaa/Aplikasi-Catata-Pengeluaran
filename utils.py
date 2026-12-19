"""Fungsi bantu: format rupiah, tanggal Indonesia, rentang periode, data grafik."""
import datetime as dt

MONTHS = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
          "Agustus", "September", "Oktober", "November", "Desember"]
MONTHS_S = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep",
            "Okt", "Nov", "Des"]
DAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
DAYS_S = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]

# (nama, glyph Font Awesome, warna grafik)
CATEGORIES = [
    ("Makanan", "\uf2e7", "#7EACB5"),
    ("Transport", "\uf207", "#F5E4C8"),
    ("Belanja", "\uf290", "#4E8794"),
    ("Tagihan", "\uf571", "#C9B28A"),
    ("Hiburan", "\uf11b", "#A9CBD2"),
    ("Kesehatan", "\uf21e", "#E8C99B"),
    ("Pendidikan", "\uf19d", "#5F7C86"),
    ("Lainnya", "\uf141", "#8E9A9F"),
]
CAT_ICON = {n: i for n, i, _ in CATEGORIES}
CAT_COLOR = {n: c for n, _, c in CATEGORIES}

PERIOD_TITLE = {"day": "hari ini", "week": "minggu ini", "month": "bulan ini"}
PREV_TEXT = {"day": "kemarin", "week": "minggu lalu", "month": "bulan lalu"}
CHART_TITLE = {"day": "7 hari terakhir", "week": "6 minggu terakhir",
               "month": "6 bulan terakhir"}


def rupiah(n):
    n = int(n)
    s = f"{abs(n):,}".replace(",", ".")
    return ("-" if n < 0 else "") + "Rp " + s


def short_rp(n):
    n = float(n)
    if n >= 1_000_000:
        return f"{n / 1e6:.1f}".rstrip("0").rstrip(".").replace(".", ",") + "jt"
    if n >= 1000:
        return f"{round(n / 1000)}rb"
    return str(int(n))


def fmt_short(d):
    return f"{d.day} {MONTHS_S[d.month - 1]}"


def fmt_full(d):
    return f"{DAYS[d.weekday()]}, {d.day} {MONTHS[d.month - 1]} {d.year}"


def rel_date(d, today):
    diff = (today - d).days
    if diff == 0:
        return "Hari ini"
    if diff == 1:
        return "Kemarin"
    return f"{DAYS_S[d.weekday()]}, {d.day} {MONTHS_S[d.month - 1]}"


def add_months(d, n):
    y = d.year + (d.month - 1 + n) // 12
    m = (d.month - 1 + n) % 12 + 1
    return dt.date(y, m, 1)


def period_range(kind, ref):
    if kind == "day":
        return ref, ref
    if kind == "week":
        s = ref - dt.timedelta(days=ref.weekday())
        return s, s + dt.timedelta(days=6)
    first = ref.replace(day=1)
    nxt = add_months(first, 1)
    return first, nxt - dt.timedelta(days=1)


def shift_ref(kind, today, n):
    if n == 0:
        return today
    if kind == "day":
        return today + dt.timedelta(days=n)
    if kind == "week":
        return today + dt.timedelta(days=7 * n)
    return add_months(today, n)


def range_label(kind, s, e):
    if kind == "day":
        return f"{s.day} {MONTHS_S[s.month - 1]} {s.year}"
    if kind == "week":
        if s.month == e.month:
            return f"{s.day}–{e.day} {MONTHS_S[e.month - 1]}"
        return f"{s.day} {MONTHS_S[s.month - 1]} – {e.day} {MONTHS_S[e.month - 1]}"
    return f"{MONTHS[s.month - 1]} {s.year}"


def chart_series(store, kind, today):
    """Mengembalikan list (label, nilai, keterangan) untuk grafik batang."""
    out = []
    if kind == "day":
        days = [today - dt.timedelta(days=i) for i in range(6, -1, -1)]
        tot = store.totals_by_day(days[0], days[-1])
        for d in days:
            out.append((DAYS_S[d.weekday()], tot.get(d.isoformat(), 0),
                        f"{DAYS_S[d.weekday()]}, {fmt_short(d)}"))
    elif kind == "week":
        monday = today - dt.timedelta(days=today.weekday())
        starts = [monday - dt.timedelta(days=7 * i) for i in range(5, -1, -1)]
        tot = store.totals_by_day(starts[0], starts[-1] + dt.timedelta(days=6))
        for s in starts:
            v = sum(tot.get((s + dt.timedelta(days=k)).isoformat(), 0) for k in range(7))
            out.append((f"{s.day}/{s.month}", v,
                        range_label("week", s, s + dt.timedelta(days=6))))
    else:
        firsts = [add_months(today, -i) for i in range(5, -1, -1)]
        tot = store.totals_by_day(firsts[0], period_range("month", today)[1])
        for f in firsts:
            last = period_range("month", f)[1]
            v = sum(val for k, val in tot.items() if f.isoformat() <= k <= last.isoformat())
            out.append((MONTHS_S[f.month - 1], v, f"{MONTHS[f.month - 1]} {f.year}"))
    return out


def greeting(hour):
    if hour < 11:
        return "Selamat pagi,"
    if hour < 15:
        return "Selamat siang,"
    if hour < 18:
        return "Selamat sore,"
    return "Selamat malam,"
