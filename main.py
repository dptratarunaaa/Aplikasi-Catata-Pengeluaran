"""Catatan Pengeluaran — aplikasi pencatat pengeluaran harian, mingguan & bulanan.

Tugas Pemrograman Mobile II. Dibuat dengan Python + Kivy, data disimpan di SQLite.
Tema warna: Dark Blue #1B242A, Soft Cream #F5E4C8, Light Teal #7EACB5.
"""
import datetime as dt
import os

from kivy.utils import platform

from kivy.config import Config

if platform not in ("android", "ios"):
    Config.set("graphics", "width", "380")
    Config.set("graphics", "height", "780")
Config.set("kivy", "exit_on_escape", "0")

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import Label as CoreLabel
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Rectangle, RoundedRectangle
from kivy.lang import Builder
from kivy.metrics import dp, sp
from kivy.properties import (BooleanProperty, ColorProperty, ListProperty,
                             NumericProperty, ObjectProperty, StringProperty)
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import FadeTransition, Screen
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex as hexc

import utils as U
from db import Store

BASE = os.path.dirname(os.path.abspath(__file__))
LabelBase.register("Icons", os.path.join(BASE, "assets", "fa-solid-900.ttf"))

# ---- Palet ----
BG = hexc("#1B242A")
SURF = hexc("#243139")
SURF2 = hexc("#2F404A")
CREAM = hexc("#F5E4C8")
TEAL = hexc("#7EACB5")
INK = hexc("#1B242A")
INK_DIM = (0.106, 0.141, 0.165, 0.72)
MUTED = (0.961, 0.894, 0.784, 0.62)
FADED = (0.961, 0.894, 0.784, 0.12)


# =====================================================================
#  Widget dasar
# =====================================================================
class Lbl(Label):
    pass


class Icon(Label):
    pass


class Card(BoxLayout):
    bg = ColorProperty(SURF)
    radius = NumericProperty(dp(20))


class HeroCard(BoxLayout):
    bg = ColorProperty(TEAL)
    radius = NumericProperty(dp(26))


class PillButton(ButtonBehavior, Label):
    bg = ColorProperty(TEAL)


class IconBtn(ButtonBehavior, Label):
    bg = ColorProperty(SURF)


class Avatar(ButtonBehavior, Label):
    pass


class RoundIcon(Label):
    pass


class MeterBar(Widget):
    ratio = NumericProperty(0)
    fill = ColorProperty(TEAL)


class Field(TextInput):
    pass


class AmountInput(Field):
    """Input nominal: hanya angka, otomatis diberi titik ribuan (12.500)."""

    def insert_text(self, substring, from_undo=False):
        digits = "".join(c for c in substring if c.isdigit())
        return super().insert_text(digits, from_undo=from_undo)

    def on_text(self, _inst, value):
        raw = "".join(c for c in value if c.isdigit())[:10].lstrip("0")
        fmt = f"{int(raw):,}".replace(",", ".") if raw else ""
        if fmt != value:
            self.text = fmt
            Clock.schedule_once(lambda *_: setattr(self, "cursor", (len(self.text), 0)))

    @property
    def value(self):
        raw = "".join(c for c in self.text if c.isdigit())
        return int(raw) if raw else 0


class SegBtn(ButtonBehavior, Label):
    key = StringProperty("")
    active = BooleanProperty(False)


class SegControl(BoxLayout):
    """Pilihan periode: Harian | Mingguan | Bulanan (terhubung ke app.period)."""

    def __init__(self, **kw):
        super().__init__(**kw)
        for key, text in (("day", "Harian"), ("week", "Mingguan"), ("month", "Bulanan")):
            b = SegBtn(text=text, key=key)
            b.bind(on_release=lambda w: App.get_running_app().set_period(w.key))
            self.add_widget(b)


class TxRow(ButtonBehavior, BoxLayout):
    icon = StringProperty("")
    title = StringProperty("")
    subtitle = StringProperty("")
    amount = StringProperty("")
    tx_id = NumericProperty(0)


class CatChip(ButtonBehavior, BoxLayout):
    name = StringProperty("")
    icon = StringProperty("")
    selected = BooleanProperty(False)


class NavItem(ButtonBehavior, BoxLayout):
    icon = StringProperty("")
    text = StringProperty("")
    active = BooleanProperty(False)


class BottomNav(BoxLayout):
    pass


class Fab(ButtonBehavior, FloatLayout):
    pass


class Toast(Label):
    pass


# =====================================================================
#  Grafik batang (digambar manual dengan canvas)
# =====================================================================
def _texture(text, size, bold=False):
    lab = CoreLabel(text=text, font_size=size, bold=bold)
    lab.refresh()
    return lab.texture


class BarChart(Widget):
    data = ListProperty([])          # [(label, nilai, keterangan)]
    sel = NumericProperty(-1)

    def __init__(self, **kw):
        super().__init__(**kw)
        self._redraw = Clock.create_trigger(self.redraw, -1)
        self.bind(pos=self._redraw, size=self._redraw, data=self._redraw, sel=self._redraw)

    def on_touch_down(self, touch):
        if self.data and self.collide_point(*touch.pos):
            slot = self.width / len(self.data)
            self.sel = max(0, min(len(self.data) - 1, int((touch.x - self.x) / slot)))
            return True
        return super().on_touch_down(touch)

    def redraw(self, *_):
        self.canvas.clear()
        n = len(self.data)
        if not n:
            return
        top, bottom = dp(24), dp(24)
        area_h = max(1, self.height - top - bottom)
        peak = max(v for _, v, _ in self.data) or 1
        slot = self.width / n
        bw = min(dp(30), slot * 0.56)
        sel = self.sel if 0 <= self.sel < n else n - 1
        with self.canvas:
            # garis bantu
            Color(*FADED)
            Rectangle(pos=(self.x, self.y + bottom), size=(self.width, dp(1)))
            for i, (label, val, _cap) in enumerate(self.data):
                cx = self.x + slot * i + slot / 2
                h = max(dp(5), area_h * val / peak) if val else dp(5)
                active = i == sel
                if val == 0:
                    Color(*FADED)
                elif active:
                    Color(*CREAM)
                else:
                    Color(0.494, 0.675, 0.71, 0.55)
                RoundedRectangle(pos=(cx - bw / 2, self.y + bottom), size=(bw, h),
                                 radius=[min(dp(9), h / 2)])
                # label sumbu x
                t = _texture(label, sp(11), bold=active)
                Color(*(CREAM if active else MUTED))
                Rectangle(texture=t, size=t.size,
                          pos=(cx - t.width / 2, self.y + (bottom - t.height) / 2))
                # nilai di atas batang terpilih
                if active and val:
                    t = _texture(U.short_rp(val), sp(11), bold=True)
                    Color(*CREAM)
                    Rectangle(texture=t, size=t.size,
                              pos=(cx - t.width / 2, self.y + bottom + h + dp(4)))


class Donut(Widget):
    slices = ListProperty([])        # [(nilai, rgba)]

    def __init__(self, **kw):
        super().__init__(**kw)
        self._redraw = Clock.create_trigger(self.redraw, -1)
        self.bind(pos=self._redraw, size=self._redraw, slices=self._redraw)

    def redraw(self, *_):
        self.canvas.clear()
        d = min(self.width, self.height)
        cx, cy = self.center
        total = sum(v for v, _ in self.slices)
        with self.canvas:
            if not total:
                Color(*FADED)
                Ellipse(pos=(cx - d / 2, cy - d / 2), size=(d, d))
            else:
                a = 0
                for v, col in self.slices:
                    b = a + v / total * 360
                    Color(*col)
                    Ellipse(pos=(cx - d / 2, cy - d / 2), size=(d, d),
                            angle_start=a, angle_end=b)
                    a = b
            Color(*SURF)
            h = d * 0.64
            Ellipse(pos=(cx - h / 2, cy - h / 2), size=(h, h))


# =====================================================================
#  Layar
# =====================================================================
def make_tx_row(row, today, show_date=False):
    app = App.get_running_app()
    d = dt.date.fromisoformat(row["date"])
    note = row["note"] or ""
    sub = note
    if show_date:
        sub = f"{U.rel_date(d, today)} • {note}" if note else U.rel_date(d, today)
    elif not note:
        sub = U.rel_date(d, today)
    r = TxRow(icon=U.CAT_ICON.get(row["category"], U.CAT_ICON["Lainnya"]),
              title=row["category"], subtitle=sub,
              amount="-" + U.rupiah(row["amount"]), tx_id=row["id"])
    r.bind(on_release=lambda w: app.edit(w.tx_id))
    return r


def empty_state(text, hint):
    c = Card(orientation="vertical", size_hint_y=None, height=dp(170),
             padding=dp(20), spacing=dp(6))
    c.add_widget(Icon(text="\uf543", font_size=sp(34), color=TEAL))
    c.add_widget(Lbl(text=text, bold=True, halign="center", font_size=sp(15),
                     size_hint_y=None, height=dp(30)))
    c.add_widget(Lbl(text=hint, halign="center", color=MUTED, font_size=sp(12),
                     size_hint_y=None, height=dp(22)))
    return c


def title_bar(title, subtitle=""):
    box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(56))
    box.add_widget(Lbl(text=title, bold=True, font_size=sp(24)))
    if subtitle:
        box.add_widget(Lbl(text=subtitle, color=MUTED, font_size=sp(12),
                           size_hint_y=None, height=dp(20)))
    return box


class TabScreen(Screen):
    def on_pre_enter(self, *_):
        if "content" in self.ids:   # saat start, layar pertama belum selesai dibangun
            self.refresh()

    def refresh(self):
        pass

    def reset(self):
        c = self.ids.content
        c.clear_widgets()
        return c


class HomeScreen(TabScreen):
    def refresh(self):
        app = App.get_running_app()
        st, kind, today = app.store, app.period, app.today()
        c = self.reset()

        # --- header ---
        hdr = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(12))
        col = BoxLayout(orientation="vertical")
        col.add_widget(Lbl(text=U.greeting(dt.datetime.now().hour), color=MUTED,
                           font_size=sp(13)))
        col.add_widget(Lbl(text=app.user_name, bold=True, font_size=sp(21)))
        hdr.add_widget(col)
        av = Avatar(text=(app.user_name[:1] or "M").upper())
        av.bind(on_release=lambda *_: app.go("profile"))
        hdr.add_widget(av)
        c.add_widget(hdr)

        # --- kartu utama ---
        s, e = U.period_range(kind, today)
        total = st.sum_between(s, e)
        rows = st.between(s, e)
        ps, pe = U.period_range(kind, U.shift_ref(kind, today, -1))
        elapsed = (today - s).days + 1
        pe = min(pe, ps + dt.timedelta(days=elapsed - 1))
        prev = st.sum_between(ps, pe)
        if total == 0 and prev == 0:
            delta = "Belum ada pengeluaran tercatat"
        elif prev == 0:
            delta = f"Belum ada data {U.PREV_TEXT[kind]} untuk dibandingkan"
        else:
            pct = round(abs(total - prev) / prev * 100)
            if pct == 0:
                delta = f"Sama seperti {U.PREV_TEXT[kind]}"
            else:
                word = "Naik" if total > prev else "Turun"
                delta = f"{word} {pct}% dari {U.PREV_TEXT[kind]}"
        if kind == "day":
            avg_label = "Rata² 7 hari"
            avg = st.sum_between(today - dt.timedelta(days=6), today) / 7
        else:
            avg_label = "Rata² per hari"
            avg = total / max(1, elapsed)
        biggest = max((r["amount"] for r in rows), default=0)

        hero = HeroCard(orientation="vertical", size_hint_y=None, height=dp(206),
                        padding=[dp(18), dp(16), dp(18), dp(16)], spacing=dp(2))
        top = BoxLayout(size_hint_y=None, height=dp(22))
        top.add_widget(Lbl(text=f"Pengeluaran {U.PERIOD_TITLE[kind]}", bold=True,
                           color=INK_DIM, font_size=sp(13)))
        top.add_widget(Lbl(text=U.range_label(kind, s, e), halign="right",
                           color=INK_DIM, font_size=sp(12), size_hint_x=None, width=dp(120)))
        hero.add_widget(top)
        hero.add_widget(Lbl(text=U.rupiah(total), bold=True, color=INK,
                            font_size=sp(31), size_hint_y=None, height=dp(52)))
        hero.add_widget(Lbl(text=delta, color=INK_DIM, font_size=sp(12),
                            size_hint_y=None, height=dp(20)))
        hero.add_widget(Widget())
        strip = Card(bg=(0.106, 0.141, 0.165, 0.14), radius=dp(16), size_hint_y=None,
                     height=dp(58), padding=[dp(8), dp(8)])
        for val, lab in ((str(len(rows)), "Transaksi"),
                         (U.short_rp(avg), avg_label),
                         (U.short_rp(biggest), "Terbesar")):
            blk = BoxLayout(orientation="vertical")
            blk.add_widget(Lbl(text=val, bold=True, color=INK, halign="center",
                               font_size=sp(16)))
            blk.add_widget(Lbl(text=lab, color=INK_DIM, halign="center", font_size=sp(11),
                               size_hint_y=None, height=dp(16)))
            strip.add_widget(blk)
        hero.add_widget(strip)
        c.add_widget(hero)

        c.add_widget(SegControl())

        # --- grafik ---
        series = U.chart_series(st, kind, today)
        card = Card(orientation="vertical", size_hint_y=None, height=dp(262),
                    padding=[dp(16), dp(14), dp(16), dp(10)], spacing=dp(2))
        card.add_widget(Lbl(text="Tren pengeluaran", bold=True, font_size=sp(15),
                            size_hint_y=None, height=dp(22)))
        cap = Lbl(text="", color=TEAL, font_size=sp(12), size_hint_y=None, height=dp(20))
        card.add_widget(cap)
        chart = BarChart(data=series, sel=len(series) - 1)

        def update_caption(*_):
            if 0 <= chart.sel < len(series):
                _l, v, cp = series[chart.sel]
                cap.text = f"{U.CHART_TITLE[kind].capitalize()}  •  {cp}: {U.rupiah(v)}"

        chart.bind(sel=update_caption)
        update_caption()
        card.add_widget(chart)
        c.add_widget(card)

        # --- transaksi terbaru ---
        head = BoxLayout(size_hint_y=None, height=dp(30))
        head.add_widget(Lbl(text="Transaksi terbaru", bold=True, font_size=sp(16)))
        more = Lbl(text="Lihat semua", color=TEAL, halign="right", font_size=sp(13),
                   size_hint_x=None, width=dp(100))
        more.bind(on_touch_down=lambda w, t: (w.collide_point(*t.pos) and app.go("history")))
        head.add_widget(more)
        c.add_widget(head)
        if not rows:
            c.add_widget(empty_state(f"Belum ada pengeluaran {U.PERIOD_TITLE[kind]}",
                                     "Ketuk tombol + untuk mencatat"))
        for r in rows[:5]:
            c.add_widget(make_tx_row(r, today, show_date=kind != "day"))


class HistoryScreen(TabScreen):
    offset = NumericProperty(0)
    _kind = StringProperty("")

    def step(self, n):
        self.offset = min(0, self.offset + n)
        self.refresh()

    def refresh(self):
        app = App.get_running_app()
        st, kind, today = app.store, app.period, app.today()
        if kind != self._kind:
            self._kind, self.offset = kind, 0
        c = self.reset()
        c.add_widget(title_bar("Riwayat", "Semua pengeluaran yang sudah dicatat"))
        c.add_widget(SegControl())

        ref = U.shift_ref(kind, today, int(self.offset))
        s, e = U.period_range(kind, ref)
        nav = Card(size_hint_y=None, height=dp(58), padding=dp(7), spacing=dp(8))
        nav.add_widget(IconBtn(text="\uf053", bg=SURF2, on_release=lambda *_: self.step(-1)))
        label = U.range_label(kind, s, e)
        if kind == "day":
            label = U.rel_date(s, today) if self.offset > -2 else U.fmt_full(s)
        nav.add_widget(Lbl(text=label, bold=True, halign="center"))
        nxt = IconBtn(text="\uf054", bg=SURF2, on_release=lambda *_: self.step(1))
        nxt.disabled = self.offset >= 0
        nxt.opacity = 0.25 if nxt.disabled else 1
        nav.add_widget(nxt)
        c.add_widget(nav)

        rows = st.between(s, e)
        total = sum(r["amount"] for r in rows)
        c.add_widget(Lbl(text=f"{len(rows)} transaksi  •  Total {U.rupiah(total)}",
                         color=MUTED, font_size=sp(13), size_hint_y=None, height=dp(22)))
        if not rows:
            c.add_widget(empty_state("Tidak ada pengeluaran", "Belum ada catatan pada periode ini"))
            return
        current = None
        by_day = st.totals_by_day(s, e)
        for r in rows[:300]:
            if r["date"] != current:
                current = r["date"]
                d = dt.date.fromisoformat(current)
                h = BoxLayout(size_hint_y=None, height=dp(30))
                h.add_widget(Lbl(text=U.rel_date(d, today), bold=True, color=TEAL,
                                 font_size=sp(13)))
                h.add_widget(Lbl(text=U.rupiah(by_day[current]), halign="right",
                                 color=MUTED, font_size=sp(12), size_hint_x=None,
                                 width=dp(120)))
                c.add_widget(h)
            c.add_widget(make_tx_row(r, today))


class StatsScreen(TabScreen):
    def refresh(self):
        app = App.get_running_app()
        st, kind, today = app.store, app.period, app.today()
        c = self.reset()
        s, e = U.period_range(kind, today)
        c.add_widget(title_bar("Statistik", f"Ringkasan per kategori • {U.range_label(kind, s, e)}"))
        c.add_widget(SegControl())

        cats = st.by_category(s, e)
        total = sum(t for _, t, _ in cats)
        if not cats:
            c.add_widget(empty_state(f"Belum ada data {U.PERIOD_TITLE[kind]}",
                                     "Catat pengeluaran untuk melihat statistik"))
            return

        # donut
        card = Card(orientation="vertical", size_hint_y=None, height=dp(240),
                    padding=dp(18))
        holder = FloatLayout()
        donut = Donut(pos_hint={'x': 0, 'y': 0}, slices=[(t, hexc(U.CAT_COLOR.get(n, "#8E9A9F"))) for n, t, _ in cats])
        holder.add_widget(donut)
        mid = BoxLayout(orientation="vertical", size_hint=(None, None), size=(dp(120), dp(50)),
                        pos_hint={"center_x": .5, "center_y": .5})
        mid.add_widget(Lbl(text="Total", color=MUTED, halign="center", font_size=sp(12)))
        mid.add_widget(Lbl(text=U.rupiah(total), bold=True, halign="center", font_size=sp(14)))
        holder.add_widget(mid)
        card.add_widget(holder)
        c.add_widget(card)

        # rincian
        box = Card(orientation="vertical", size_hint_y=None, padding=[dp(16), dp(10)],
                   spacing=dp(6))
        box.bind(minimum_height=box.setter("height"))
        for name, tot, n in cats:
            col = hexc(U.CAT_COLOR.get(name, "#8E9A9F"))
            share = tot / total
            row = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(66),
                            padding=[0, dp(6)], spacing=dp(4))
            r1 = BoxLayout(size_hint_y=None, height=dp(26), spacing=dp(10))
            r1.add_widget(Icon(text=U.CAT_ICON.get(name, ""), color=col, font_size=sp(15),
                               size_hint_x=None, width=dp(24)))
            r1.add_widget(Lbl(text=name, bold=True, font_size=sp(15)))
            r1.add_widget(Lbl(text=U.rupiah(tot), halign="right", bold=True,
                              font_size=sp(14), size_hint_x=None, width=dp(120)))
            row.add_widget(r1)
            row.add_widget(MeterBar(ratio=share, fill=col))
            r3 = BoxLayout(size_hint_y=None, height=dp(16))
            r3.add_widget(Lbl(text=f"{n} transaksi", color=MUTED, font_size=sp(11)))
            r3.add_widget(Lbl(text=f"{share * 100:.0f}%", halign="right", color=MUTED,
                              font_size=sp(11), size_hint_x=None, width=dp(50)))
            row.add_widget(r3)
            box.add_widget(row)
        c.add_widget(box)


class ProfileScreen(TabScreen):
    def refresh(self):
        app = App.get_running_app()
        st = app.store
        c = self.reset()
        c.add_widget(title_bar("Profil", "Pengaturan & data aplikasi"))

        card = Card(orientation="vertical", size_hint_y=None, height=dp(220),
                    padding=dp(18), spacing=dp(10))
        av = Avatar(text=(app.user_name[:1] or "M").upper(), size=(dp(72), dp(72)),
                    font_size=sp(30), pos_hint={"center_x": .5})
        card.add_widget(av)
        card.add_widget(Lbl(text="Nama panggilan", color=MUTED, font_size=sp(12),
                            size_hint_y=None, height=dp(18)))
        field_box = Card(bg=SURF2, radius=dp(14), size_hint_y=None, height=dp(50),
                         padding=[dp(10), 0])
        self.name_field = Field(text=app.user_name, hint_text="Nama kamu")
        field_box.add_widget(self.name_field)
        card.add_widget(field_box)
        card.add_widget(PillButton(text="Simpan nama", height=dp(46),
                                   on_release=lambda *_: self.save_name()))
        c.add_widget(card)

        info = Card(size_hint_y=None, height=dp(86), padding=dp(16), spacing=dp(10))
        for val, lab in ((str(st.count_all()), "Total transaksi"),
                         (U.short_rp(st.total_all()), "Total pengeluaran")):
            blk = BoxLayout(orientation="vertical")
            blk.add_widget(Lbl(text=val, bold=True, color=TEAL, halign="center", font_size=sp(22)))
            blk.add_widget(Lbl(text=lab, color=MUTED, halign="center", font_size=sp(12),
                               size_hint_y=None, height=dp(20)))
            info.add_widget(blk)
        c.add_widget(info)

        c.add_widget(PillButton(text="Isi data contoh (untuk demo)", bg=CREAM,
                                on_release=lambda *_: app.ask_seed()))
        c.add_widget(PillButton(text="Hapus semua data", bg=SURF, color=CREAM,
                                on_release=lambda *_: app.ask_clear()))
        c.add_widget(Lbl(text="Catatan Pengeluaran v1.0\nTugas Pemrograman Mobile II  •  Python + Kivy",
                         color=MUTED, halign="center", font_size=sp(12),
                         size_hint_y=None, height=dp(44), shorten=False))

    def save_name(self):
        app = App.get_running_app()
        name = self.name_field.text.strip() or "Mahasiswa"
        app.user_name = name
        app.store.set_setting("name", name)
        app.toast("Nama disimpan")
        self.refresh()


class FormScreen(Screen):
    title = StringProperty("Catat Pengeluaran")
    editing = BooleanProperty(False)
    date = ObjectProperty(None)
    date_text = StringProperty("")
    can_next = BooleanProperty(False)
    category = StringProperty("Makanan")
    tx_id = NumericProperty(0)

    def on_kv_post(self, base_widget):
        self.chips = {}
        for name, icon, _c in U.CATEGORIES:
            chip = CatChip(name=name, icon=icon)
            chip.bind(on_release=lambda w: self.pick(w.name))
            self.chips[name] = chip
            self.ids.cats.add_widget(chip)

    def pick(self, name):
        self.category = name
        for n, chip in self.chips.items():
            chip.selected = n == name

    def set_date(self, d):
        today = App.get_running_app().today()
        self.date = d
        self.date_text = (f"Hari ini  •  {d.day} {U.MONTHS_S[d.month - 1]} {d.year}" if d == today
                          else f"{U.DAYS[d.weekday()]}, {d.day} {U.MONTHS_S[d.month - 1]} {d.year}")
        self.can_next = d < today

    def shift_date(self, n):
        self.set_date(self.date + dt.timedelta(days=n))

    def open_new(self):
        self.title, self.editing, self.tx_id = "Catat Pengeluaran", False, 0
        self.ids.amount.text = ""
        self.ids.note.text = ""
        self.pick("Makanan")
        self.set_date(App.get_running_app().today())
        Clock.schedule_once(lambda *_: setattr(self.ids.amount, "focus", True), .35)

    def open_edit(self, row):
        self.title, self.editing, self.tx_id = "Ubah Pengeluaran", True, row["id"]
        self.ids.amount.text = f"{row['amount']:,}".replace(",", ".")
        self.ids.note.text = row["note"] or ""
        self.pick(row["category"] if row["category"] in self.chips else "Lainnya")
        self.set_date(dt.date.fromisoformat(row["date"]))

    def save(self):
        app = App.get_running_app()
        amt = self.ids.amount.value
        if amt <= 0:
            app.toast("Isi nominal dulu ya")
            return
        if self.editing:
            app.store.update(self.tx_id, amt, self.category, self.ids.note.text, self.date)
            app.toast("Perubahan disimpan")
        else:
            app.store.add(amt, self.category, self.ids.note.text, self.date)
            app.toast("Pengeluaran tersimpan")
        self.ids.amount.focus = False
        self.ids.note.focus = False
        app.back()

    def ask_delete(self):
        app = App.get_running_app()

        def do():
            app.store.delete(self.tx_id)
            app.toast("Pengeluaran dihapus")
            app.back()

        app.confirm("Hapus pengeluaran?", "Catatan ini akan dihapus permanen.", "Hapus", do)


class Root(FloatLayout):
    pass


# =====================================================================
#  Aplikasi
# =====================================================================
class PengeluaranApp(App):
    title = "Catatan Pengeluaran"
    period = StringProperty("day")
    tab = StringProperty("home")
    user_name = StringProperty("Mahasiswa")

    def build(self):
        Window.clearcolor = BG
        Window.softinput_mode = "resize"
        db_path = os.environ.get("PENGELUARAN_DB") or os.path.join(
            self.user_data_dir, "pengeluaran.db")
        self.store = Store(db_path)
        self.user_name = self.store.get_setting("name", "Mahasiswa")
        Builder.load_file(os.path.join(BASE, "ui.kv"))
        root = Root()
        self.sm = root.ids.sm
        self.sm.transition = FadeTransition(duration=0.14)
        self.nav, self.fab = root.ids.nav, root.ids.fab
        Window.bind(on_keyboard=self._on_key)
        return root

    def on_start(self):
        self.style_android_bars()
        self.sm.current_screen.refresh()

    def style_android_bars(self):
        if platform != "android":
            return
        try:
            from android.runnable import run_on_ui_thread
            from jnius import autoclass

            @run_on_ui_thread
            def apply():
                Color_ = autoclass("android.graphics.Color")
                act = autoclass("org.kivy.android.PythonActivity").mActivity
                win = act.getWindow()
                win.addFlags(0x80000000)
                win.setStatusBarColor(Color_.parseColor("#1B242A"))
                win.setNavigationBarColor(Color_.parseColor("#243139"))

            apply()
        except Exception:
            pass

    # ---- util ----
    def today(self):
        return dt.date.today()

    # ---- navigasi ----
    def _show_nav(self, show):
        self.nav.height = dp(66) if show else 0
        self.nav.opacity = 1 if show else 0
        self.nav.disabled = not show
        self.fab.opacity = 1 if show else 0
        self.fab.disabled = not show

    def go(self, tab):
        self.tab = tab
        self._show_nav(True)
        self.sm.current = tab

    def back(self):
        self.go(self.tab)

    def add(self):
        self.sm.get_screen("form").open_new()
        self._show_nav(False)
        self.sm.current = "form"

    def edit(self, tx_id):
        row = self.store.get(int(tx_id))
        if row is None:
            return
        self.sm.get_screen("form").open_edit(row)
        self._show_nav(False)
        self.sm.current = "form"

    def set_period(self, key):
        self.period = key
        scr = self.sm.current_screen
        if hasattr(scr, "refresh"):
            scr.refresh()

    def _on_key(self, _w, key, *_a):
        if key == 27:  # tombol Back Android / Esc
            if self.sm.current == "form":
                self.back()
                return True
            if self.sm.current != "home":
                self.go("home")
                return True
        return False

    # ---- UI bantu ----
    def toast(self, msg):
        t = Toast(text=msg, pos_hint={"center_x": .5}, y=dp(112), opacity=0)
        self.root.add_widget(t)
        anim = (Animation(opacity=1, d=.15) + Animation(opacity=1, d=1.5)
                + Animation(opacity=0, d=.3))
        anim.bind(on_complete=lambda *_: self.root.remove_widget(t))
        anim.start(t)

    def confirm(self, title, message, yes_text, on_yes):
        mv = ModalView(size_hint=(.88, None), height=dp(204), background="",
                       background_color=(0, 0, 0, 0), overlay_color=(0, 0, 0, .62))
        card = Card(orientation="vertical", padding=dp(20), spacing=dp(10), bg=SURF)
        card.add_widget(Lbl(text=title, bold=True, font_size=sp(18), size_hint_y=None,
                            height=dp(28)))
        card.add_widget(Lbl(text=message, color=MUTED, valign="top", shorten=False))
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
        row.add_widget(PillButton(text="Batal", bg=SURF2, color=CREAM, height=dp(48),
                                  on_release=lambda *_: mv.dismiss()))
        row.add_widget(PillButton(text=yes_text, bg=TEAL, height=dp(48),
                                  on_release=lambda *_: (mv.dismiss(), on_yes())))
        card.add_widget(row)
        mv.add_widget(card)
        mv.open()

    def ask_seed(self):
        def do():
            self.store.seed_demo(self.today())
            self.toast("Data contoh ditambahkan")
            self.sm.current_screen.refresh()

        self.confirm("Isi data contoh?", "Sekitar 75 hari data contoh akan ditambahkan "
                     "supaya grafik & statistik terlihat.", "Isi", do)

    def ask_clear(self):
        def do():
            self.store.clear()
            self.toast("Semua data dihapus")
            self.sm.current_screen.refresh()

        self.confirm("Hapus semua data?", "Seluruh catatan pengeluaran akan dihapus "
                     "permanen dan tidak bisa dikembalikan.", "Hapus", do)


if __name__ == "__main__":
    PengeluaranApp().run()
