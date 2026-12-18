"""Streamlit dashboard for the stored Lidl Plus receipts.

Run with: streamlit run dashboard.py
"""

import json
import os
from datetime import date, timedelta

import altair as alt
import pandas as pd
import streamlit as st

from storage import parse_purchase_date

DATA_FILE = "lidl_receipts.json"

WEEKDAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
WEEKDAYS_SHORT = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
MONTHS_SHORT = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]

SAVINGS_KINDS = ["Lidl Plus", "Preisvorteile & Rabatte", "Sticker-Rabatte"]

CHART_HEIGHT = 300

# A purchase counts as an offer when its price is at least this much below the
# price of the same article in the days before and after it
OFFER_WINDOW = pd.Timedelta(days=120)
OFFER_DISCOUNT = 0.10

st.set_page_config(layout="wide", page_title="Lidl Kassenbons Dashboard")


# --- Formatting ---------------------------------------------------------------


def de(value: float, decimals: int = 2) -> str:
    """Format a number the German way: 1.234,56"""
    text = f"{value:,.{decimals}f}"
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def eur(value: float, decimals: int = 2) -> str:
    return f"{de(value, decimals)} €"


def pct(value: float, decimals: int = 0) -> str:
    return f"{de(value, decimals)} %"


def de_date(value) -> str:
    return pd.Timestamp(value).strftime("%d.%m.%Y")


def month_label(value) -> str:
    ts = pd.Timestamp(value)
    return f"{MONTHS_SHORT[ts.month - 1]} {ts.year}"


def to_float(value) -> float:
    """Convert comma-decimal strings like '1,29' to floats."""
    if value is None or str(value).strip() == "":
        return 0.0
    try:
        return float(str(value).replace(",", "."))
    except ValueError:
        return 0.0


# --- Colors -------------------------------------------------------------------


def chart_colors() -> dict:
    """Colors for the current Streamlit theme (validated dataviz reference palette)."""
    theme = getattr(st.context, "theme", None)
    if getattr(theme, "type", None) == "dark":
        return {
            "series": ["#338ced", "#e76624", "#00a888"],
            "up": "#eb6263",
            "down": "#338ced",
            "sequential": ["#1757ac", "#b6d5f8"],
            "muted": "#9c9c9c",
        }
    return {
        "series": ["#257de0", "#f47230", "#00b894"],
        "up": "#ec4647",
        "down": "#257de0",
        "sequential": ["#b6d5f8", "#0e3d7e"],
        "muted": "#666666",
    }


COLORS = chart_colors()


def bar(**kwargs) -> dict:
    """Thin bars with a rounded data end."""
    return {"cornerRadiusEnd": 4, "color": COLORS["series"][0], **kwargs}


def show(chart: alt.Chart) -> None:
    st.altair_chart(chart, width="stretch")


# --- Data ---------------------------------------------------------------------


def mark_offers(items: pd.DataFrame) -> pd.Series:
    """Guess which purchases were made at an offer price.

    Discounts with their own line on the receipt (Preisvorteil, Lidl Plus Rabatt,
    RABATT 30%) leave the regular price on the article line. Weekly offers are
    printed as the article's price, with no hint on the receipt. They show up
    in the price history: a price clearly below what the article cost in the
    months before and after it. A lasting price cut is not an offer, as the
    price does not go back up afterwards.
    """
    offer = pd.Series(False, index=items.index)
    products = items[~items["is_pfand"] & (items["price"] > 0)]
    for _, group in products.groupby(["name", "unit"]):
        if len(group) < 2:
            continue
        dates = group["date"].to_numpy()
        prices = group["price"].to_numpy()
        for index, day, price in zip(group.index, dates, prices):
            before = prices[(dates < day) & (dates >= day - OFFER_WINDOW)]
            after = prices[(dates > day) & (dates <= day + OFFER_WINDOW)]
            references = [side.max() for side in (before, after) if len(side)]
            if references and price < (1 - OFFER_DISCOUNT) * min(references):
                offer[index] = True
    return offer


@st.cache_data(show_spinner=False)
def load_data(path: str, modified: float):
    """Load the receipts and their items as two DataFrames.

    `modified` is the file's modification time, so the cache is renewed when
    get_data.py writes new receipts.
    """
    with open(path, "r", encoding="utf-8") as file:
        raw = json.load(file)

    receipts, items, skipped = [], [], 0
    for receipt in raw:
        lines = receipt.get("items")
        purchased = parse_purchase_date(receipt.get("purchase_date"))
        if not isinstance(lines, list) or not lines or purchased is None:
            skipped += 1
            continue

        time = receipt.get("purchase_time")
        hour = int(time[:2]) if time else None
        regular = to_float(receipt.get("saved_amount"))
        sticker = to_float(receipt.get("sticker_discount_amount"))

        product_lines = 0
        for line in lines:
            name = line.get("name", "")
            quantity = to_float(line.get("quantity")) if line.get("quantity") not in (None, "") else 1.0
            price = to_float(line.get("price"))
            value = quantity * price
            # Returns have a negative price and quantity, their value is negative
            if quantity < 0 or price < 0:
                value = -abs(value)
            is_pfand = "pfand" in name.lower()
            product_lines += 0 if is_pfand else 1
            items.append(
                {
                    "receipt_id": receipt["id"],
                    "date": purchased,
                    "name": name,
                    "unit": line.get("unit") or "stk",
                    "quantity": quantity,
                    "price": price,
                    "value": value,
                    "is_pfand": is_pfand,
                }
            )

        receipts.append(
            {
                "id": receipt["id"],
                "date": purchased,
                "time": time,
                "hour": hour,
                "weekday": purchased.weekday(),
                "total": to_float(receipt.get("total_price")),
                "lidlplus": to_float(receipt.get("lidlplus_saved_amount")),
                # saved_amount contains the sticker discounts (RABATT X%)
                "regular": max(regular - sticker, 0.0),
                "sticker": sticker,
                "pfand": to_float(receipt.get("saved_pfand")),
                "store": receipt.get("store", ""),
                "lines": product_lines,
            }
        )

    receipts_df = pd.DataFrame(receipts)
    receipts_df["date"] = pd.to_datetime(receipts_df["date"])
    receipts_df["hour"] = receipts_df["hour"].astype("Int64")
    receipts_df["saved"] = receipts_df["lidlplus"] + receipts_df["regular"] + receipts_df["sticker"]
    receipts_df = receipts_df.sort_values("date").reset_index(drop=True)

    items_df = pd.DataFrame(items)
    items_df["date"] = pd.to_datetime(items_df["date"])
    items_df["offer"] = mark_offers(items_df)
    return receipts_df, items_df, skipped


def read_data():
    if not os.path.exists(DATA_FILE):
        st.error(
            f"Die Datei '{DATA_FILE}' wurde nicht gefunden. "
            "Lade deine Kassenbons zuerst mit `python get_data.py initial`."
        )
        st.stop()
    try:
        return load_data(DATA_FILE, os.path.getmtime(DATA_FILE))
    except json.JSONDecodeError:
        st.error(f"Die Datei '{DATA_FILE}' ist keine gültige JSON-Datei.")
        st.stop()


# --- Sidebar: time range -----------------------------------------------------


def choose_range(min_date: date, max_date: date):
    st.sidebar.header("Zeitraum")
    today = date.today()
    presets = {
        "Gesamter Zeitraum": (min_date, max_date),
        "Dieses Jahr": (date(today.year, 1, 1), today),
        "Letztes Jahr": (date(today.year - 1, 1, 1), date(today.year - 1, 12, 31)),
        "Letzte 12 Monate": (today - timedelta(days=365), today),
        "Letzte 90 Tage": (today - timedelta(days=90), today),
        "Benutzerdefiniert": None,
    }
    choice = st.sidebar.radio("Zeitraum", list(presets), label_visibility="collapsed")
    if presets[choice] is None:
        start = st.sidebar.date_input("Startdatum", min_date, min_value=min_date, max_value=max_date, format="DD.MM.YYYY")
        end = st.sidebar.date_input("Enddatum", max_date, min_value=min_date, max_value=max_date, format="DD.MM.YYYY")
    else:
        start, end = presets[choice]
    start, end = max(start, min_date), min(end, max_date)
    return start, end, choice


def in_range(df: pd.DataFrame, start: date, end: date) -> pd.DataFrame:
    return df[(df["date"] >= pd.Timestamp(start)) & (df["date"] < pd.Timestamp(end) + pd.Timedelta(days=1))]


# --- Sections -----------------------------------------------------------------


def change(current: float, previous: float):
    """Relative change for st.metric, or None without a comparison."""
    if previous is None or previous == 0:
        return None
    return f"{de((current / previous - 1) * 100, 0)} %"


def kpi_row(receipts, previous, start, end):
    days = (end - start).days + 1
    weeks = max(days / 7, 1)
    spent = receipts["total"].sum()
    count = len(receipts)
    average = spent / count if count else 0
    saved = receipts["saved"].sum()

    prev_spent = previous["total"].sum() if previous is not None else None
    prev_count = len(previous) if previous is not None else None
    prev_average = prev_spent / prev_count if previous is not None and prev_count else None
    prev_saved = previous["saved"].sum() if previous is not None else None

    description = "ggü. Vorzeitraum" if previous is not None else None

    cols = st.columns(5)
    cols[0].metric(
        "Ausgaben", eur(spent), change(spent, prev_spent), delta_color="inverse",
        delta_description=description, border=True,
    )
    cols[1].metric(
        "Einkäufe", de(count, 0), change(count, prev_count), delta_color="off",
        delta_description=description, border=True,
    )
    cols[2].metric(
        "Ø pro Einkauf", eur(average), change(average, prev_average), delta_color="inverse",
        delta_description=description, border=True,
    )
    cols[3].metric(
        "Einkäufe pro Woche", de(count / weeks, 1), border=True,
        help=f"{de(receipts['lines'].mean(), 1)} Artikel pro Einkauf im Schnitt",
    )
    cols[4].metric(
        "Gespart", eur(saved), change(saved, prev_saved),
        delta_description=description, border=True,
        help=f"{pct(saved / spent * 100 if spent else 0, 1)} deiner Ausgaben: Lidl Plus, Preisvorteile und Rabatte",
    )


def periods(receipts: pd.DataFrame, granularity: str) -> pd.DataFrame:
    rule = {"Monat": "MS", "Woche": "W-MON", "Tag": "D"}[granularity]
    grouped = receipts.set_index("date").resample(rule, label="left", closed="left")
    df = pd.DataFrame({"Ausgaben": grouped["total"].sum(), "Einkäufe": grouped["total"].count()}).reset_index()
    df["Ø pro Einkauf"] = (df["Ausgaben"] / df["Einkäufe"].where(df["Einkäufe"] > 0)).fillna(0)
    if granularity == "Monat":
        df["Zeitraum"] = df["date"].map(month_label)
    elif granularity == "Woche":
        df["Zeitraum"] = df["date"].map(lambda d: f"KW {d.isocalendar().week}/{d.isocalendar().year} (ab {d:%d.%m.})")
    else:
        df["Zeitraum"] = df["date"].map(lambda d: f"{WEEKDAYS_SHORT[d.weekday()]}, {d:%d.%m.%Y}")
    df["Ausgaben (€)"] = df["Ausgaben"].map(eur)
    df["Ø Einkauf (€)"] = df["Ø pro Einkauf"].map(eur)
    df["Kumuliert"] = df["Ausgaben"].cumsum()
    df["Kumuliert (€)"] = df["Kumuliert"].map(eur)
    return df


def section_timeline(receipts: pd.DataFrame):
    left, right = st.columns([3, 2])
    granularity = left.segmented_control("Auflösung", ["Monat", "Woche", "Tag"], default="Monat", required=True)
    view = right.segmented_control("Ansicht", ["Je Zeitraum", "Kumuliert"], default="Je Zeitraum", required=True)

    df = periods(receipts, granularity)
    axis_format = {"Monat": "%m/%y", "Woche": "%d.%m.%y", "Tag": "%d.%m.%y"}[granularity]
    df["Achse"] = df["date"].dt.strftime(axis_format)
    tooltip = ["Zeitraum:N", "Ausgaben (€):N", "Einkäufe:Q", "Ø Einkauf (€):N"]

    if view == "Kumuliert":
        chart = alt.Chart(df).mark_area(
            line={"color": COLORS["series"][0], "strokeWidth": 2}, color=COLORS["series"][0], opacity=0.15
        ).encode(
            x=alt.X("date:T", title=None, axis=alt.Axis(format=axis_format, labelOverlap=True, grid=False, tickCount="month")),
            y=alt.Y("Kumuliert:Q", title="Ausgaben kumuliert (€)"), tooltip=tooltip + ["Kumuliert (€):N"])
        show(chart.properties(height=CHART_HEIGHT))
        return

    # One band per period: a time axis would draw hairline bars and repeat labels
    x = alt.X("Achse:O", sort=df["Achse"].tolist(), title=None, axis=alt.Axis(labelAngle=0, labelOverlap=True))
    bars = alt.Chart(df).mark_bar(**bar()).encode(
        x=x, y=alt.Y("Ausgaben:Q", title=f"Ausgaben je {granularity} (€)"), tooltip=tooltip
    )
    mean = df["Ausgaben"].mean()
    rule = alt.Chart(pd.DataFrame({"y": [mean]})).mark_rule(strokeDash=[4, 4], color=COLORS["muted"]).encode(y="y:Q")
    show((bars + rule).properties(height=CHART_HEIGHT))
    st.caption(f"Gestrichelte Linie: im Schnitt {eur(mean)} pro {granularity}.")


def section_records(receipts: pd.DataFrame):
    biggest = receipts.loc[receipts["total"].idxmax()]
    most = receipts.loc[receipts["lines"].idxmax()]
    months = receipts.set_index("date")["total"].resample("MS").sum()
    top_month = months.idxmax()

    cols = st.columns(3)
    cols[0].metric("Teuerster Einkauf", eur(biggest["total"]), f"am {de_date(biggest['date'])}", delta_color="off", delta_arrow="off", border=True)
    cols[1].metric("Größter Einkauf", f"{most['lines']} Artikel", f"am {de_date(most['date'])}", delta_color="off", delta_arrow="off", border=True)
    cols[2].metric("Teuerster Monat", eur(months.max()), month_label(top_month), delta_color="off", delta_arrow="off", border=True)


def section_years(receipts: pd.DataFrame):
    df = receipts.assign(year=receipts["date"].dt.year, month=receipts["date"].dt.to_period("M"))
    years = df.groupby("year").agg(
        Einkäufe=("total", "size"),
        Ausgaben=("total", "sum"),
        Gespart=("saved", "sum"),
        Monate=("month", "nunique"),
    )
    years["Ø pro Einkauf"] = years["Ausgaben"] / years["Einkäufe"]
    years["Ø pro Monat"] = years["Ausgaben"] / years["Monate"]
    years = years.reset_index().rename(columns={"year": "Jahr"})
    years["Jahr"] = years["Jahr"].astype(str)
    for column in ["Ausgaben", "Ø pro Einkauf", "Ø pro Monat", "Gespart"]:
        years[column] = years[column].map(eur)
    st.dataframe(
        years[["Jahr", "Einkäufe", "Ausgaben", "Ø pro Einkauf", "Ø pro Monat", "Gespart"]],
        hide_index=True,
        width="stretch",
        column_config={
            "Ø pro Monat": st.column_config.TextColumn(help="Ausgaben geteilt durch die Monate mit Einkäufen"),
        },
    )


def section_basket_sizes(receipts: pd.DataFrame):
    edges = [0, 5, 10, 15, 20, 30, 50, float("inf")]
    labels = ["unter 5 €", "5–10 €", "10–15 €", "15–20 €", "20–30 €", "30–50 €", "über 50 €"]
    buckets = pd.cut(receipts["total"], bins=edges, labels=labels, right=False)
    df = buckets.value_counts().reindex(labels, fill_value=0).rename_axis("Betrag").reset_index(name="Einkäufe")
    df["Anteil"] = (df["Einkäufe"] / df["Einkäufe"].sum() * 100).map(lambda v: pct(v))
    chart = alt.Chart(df).mark_bar(**bar()).encode(
        x=alt.X("Betrag:N", sort=labels, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("Einkäufe:Q", title="Einkäufe"),
        tooltip=["Betrag:N", "Einkäufe:Q", "Anteil:N"],
    )
    show(chart.properties(height=CHART_HEIGHT))


# --- Habits ---


def section_habits(receipts: pd.DataFrame):
    timed = receipts.dropna(subset=["hour"])
    untimed = len(receipts) - len(timed)

    by_day = receipts.groupby("weekday")["total"].agg(["size", "mean"])
    favourite_day = by_day["size"].idxmax()
    priciest_day = by_day["mean"].idxmax()

    days = receipts["date"].drop_duplicates().sort_values().reset_index(drop=True)
    gaps = days.diff().dt.days
    multi_days = int((receipts.groupby("date").size() > 1).sum())

    row1 = st.columns(4)
    row1[0].metric(
        "Lieblingstag", WEEKDAYS[favourite_day],
        f"{pct(by_day['size'].max() / len(receipts) * 100)} der Einkäufe", delta_color="off", delta_arrow="off", border=True,
    )
    row1[1].metric(
        "Teuerster Wochentag", WEEKDAYS[priciest_day],
        f"Ø {eur(by_day['mean'].max())} pro Einkauf", delta_color="off", delta_arrow="off", border=True,
    )
    if not timed.empty:
        by_hour = timed.groupby("hour").size()
        peak = int(by_hour.idxmax())
        row1[2].metric(
            "Stoßzeit", f"{peak}–{peak + 1} Uhr",
            f"{pct(by_hour.max() / len(timed) * 100)} der Einkäufe", delta_color="off", delta_arrow="off", border=True,
        )
    else:
        row1[2].metric("Stoßzeit", "–", border=True)
    row1[3].metric(
        "Ø Abstand", f"{de(gaps.mean(), 1)} Tage" if len(days) > 1 else "–",
        "zwischen zwei Einkaufstagen", delta_color="off", delta_arrow="off", border=True,
    )

    row2 = st.columns(4)
    if len(days) > 1:
        longest = gaps.idxmax()
        row2[0].metric(
            "Längste Pause", f"{int(gaps.max())} Tage",
            f"{days[longest - 1]:%d.%m.} – {days[longest]:%d.%m.%Y}",
            delta_color="off", delta_arrow="off", border=True,
        )
    else:
        row2[0].metric("Längste Pause", "–", border=True)
    if not timed.empty:
        earliest = timed.loc[timed["time"].idxmin()]
        latest = timed.loc[timed["time"].idxmax()]
        row2[1].metric("Frühester Einkauf", f"{earliest['time']} Uhr", f"am {de_date(earliest['date'])}", delta_color="off", delta_arrow="off", border=True)
        row2[2].metric("Spätester Einkauf", f"{latest['time']} Uhr", f"am {de_date(latest['date'])}", delta_color="off", delta_arrow="off", border=True)
    else:
        row2[1].metric("Frühester Einkauf", "–", border=True)
        row2[2].metric("Spätester Einkauf", "–", border=True)
    row2[3].metric(
        "Mehrmals am Tag", f"{multi_days} Tage",
        "mit zwei oder mehr Einkäufen", delta_color="off", delta_arrow="off", border=True,
    )

    st.markdown("#### Wann kaufst du ein?")
    measure = st.segmented_control(
        "Kennzahl", ["Anzahl Einkäufe", "Ø pro Einkauf", "Ausgaben gesamt"], default="Anzahl Einkäufe", required=True
    )
    field = {"Anzahl Einkäufe": "Einkäufe", "Ø pro Einkauf": "Ø pro Einkauf", "Ausgaben gesamt": "Ausgaben"}[measure]
    y_title = {"Einkäufe": "Einkäufe", "Ø pro Einkauf": "Ø pro Einkauf (€)", "Ausgaben": "Ausgaben (€)"}[field]

    def summary(df: pd.DataFrame, key: str, keys: list) -> pd.DataFrame:
        out = df.groupby(key)["total"].agg(Einkäufe="size", Ausgaben="sum").reindex(keys, fill_value=0)
        out["Ø pro Einkauf"] = (out["Ausgaben"] / out["Einkäufe"].where(out["Einkäufe"] > 0)).fillna(0)
        out = out.rename_axis(key).reset_index()
        out["Ausgaben (€)"] = out["Ausgaben"].map(eur)
        out["Ø Einkauf (€)"] = out["Ø pro Einkauf"].map(eur)
        return out

    tooltip = ["Einkäufe:Q", "Ausgaben (€):N", "Ø Einkauf (€):N"]
    left, right = st.columns(2)

    weekdays = summary(receipts, "weekday", list(range(7)))
    weekdays = weekdays[(weekdays["weekday"] < 6) | (weekdays["Einkäufe"] > 0)]  # Lidl is closed on Sundays
    weekdays["Wochentag"] = weekdays["weekday"].map(lambda d: WEEKDAYS[d])
    with left:
        st.caption("Nach Wochentag")
        show(
            alt.Chart(weekdays).mark_bar(**bar()).encode(
                x=alt.X("Wochentag:N", sort=WEEKDAYS, title=None, axis=alt.Axis(labelAngle=0)),
                y=alt.Y(f"{field}:Q", title=y_title),
                tooltip=["Wochentag:N"] + tooltip,
            ).properties(height=CHART_HEIGHT)
        )

    with right:
        st.caption("Nach Uhrzeit")
        if timed.empty:
            st.info("Für diesen Zeitraum gibt es keine Uhrzeiten.")
        else:
            hours = list(range(int(timed["hour"].min()), int(timed["hour"].max()) + 1))
            by_hour = summary(timed, "hour", hours)
            by_hour["Uhrzeit"] = by_hour["hour"].map(lambda h: f"{h}–{h + 1} Uhr")
            show(
                alt.Chart(by_hour).mark_bar(**bar()).encode(
                    x=alt.X("hour:O", title="Uhrzeit (volle Stunde)", axis=alt.Axis(labelAngle=0)),
                    y=alt.Y(f"{field}:Q", title=y_title),
                    tooltip=["Uhrzeit:N"] + tooltip,
                ).properties(height=CHART_HEIGHT)
            )

    if not timed.empty:
        st.markdown("#### Wochentag × Uhrzeit")
        grid = timed.groupby(["weekday", "hour"]).size().reset_index(name="Einkäufe")
        grid["hour"] = grid["hour"].astype(int)
        grid["Wochentag"] = grid["weekday"].map(lambda d: WEEKDAYS[d])
        grid["Uhrzeit"] = grid["hour"].map(lambda h: f"{h}–{h + 1} Uhr")
        day_order = [WEEKDAYS[d] for d in range(7) if d < 6 or d in grid["weekday"].values]
        heatmap = alt.Chart(grid).mark_rect(cornerRadius=3, stroke=None).encode(
            x=alt.X("hour:O", title="Uhrzeit (volle Stunde)", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("Wochentag:N", sort=day_order, title=None),
            color=alt.Color("Einkäufe:Q", scale=alt.Scale(range=COLORS["sequential"]), legend=alt.Legend(title="Einkäufe")),
            tooltip=["Wochentag:N", "Uhrzeit:N", "Einkäufe:Q"],
        )
        show(heatmap.properties(height=260))

    if untimed:
        st.caption(
            f"{untimed} Kassenbons haben noch keine Uhrzeit und fehlen in den Uhrzeit-Auswertungen. "
            "`python get_data.py initial --refresh` liest alle Bons neu ein und ergänzt sie."
        )


# --- Basket ---


def section_basket(receipts: pd.DataFrame, items: pd.DataFrame, all_items: pd.DataFrame):
    products = items[~items["is_pfand"]]
    if products.empty:
        st.info("Keine Artikel in diesem Zeitraum.")
        return

    # Over the whole history every product is "new", so look at the last 90 days then
    first_seen = all_items[~all_items["is_pfand"]].groupby("name")["date"].min()
    since = receipts["date"].min()
    new_label = "zum ersten Mal gekauft"
    if since <= all_items["date"].min():
        since = receipts["date"].max() - pd.Timedelta(days=90)
        new_label = "in den letzten 90 Tagen"
    new_names = first_seen[first_seen.index.isin(products["name"]) & (first_seen >= since)]
    in_receipts = products.groupby("name")["receipt_id"].nunique()
    staple = in_receipts.idxmax()

    cols = st.columns(4)
    cols[0].metric("Verschiedene Produkte", de(products["name"].nunique(), 0), border=True)
    cols[1].metric("Ø Artikel pro Einkauf", de(receipts["lines"].mean(), 1), border=True)
    cols[2].metric("Neu entdeckt", de(len(new_names), 0), new_label, delta_color="off", delta_arrow="off", border=True)
    cols[3].metric(
        "Stammprodukt", staple,
        f"in {pct(in_receipts.max() / len(receipts) * 100)} der Einkäufe", delta_color="off", delta_arrow="off", border=True,
        help=f"{staple}: in {in_receipts.max()} von {len(receipts)} Einkäufen",
    )

    st.markdown("#### Meistgekaufte Artikel")
    left, right = st.columns([3, 1])
    mode = left.segmented_control(
        "Sortieren nach", ["Häufigkeit", "Ausgaben", "Menge"], default="Häufigkeit", required=True,
        help="Häufigkeit: in wie vielen Einkäufen der Artikel vorkommt",
    )
    top_n = right.select_slider("Anzahl", options=[10, 15, 20, 30], value=15)

    grouped = products.groupby("name").agg(
        Häufigkeit=("receipt_id", "nunique"),
        Ausgaben=("value", "sum"),
        Menge=("quantity", "sum"),
        Einheit=("unit", "first"),
    ).reset_index().rename(columns={"name": "Artikel"})
    ranked = grouped.sort_values(mode, ascending=False).head(top_n)
    ranked["Ausgaben (€)"] = ranked["Ausgaben"].map(eur)
    ranked["Menge "] = ranked.apply(
        lambda r: f"{de(r['Menge'], 2)} kg" if r["Einheit"] == "kg" else f"{de(r['Menge'], 0)} Stück", axis=1
    )
    ranked["In Einkäufen"] = ranked["Häufigkeit"].map(lambda n: f"{n} von {len(receipts)}")
    x_title = {"Häufigkeit": "Anzahl Einkäufe mit diesem Artikel", "Ausgaben": "Ausgaben (€)", "Menge": "Menge (Stück bzw. kg)"}[mode]
    chart = alt.Chart(ranked).mark_bar(**bar()).encode(
        x=alt.X(f"{mode}:Q", title=x_title),
        y=alt.Y("Artikel:N", sort="-x", title=None, axis=alt.Axis(labelLimit=240, labelOverlap=False)),
        tooltip=["Artikel:N", "In Einkäufen:N", "Ausgaben (€):N", "Menge :N"],
    )
    show(chart.properties(height=24 * len(ranked) + 30))

    left, right = st.columns(2)
    with left:
        st.markdown("#### Wie groß sind deine Einkäufe?")
        section_basket_sizes(receipts)
    with right:
        st.markdown("#### Zuletzt neu entdeckt")
        if new_names.empty:
            st.caption("In diesem Zeitraum kein neues Produkt.")
        else:
            latest = new_names.sort_values(ascending=False).head(10)
            table = pd.DataFrame(
                {
                    "Artikel": latest.index,
                    "Zum ersten Mal": latest.dt.strftime("%d.%m.%Y").values,
                    "Seitdem gekauft": [f"{in_receipts.get(name, 0)}×" for name in latest.index],
                }
            )
            st.dataframe(table, hide_index=True, width="stretch")


# --- Prices ---


def price_changes(items: pd.DataFrame) -> pd.DataFrame:
    """Compare the regular price at the start and at the end of the range.

    Purchases at an offer price are left out (see mark_offers). The median of
    the first and the last three regular purchases evens out what is left.
    Only articles bought at least 6 times over half a year count, with at
    least 4 purchases at the regular price.
    """
    products = items[~items["is_pfand"] & (items["price"] > 0)].sort_values("date")
    rows = []
    for (name, unit), group in products.groupby(["name", "unit"]):
        if len(group) < 6 or (group["date"].iloc[-1] - group["date"].iloc[0]).days < 180:
            continue
        regular = group[~group["offer"]]
        if len(regular) < 4:
            continue
        before = regular["price"].iloc[:3].median()
        now = regular["price"].iloc[-3:].median()
        rows.append(
            {
                "Artikel": name,
                "Einheit": "€/kg" if unit == "kg" else "€/Stück",
                "Vorher": before,
                "Jetzt": now,
                "Änderung": (now / before - 1) * 100,
                "Seit": group["date"].iloc[0],
                "Käufe": len(group),
                "Davon Angebot": int(group["offer"].sum()),
            }
        )
    return pd.DataFrame(rows)


def section_prices(items: pd.DataFrame):
    changes = price_changes(items)
    if changes.empty:
        st.info("Für Preisvergleiche braucht es einen längeren Zeitraum (mindestens ein halbes Jahr).")
    else:
        # A price that doubles is almost always another pack size under the same name
        outliers = changes[changes["Änderung"].abs() >= 100]
        changes = changes[changes["Änderung"].abs() < 100]
        moved = changes[changes["Änderung"].abs() >= 0.5]
        up = moved[moved["Änderung"] > 0]

        weights = changes["Käufe"] * changes["Vorher"]
        basket = (changes["Änderung"] * weights).sum() / weights.sum() if weights.sum() else 0

        products = items[~items["is_pfand"] & (items["price"] > 0)]
        cols = st.columns(5)
        cols[0].metric(
            "Deine Preisentwicklung", f"{'+' if basket > 0 else ''}{pct(basket, 1)}", border=True,
            help="Durchschnittliche Änderung der Normalpreise deiner Stammartikel, gewichtet nach dem, was du für sie ausgegeben hast",
        )
        cols[1].metric("Teurer geworden", f"{len(up)} Artikel", border=True)
        cols[2].metric("Günstiger geworden", f"{len(moved) - len(up)} Artikel", border=True)
        cols[3].metric("Preis gleich", f"{len(changes) - len(moved)} Artikel", border=True)
        cols[4].metric(
            "Zum Angebotspreis", pct(products["offer"].mean() * 100 if len(products) else 0),
            "deiner Artikelkäufe", delta_color="off", delta_arrow="off", border=True,
            help="Käufe, deren Preis deutlich unter dem Preis davor und danach lag",
        )

        st.markdown("#### Größte Preisänderungen deiner Stammartikel")
        top = pd.concat([moved.nlargest(10, "Änderung"), moved.nsmallest(10, "Änderung")]).drop_duplicates("Artikel")
        top["Richtung"] = top["Änderung"].map(lambda v: "teurer" if v > 0 else "günstiger")
        top["Preis"] = top.apply(lambda r: f"{eur(r['Vorher'])} → {eur(r['Jetzt'])} ({r['Einheit']})", axis=1)
        top["Änderung (%)"] = top["Änderung"].map(lambda v: f"{'+' if v > 0 else ''}{pct(v, 1)}")
        top["Erster Kauf"] = top["Seit"].map(de_date)
        chart = alt.Chart(top).mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X("Änderung:Q", title="Preisänderung (%)"),
            y=alt.Y("Artikel:N", sort="-x", title=None, axis=alt.Axis(labelLimit=240, labelOverlap=False)),
            color=alt.Color(
                "Richtung:N",
                scale=alt.Scale(domain=["teurer", "günstiger"], range=[COLORS["up"], COLORS["down"]]),
                legend=alt.Legend(title=None, orient="top"),
            ),
            tooltip=["Artikel:N", "Preis:N", "Änderung (%):N", "Erster Kauf:N", "Käufe:Q", "Davon Angebot:Q"],
        )
        show(chart.properties(height=26 * len(top) + 40))
        st.caption(
            "Verglichen wird der Normalpreis am Anfang und am Ende des Zeitraums (Median der ersten und der letzten "
            "drei Käufe). Käufe zum Angebotspreis zählen nicht: Ein Preis gilt als Angebot, wenn er mindestens "
            "10 % unter dem Preis lag, den der Artikel in den vier Monaten davor und danach hatte. Rabatte und "
            "Lidl Plus Coupons stehen als eigene Zeile auf dem Bon und ändern den Artikelpreis nicht. "
            "Berücksichtigt sind Artikel, die du mindestens sechsmal über ein halbes Jahr gekauft hast, "
            "davon mindestens viermal zum Normalpreis."
            + (f" {len(outliers)} Artikel mit mehr als 100 % Änderung sind ausgeblendet, meist ist es eine andere Packungsgröße." if len(outliers) else "")
        )
        with st.expander("Alle Stammartikel als Tabelle"):
            st.dataframe(
                changes.sort_values("Änderung", ascending=False),
                hide_index=True,
                width="stretch",
                column_config={
                    "Vorher": st.column_config.NumberColumn(format="%.2f €"),
                    "Jetzt": st.column_config.NumberColumn(format="%.2f €"),
                    "Änderung": st.column_config.NumberColumn("Änderung", format="%.1f %%"),
                    "Seit": st.column_config.DateColumn("Erster Kauf", format="DD.MM.YYYY"),
                },
            )

    st.markdown("#### Preisverlauf eines Artikels")
    products = items[~items["is_pfand"] & (items["price"] > 0)]
    counts = products.groupby("name").size()
    options = counts[counts >= 3].sort_values(ascending=False)
    if options.empty:
        st.caption("Kein Artikel wurde in diesem Zeitraum oft genug gekauft.")
        return
    name = st.selectbox(
        "Artikel", options.index.tolist(), format_func=lambda n: f"{n} ({options[n]}× gekauft)"
    )
    history = products[products["name"] == name].sort_values("date").copy()
    history["Datum"] = history["date"].map(de_date)
    history["Preis (€)"] = history["price"].map(eur)
    history["Preisart"] = history["offer"].map({False: "Normalpreis", True: "Angebotspreis"})
    unit = "€/kg" if history["unit"].iloc[0] == "kg" else "€/Stück"
    # At most one tick per month, else short spans repeat the same month label
    x = alt.X("date:T", title=None, axis=alt.Axis(format="%m/%y", grid=False, tickCount="month", labelOverlap=True))
    y = alt.Y(
        "price:Q", title=f"Preis ({unit})", scale=alt.Scale(zero=False, padding=12),
        axis=alt.Axis(labelExpr="replace(format(datum.value, '.2f'), '.', ',') + ' €'"),
    )
    kinds = ["Normalpreis", "Angebotspreis"]
    line = alt.Chart(history[~history["offer"]]).mark_line(
        interpolate="step-after", strokeWidth=2, color=COLORS["series"][0]
    ).encode(x=x, y=y)
    points = alt.Chart(history).mark_point(size=64, filled=True, opacity=1).encode(
        x=x, y=y,
        color=alt.Color("Preisart:N", scale=alt.Scale(domain=kinds, range=COLORS["series"][:2]), legend=alt.Legend(title=None, orient="top")),
        shape=alt.Shape("Preisart:N", scale=alt.Scale(domain=kinds, range=["circle", "triangle-down"]), legend=alt.Legend(title=None, orient="top")),
        tooltip=["Datum:N", "Preis (€):N", "Preisart:N"],
    )
    show((line + points).properties(height=280))
    offers = int(history["offer"].sum())
    if offers:
        st.caption(f"{offers} von {len(history)} Käufen lagen deutlich unter dem Normalpreis. Die Linie folgt nur dem Normalpreis.")


# --- Savings ---


def section_savings(receipts: pd.DataFrame):
    spent = receipts["total"].sum()
    lidlplus = receipts["lidlplus"].sum()
    regular = receipts["regular"].sum()
    sticker = receipts["sticker"].sum()
    saved = lidlplus + regular + sticker
    pfand = receipts["pfand"].sum()

    def share(value):
        return f"{pct(value / spent * 100 if spent else 0, 1)} der Ausgaben"

    cols = st.columns(5)
    cols[0].metric("Gespart gesamt", eur(saved), share(saved), delta_color="off", delta_arrow="off", border=True)
    cols[1].metric("Lidl Plus", eur(lidlplus), share(lidlplus), delta_color="off", delta_arrow="off", border=True)
    cols[2].metric("Preisvorteile & Rabatte", eur(regular), share(regular), delta_color="off", delta_arrow="off", border=True)
    cols[3].metric(
        "Sticker-Rabatte", eur(sticker), f"{int((receipts['sticker'] > 0).sum())} Einkäufe",
        delta_color="off", delta_arrow="off", border=True, help="Reduzierte Ware mit „RABATT X%“-Aufkleber",
    )
    cols[4].metric(
        "Pfand zurück", eur(pfand), f"{int((receipts['pfand'] > 0).sum())} Rückgaben",
        delta_color="off", delta_arrow="off", border=True, help="Pfandrückgaben zählen nicht als Ersparnis",
    )

    with_saving = (receipts["saved"] > 0).mean() * 100
    best = receipts.loc[receipts["saved"].idxmax()]
    st.caption(
        f"Bei {pct(with_saving)} deiner Einkäufe hast du etwas gespart. "
        f"Am meisten am {de_date(best['date'])}: {eur(best['saved'])} bei einem Einkauf über {eur(best['total'])}."
    )

    st.markdown("#### Ersparnisse pro Monat")
    monthly = receipts.set_index("date")[["lidlplus", "regular", "sticker"]].resample("MS").sum()
    monthly.columns = SAVINGS_KINDS
    df = monthly.reset_index().melt("date", var_name="Art", value_name="Betrag")
    df["Monat"] = df["date"].map(month_label)
    df["Betrag (€)"] = df["Betrag"].map(eur)
    df["Reihenfolge"] = df["Art"].map(SAVINGS_KINDS.index)
    chart = alt.Chart(df).mark_bar(stroke=None).encode(
        x=alt.X("yearmonth(date):O", title=None, axis=alt.Axis(format="%m/%y", labelAngle=0, labelOverlap=True)),
        y=alt.Y("sum(Betrag):Q", title="Gespart (€)"),
        color=alt.Color(
            "Art:N",
            scale=alt.Scale(domain=SAVINGS_KINDS, range=COLORS["series"]),
            legend=alt.Legend(title=None, orient="top"),
        ),
        order=alt.Order("Reihenfolge:Q"),
        tooltip=["Monat:N", "Art:N", "Betrag (€):N"],
    )
    show(chart.properties(height=CHART_HEIGHT))


# --- Page ---------------------------------------------------------------------


all_receipts, all_items, skipped = read_data()
if all_receipts.empty:
    st.warning("Es sind noch keine Kassenbons mit Artikeln gespeichert.")
    st.stop()

min_date = all_receipts["date"].min().date()
max_date = all_receipts["date"].max().date()
start, end, preset = choose_range(min_date, max_date)

receipts = in_range(all_receipts, start, end)
items = in_range(all_items, start, end)

# The same span right before, to compare with; only if the data covers it
span = end - start + timedelta(days=1)
previous = None
if preset != "Gesamter Zeitraum" and start - span >= min_date:
    previous = in_range(all_receipts, start - span, start - timedelta(days=1))

st.sidebar.caption(f"{len(all_receipts)} Kassenbons vom {de_date(min_date)} bis {de_date(max_date)}")
if skipped:
    st.sidebar.caption(f"{skipped} Kassenbons ohne Artikel sind ausgeblendet.")

st.title("Lidl Plus Dashboard")
st.caption(f"{de_date(start)} – {de_date(end)} · {len(receipts)} Einkäufe")

if receipts.empty:
    st.info("Für diesen Zeitraum gibt es keine Kassenbons.")
    st.stop()

kpi_row(receipts, previous, start, end)

tab_timeline, tab_habits, tab_basket, tab_prices, tab_savings = st.tabs(
    ["Verlauf", "Gewohnheiten", "Warenkorb", "Preise", "Ersparnisse"]
)

with tab_timeline:
    section_timeline(receipts)
    section_records(receipts)
    st.markdown("#### Jahresvergleich")
    section_years(receipts)

with tab_habits:
    section_habits(receipts)

with tab_basket:
    section_basket(receipts, items, all_items)

with tab_prices:
    section_prices(items)

with tab_savings:
    section_savings(receipts)
