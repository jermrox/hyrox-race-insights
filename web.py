"""
Hyrox Race Insights – Web ✨

A point-and-click website for the same analysis that app.py prints in the
terminal. Pick a race from dropdowns, search for your name, and get charts
showing where you gained and lost time against the field.

Run locally:
    pip install -e .
    python web.py            # then open http://127.0.0.1:8050

Run in production:
    gunicorn web:server --bind 0.0.0.0:$PORT
"""

from __future__ import annotations

import base64
import io
import math
import os
from functools import lru_cache
from typing import Any, Optional

import dash_bootstrap_components as dbc
import pandas as pd
import plotly.graph_objects as go
import pyrox
from dash import Dash, Input, Output, State, dash_table, dcc, html, no_update
from rich.console import Console

from app import COUNTRY_FLAGS, HyroxRaceInsights, clean_records

# --- Palette (blue/red diverging pair: readable with colour-vision deficiency) ---
FASTER = "#257de0"  # gaining time on the field
SLOWER = "#ec4647"  # losing time to the field
NEUTRAL = "#9c9c9c"
TEXT = "#191919"
TEXT_MUTED = "#666666"
GRID = "#e6e6e6"
ATHLETE = "#191919"

GENDER_OPTIONS = [
    {"label": "Men", "value": "male"},
    {"label": "Women", "value": "female"},
    {"label": "Mixed (doubles only)", "value": "mixed"},
]
DIVISION_OPTIONS = [
    {"label": "Open", "value": "open"},
    {"label": "Pro", "value": "pro"},
    {"label": "Doubles", "value": "doubles"},
    {"label": "Pro Doubles", "value": "pro_doubles"},
]

# Short, generic training pointers shown next to an athlete's weakest events.
EVENT_TIPS: dict[str, str] = {
    "Run": "Add one threshold run a week (e.g. 4–6 × 1 km at goal race pace) and practise running straight out of a station.",
    "SkiErg": "Work on long, hip-driven pulls at a steady stroke rate; 4 × 500 m intervals build pacing.",
    "Sled Push": "Low body angle, short fast steps. Train heavy pushes over short distances and leg strength.",
    "Sled Pull": "Use your legs and body weight, not just arms. Hand-over-hand rope pulls and back strength help.",
    "Burpee Broad Jump": "Find a rhythm you can hold without stopping; practise step-up burpees and jump efficiency.",
    "RowErg": "Drive with the legs first, hold ~26–30 spm, and use the row to control your heart rate.",
    "Farmer's Carry": "Grip endurance is the limiter: heavy carries and dead hangs. Avoid putting the kettlebells down.",
    "Sandbag Lunges": "Train walking lunges under fatigue; keep the bag high on the shoulders and steps consistent.",
    "Wall Balls": "Break sets before you fail (e.g. sets of 15–20), and train wall balls after a hard run.",
    "Roxzone": "Free time! Rehearse transitions, know the layout, and jog—don't walk—between stations.",
}

quiet_console = Console(quiet=True)
client = pyrox.PyroxClient()


# ---------------------------------------------------------------------------
# Data access (cached so repeat look-ups are instant)
# ---------------------------------------------------------------------------


@lru_cache(maxsize=8)
def get_seasons() -> list[int]:
    return sorted(client.list_seasons(), reverse=True)


@lru_cache(maxsize=32)
def get_races(season: int) -> list[dict[str, str]]:
    races = client.list_races(season=season)
    races = races.sort_values(["location", "year"])
    counts = races["location"].value_counts()
    options = []
    for _, row in races.iterrows():
        location = str(row["location"])
        year = int(row["year"]) if pd.notna(row["year"]) else None
        label = location.replace("-", " ").title()
        if year is not None and counts[location] > 1:
            label += f" ({year})"
        elif year is not None:
            label += f" – {year}"
        options.append({"label": label, "value": f"{location}|{year or ''}"})
    return options


@lru_cache(maxsize=64)
def get_race_records(
    season: int, location: str, year: Optional[int], gender: str, division: str
) -> tuple[dict[str, Any], ...]:
    params: dict[str, Any] = {
        "season": season,
        "location": location,
        "gender": gender,
        "division": division,
    }
    if year is not None:
        params["year"] = year
    race = client.get_race(**params)
    return tuple(clean_records(race.to_dict(orient="records")))


MAX_NAME_OPTIONS = 50


def athlete_options(records: tuple[dict[str, Any], ...] | list[dict[str, Any]]) -> list[dict[str, str]]:
    """Dropdown options for every athlete, fastest first."""
    ranked = sorted(records, key=lambda r: r.get("total_time") or float("inf"))
    return [
        {"label": f"{r['name']} · {fmt_time(r.get('total_time'))}" + (f" · {r['nationality']}" if r.get("nationality") else ""),
         "value": str(r["name"])}
        for r in ranked if r.get("name")
    ]


def name_matches(name: str, query: str) -> bool:
    """True when every word of the query appears in the name, in any order ("Iain Irving" finds "Irving, Iain")."""
    haystack = name.lower().replace(",", " ")
    return all(word in haystack for word in query.lower().replace(",", " ").split())


def parse_race_value(value: str) -> tuple[str, Optional[int]]:
    location, _, year = value.partition("|")
    return location, int(year) if year else None


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------


def fmt_time(minutes: Optional[float]) -> str:
    """Format a time given in minutes as h:mm:ss or m:ss."""
    if minutes is None or (isinstance(minutes, float) and math.isnan(minutes)):
        return "–"
    total = int(round(minutes * 60))
    hours, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    return f"{hours}:{mins:02d}:{secs:02d}" if hours else f"{mins}:{secs:02d}"


def fmt_delta(seconds: float) -> str:
    sign = "-" if seconds < 0 else "+"
    s = int(round(abs(seconds)))
    return f"{sign}{s // 60}:{s % 60:02d}" if s >= 60 else f"{sign}{s}s"


def flag_name(record: dict[str, Any]) -> str:
    names = [n.strip() for n in str(record.get("name", "")).split(",")]
    nats = [n.strip().upper() for n in str(record.get("nationality") or "").split(",") if n.strip()]
    flags = " ".join(COUNTRY_FLAGS.get(n, "") for n in nats).strip()
    name = str(record.get("name", ""))
    return f"{flags} {name}".strip() if flags and names else name


def base_layout(fig: go.Figure, height: int, **kwargs: Any) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=16, t=8, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, system-ui, sans-serif", color=TEXT, size=13),
        hoverlabel=dict(bgcolor="white", font_color=TEXT, bordercolor=GRID),
        bargap=0.35,
        **{"showlegend": False, **kwargs},
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=NEUTRAL, linecolor=GRID, tickfont_color=TEXT_MUTED)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=NEUTRAL, linecolor=GRID, tickfont_color=TEXT_MUTED)
    return fig


GRAPH_CONFIG = {"displayModeBar": False, "responsive": True}


# ---------------------------------------------------------------------------
# Analysis → page sections
# ---------------------------------------------------------------------------


def build_analyser(
    records: list[dict[str, Any]], athlete: str, age_group: Optional[str], hr_df: Optional[pd.DataFrame]
) -> HyroxRaceInsights:
    analyser = HyroxRaceInsights(
        season=0, location="", gender="", division="", athlete_name=athlete,
        age_group=age_group, heart_rate_file="",
    )
    analyser.console = quiet_console
    analyser.race_records = records
    analyser._find_athlete()
    analyser._calculate_averages()
    if hr_df is not None and analyser.athlete_record:
        analyser.heart_rate_data = hr_df
        analyser.total_race_time = analyser.athlete_record.get("total_time") or 0.0
        analyser._parse_heart_rate_columns()
    return analyser


def section(title: str, subtitle: str, body: Any) -> dbc.Card:
    return dbc.Card(
        dbc.CardBody([html.H5(title, className="mb-1"), html.P(subtitle, className="text-muted small mb-3"), body]),
        className="mb-4 shadow-sm border-0",
    )


def kpi(label: str, value: str, note: str = "") -> dbc.Col:
    return dbc.Col(
        dbc.Card(
            dbc.CardBody([
                html.Div(label, className="text-muted small text-uppercase fw-semibold"),
                html.Div(value, className="fs-3 fw-bold"),
                html.Div(note, className="text-muted small"),
            ]),
            className="h-100 shadow-sm border-0",
        ),
        xs=6, md=3, className="mb-3",
    )


def render_report(a: HyroxRaceInsights, field_label: str) -> list[Any]:
    rec = a.athlete_record
    assert rec is not None
    events = [(f, n) for f, n in a.ALL_EVENTS.items() if rec.get(f) is not None and a.averages.get(f)]
    deltas = a._compute_event_deltas()  # (name, delta_sec, delta_pct) in race order
    names = [n for _, n in events]

    # --- KPIs
    finishers = sorted(r["total_time"] for r in a.race_records if r.get("total_time"))
    total = rec.get("total_time")
    place = sum(1 for t in finishers if total is not None and t < total) + 1
    top_pct = place / len(finishers) * 100 if finishers else 0
    net = sum(d for _, d, _ in deltas)
    avg_total = sum(finishers) / len(finishers) if finishers else None
    kpis = dbc.Row([
        kpi("Finish time", fmt_time(total), f"Field average {fmt_time(avg_total)}"),
        kpi("Place", f"{place:,} / {len(finishers):,}", field_label),
        kpi("Top", f"{top_pct:.0f}%", "of finishers in this field"),
        kpi("Vs field average", fmt_delta(net), "faster" if net < 0 else "slower"),
    ])

    # --- 1. Gain / lose time (diverging bars, race order)
    fig_delta = go.Figure(go.Bar(
        y=[n for n, _, _ in deltas], x=[d for _, d, _ in deltas], orientation="h",
        marker=dict(color=[FASTER if d < 0 else SLOWER for _, d, _ in deltas], cornerradius=4),
        customdata=[[fmt_delta(d), p, fmt_time(rec[f]), fmt_time(a.averages[f])] for (f, _), (_, d, p) in zip(events, deltas)],
        hovertemplate="<b>%{y}</b><br>You %{customdata[2]} · field %{customdata[3]}<br>%{customdata[0]} (%{customdata[1]:+.1f}%)<extra></extra>",
    ))
    base_layout(fig_delta, 32 * len(deltas) + 40)
    fig_delta.update_yaxes(autorange="reversed")
    fig_delta.update_xaxes(title_text="← faster · seconds vs field avg · slower →", title_font_color=TEXT_MUTED)

    # --- 2. Race momentum (cumulative gap)
    running, cum = 0.0, []
    for _, d, _ in deltas:
        running += d
        cum.append(running)
    fig_mom = go.Figure()
    fig_mom.add_trace(go.Scatter(
        x=names, y=cum, mode="lines+markers", line=dict(color=ATHLETE, width=2),
        marker=dict(size=9, color=[FASTER if c < 0 else SLOWER for c in cum], line=dict(color="white", width=2)),
        customdata=[[fmt_delta(c), "ahead of" if c < 0 else "behind"] for c in cum],
        hovertemplate="<b>After %{x}</b><br>%{customdata[0]} – %{customdata[1]} the average<extra></extra>",
    ))
    fig_mom.add_hline(y=0, line_color=NEUTRAL, line_dash="dot",
                      annotation_text="field average", annotation_font_color=TEXT_MUTED, annotation_position="top left")
    base_layout(fig_mom, 340, hovermode="x unified")
    fig_mom.update_yaxes(autorange="reversed", title_text="seconds (up = ahead)", title_font_color=TEXT_MUTED)
    fig_mom.update_xaxes(tickangle=-40)

    # --- 3. Runs vs stations
    run_delta = sum(d for (f, _), (_, d, _) in zip(events, deltas) if f in a.RUN_FIELDS)
    station_delta = sum(d for (f, _), (_, d, _) in zip(events, deltas) if f not in a.RUN_FIELDS and f != "roxzone_time")
    rox_delta = sum(d for (f, _), (_, d, _) in zip(events, deltas) if f == "roxzone_time")

    def split_tile(label: str, value: float) -> dbc.Col:
        color = FASTER if value < 0 else SLOWER
        return dbc.Col(html.Div([
            html.Div(label, className="text-muted small text-uppercase fw-semibold"),
            html.Div([html.Span("✓ " if value < 0 else "✗ ", style={"color": color}), fmt_delta(value)], className="fs-4 fw-bold"),
            html.Div("faster than average" if value < 0 else "slower than average", className="small text-muted"),
        ], className="split-tile", style={"borderLeft": f"4px solid {color}"}), xs=12, md=4, className="mb-2")

    split = dbc.Row([split_tile("8 × 1 km runs", run_delta), split_tile("8 stations", station_delta), split_tile("Roxzone", rox_delta)])

    # --- 5. Percentiles
    pct = [(n, a._calculate_percentile(f)) for f, n in events]
    pct = [(n, p) for n, p in pct if p is not None]
    # --- 4. Biggest opportunities
    def tip(name: str) -> str:
        return EVENT_TIPS.get("Run" if name.startswith("Run") else name, "")

    losses = sorted([(n, d, p) for n, d, p in deltas if d > 0], key=lambda x: x[1], reverse=True)[: a.TOP_N_OPPORTUNITIES]
    if losses:
        opp_intro = None
        opp_rows = [(n, f"{fmt_delta(d)} ({p:+.1f}%)", SLOWER) for n, d, p in losses]
    else:
        # Faster than average everywhere: point at the events with the weakest placement instead.
        opp_intro = html.P("You beat the field average on every event, so here are your relatively weakest events by placement.",
                           className="small mb-2")
        opp_rows = [(n, a._percentile_label(p), TEXT) for n, p in sorted(pct, key=lambda x: x[1], reverse=True)[: a.TOP_N_OPPORTUNITIES]]
    opp = html.Div([opp_intro, dbc.ListGroup([
        dbc.ListGroupItem([
            html.Div([html.Span(f"{i}. {n}", className="fw-semibold"), html.Span(value, className="fw-semibold", style={"color": color})],
                     className="d-flex justify-content-between"),
            html.Div(tip(n), className="small text-muted mt-1"),
        ])
        for i, (n, value, color) in enumerate(opp_rows, 1)
    ], flush=True)])

    fig_pct = go.Figure(go.Bar(
        y=[n for n, _ in pct], x=[100 - p for _, p in pct], orientation="h",
        marker=dict(color=[FASTER if p < 50 else SLOWER for _, p in pct], cornerradius=4),
        customdata=[a._percentile_label(p) for _, p in pct],
        hovertemplate="<b>%{y}</b><br>Faster than %{x:.0f}% of the field (%{customdata})<extra></extra>",
    ))
    fig_pct.add_vline(x=50, line_color=NEUTRAL, line_dash="dot")
    base_layout(fig_pct, 32 * len(pct) + 40)
    fig_pct.update_yaxes(autorange="reversed")
    fig_pct.update_xaxes(range=[0, 100], ticksuffix="%", title_text="share of the field you beat", title_font_color=TEXT_MUTED)

    # --- 6. Splits table
    rows = []
    for (f, n), (_, d, p) in zip(events, deltas):
        times = sorted(r[f] for r in a.race_records if r.get(f) is not None)
        rows.append({
            "Event": n, "You": fmt_time(rec[f]), "Field avg": fmt_time(a.averages[f]),
            "Fastest": fmt_time(times[0]) if times else "–", "Delta": fmt_delta(d), "vs avg": f"{p:+.1f}%",
            "_faster": "yes" if d < 0 else "no",
        })
    table = dash_table.DataTable(
        data=rows,
        columns=[{"name": c, "id": c} for c in ["Event", "You", "Field avg", "Fastest", "Delta", "vs avg"]],
        style_as_list_view=True,
        style_table={"overflowX": "auto"},
        style_cell={"fontFamily": "Inter, system-ui, sans-serif", "padding": "8px", "textAlign": "left", "border": "none", "borderBottom": f"1px solid {GRID}"},
        style_header={"fontWeight": "600", "color": TEXT_MUTED, "backgroundColor": "transparent"},
        style_data_conditional=[
            {"if": {"filter_query": '{_faster} = "yes"', "column_id": c}, "color": FASTER, "fontWeight": "600"} for c in ("Delta", "vs avg")
        ] + [
            {"if": {"filter_query": '{_faster} = "no"', "column_id": c}, "color": SLOWER, "fontWeight": "600"} for c in ("Delta", "vs avg")
        ],
    )

    out: list[Any] = [
        html.H3(flag_name(rec), className="mt-2 mb-3"),
        kpis,
        dbc.Row([
            dbc.Col(section("Where you gained and lost time", "Each event compared with the field average. Blue = faster, red = slower.",
                            dcc.Graph(figure=fig_delta, config=GRAPH_CONFIG)), lg=7),
            dbc.Col([
                section("Runs vs stations", "Where your overall gap comes from.", split),
                section("Biggest opportunities", "Where the most time is up for grabs, with a training pointer for each.", opp),
            ], lg=5),
        ]),
        section("Race momentum", "Your running gap to the field average as the race unfolds.", dcc.Graph(figure=fig_mom, config=GRAPH_CONFIG)),
        dbc.Row([
            dbc.Col(section("Placement per event", "How much of the field you beat at each event. Dotted line = middle of the field.",
                            dcc.Graph(figure=fig_pct, config=GRAPH_CONFIG)), lg=6),
            dbc.Col(section("All splits", "Your time, the field average and the fastest split for every event.", table), lg=6),
        ]),
    ]

    # --- Heart rate (optional)
    if a.heart_rate_data is not None:
        hr = a._hr_per_event(a._hr_avg_values, a._hr_max_values)
        if hr:
            fig_hr = go.Figure()
            fig_hr.add_trace(go.Bar(
                x=[n for n, _, _ in hr], y=[v for _, v, _ in hr], name="Average", marker=dict(color=FASTER, cornerradius=4),
                hovertemplate="<b>%{x}</b><br>Average %{y:.0f} bpm<extra></extra>",
            ))
            fig_hr.add_trace(go.Scatter(
                x=[n for n, _, _ in hr], y=[p for _, _, p in hr], name="Peak", mode="markers",
                marker=dict(color=SLOWER, size=10, symbol="diamond", line=dict(color="white", width=2)),
                hovertemplate="<b>%{x}</b><br>Peak %{y:.0f} bpm<extra></extra>",
            ))
            base_layout(fig_hr, 340, showlegend=True, legend=dict(orientation="h", y=1.1, x=0))
            fig_hr.update_yaxes(title_text="bpm", title_font_color=TEXT_MUTED, rangemode="tozero")
            fig_hr.update_xaxes(tickangle=-40)
            out.append(section("Heart rate by event", "Average (bars) and peak (diamonds) heart rate during each part of the race.",
                               dcc.Graph(figure=fig_hr, config=GRAPH_CONFIG)))
        else:
            out.append(dbc.Alert("Your heart-rate file is shorter than your race, so it couldn't be matched to events.", color="warning"))

    return out


def parse_hr_upload(contents: Optional[str]) -> tuple[Optional[pd.DataFrame], Optional[str]]:
    if not contents:
        return None, None
    try:
        _, encoded = contents.split(",", 1)
        df = pd.read_csv(io.StringIO(base64.b64decode(encoded).decode("utf-8", errors="replace")))
    except Exception as error:  # noqa: BLE001 – any parse failure is shown to the user
        return None, f"Couldn't read the heart-rate CSV ({error})."
    missing = [c for c in HyroxRaceInsights.HR_REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return None, f"Heart-rate CSV is missing column(s): {', '.join(missing)}."
    return df, None


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

app = Dash(
    __name__,
    title="Hyrox Race Insights",
    external_stylesheets=[dbc.themes.BOOTSTRAP, "https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap"],
    suppress_callback_exceptions=True,
)
server = app.server


def label(text: str) -> html.Label:
    return html.Label(text, className="form-label small fw-semibold text-muted mb-1")


controls = dbc.Card(dbc.CardBody([
    html.H5("1 · Find your race", className="mb-3"),
    dbc.Row([
        dbc.Col([label("Season"), dcc.Dropdown(id="season", clearable=False, searchable=False)], xs=6, md=2, className="mb-3"),
        dbc.Col([label("Race"), dcc.Dropdown(id="race", placeholder="Type a city…")], xs=6, md=4, className="mb-3"),
        dbc.Col([label("Division"), dcc.Dropdown(id="division", options=DIVISION_OPTIONS, value="open", clearable=False, searchable=False)], xs=6, md=2, className="mb-3"),
        dbc.Col([label("Category"), dcc.Dropdown(id="gender", options=GENDER_OPTIONS, value="male", clearable=False, searchable=False)], xs=6, md=2, className="mb-3"),
        dbc.Col([label(" "), dbc.Button("Load results", id="load", color="dark", className="w-100")], xs=12, md=2, className="mb-3"),
    ]),
    dcc.Loading(html.Div(id="load-status", className="small"), type="dot", color=ATHLETE),
    html.Div(id="step2", style={"display": "none"}, children=[
        html.Hr(),
        html.H5("2 · Pick an athlete", className="mb-3"),
        dbc.Row([
            dbc.Col([label("Athlete name"), dcc.Dropdown(id="athlete", placeholder="Type your name, e.g. Jane Smith…")], md=5, className="mb-3"),
            dbc.Col([label("Compare against (optional)"), dcc.Dropdown(id="age-group", placeholder="Whole field")], xs=6, md=3, className="mb-3"),
            dbc.Col([label("Heart-rate CSV"),
                     dcc.Upload(id="hr-upload", children=html.Div(id="hr-label", children="Drop or click to add"),
                                className="upload-box", accept=".csv")], xs=6, md=2, className="mb-3"),
            dbc.Col([label(" "), dbc.Button("Show insights", id="analyse", color="primary", className="w-100", disabled=True)], xs=12, md=2, className="mb-3"),
        ]),
    ]),
]), className="mb-4 shadow-sm border-0")

app.layout = html.Div([
    dcc.Store(id="race-key"),
    dbc.Container([
        html.Header([
            html.H1("Hyrox Race Insights", className="fw-bold mb-1"),
            html.P("See where you gained and lost time against everyone in your race – no setup, just pick your race and your name.",
                   className="text-muted mb-0"),
        ], className="py-4"),
        controls,
        dcc.Loading(html.Div(id="report"), type="circle", color=ATHLETE),
        html.Footer([
            "Built on ", html.A("Hyrox Race Insights", href="https://github.com/JamesIves/hyrox-race-insights"),
            " and ", html.A("pyrox-client", href="https://vmatei2.github.io/pyrox-client/"),
            ". Not endorsed by, associated with, or affiliated with Hyrox.",
        ], className="text-muted small py-4"),
    ], fluid="lg"),
])


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------


@app.callback(Output("season", "options"), Output("season", "value"), Input("season", "id"))
def init_seasons(_: str):
    try:
        seasons = get_seasons()
    except Exception:  # noqa: BLE001
        return [], None
    return [{"label": f"Season {s}", "value": s} for s in seasons], seasons[0] if seasons else None


@app.callback(Output("race", "options"), Output("race", "value"), Input("season", "value"))
def update_races(season: Optional[int]):
    if season is None:
        return [], None
    try:
        return get_races(int(season)), None
    except Exception:  # noqa: BLE001
        return [], None


@app.callback(
    Output("race-key", "data"), Output("load-status", "children"), Output("step2", "style"),
    Output("athlete", "options"), Output("athlete", "value"), Output("age-group", "options"), Output("age-group", "value"),
    Input("load", "n_clicks"),
    State("season", "value"), State("race", "value"), State("gender", "value"), State("division", "value"),
    prevent_initial_call=True,
)
def load_race(_: int, season, race, gender, division):
    hidden = {"display": "none"}
    if not season or not race:
        return None, dbc.Alert("Pick a season and a race first.", color="warning", className="py-2 mb-0"), hidden, [], None, [], None
    location, year = parse_race_value(race)
    try:
        records = get_race_records(int(season), location, year, gender, division)
    except Exception:  # noqa: BLE001
        records = ()
    if not records:
        return None, dbc.Alert("No results found for that race, division and category. Try another combination.",
                               color="warning", className="py-2 mb-0"), hidden, [], None, [], None

    athletes = athlete_options(records)[:MAX_NAME_OPTIONS]
    ages = sorted({str(r["age_group"]) for r in records if r.get("age_group")})
    key = {"season": int(season), "location": location, "year": year, "gender": gender, "division": division}
    status = html.Span(f"✓ Loaded {len(records):,} athletes.", className="text-success fw-semibold")
    return key, status, {"display": "block"}, athletes, None, [{"label": f"Age group {a}", "value": a} for a in ages], None


@app.callback(
    Output("athlete", "options", allow_duplicate=True),
    Input("athlete", "search_value"),
    State("athlete", "value"), State("race-key", "data"),
    prevent_initial_call=True,
)
def search_athletes(query: Optional[str], selected: Optional[str], key: Optional[dict]):
    if not key or not query:
        return no_update
    records = get_race_records(key["season"], key["location"], key["year"], key["gender"], key["division"])
    options = [o for o in athlete_options(records) if name_matches(o["value"], query) or o["value"] == selected]
    return options[:MAX_NAME_OPTIONS]


@app.callback(Output("analyse", "disabled"), Input("athlete", "value"))
def toggle_analyse(athlete: Optional[str]):
    return not athlete


@app.callback(Output("hr-label", "children"), Input("hr-upload", "filename"))
def hr_label(filename: Optional[str]):
    return f"✓ {filename}" if filename else "Drop or click to add"


@app.callback(
    Output("report", "children"),
    Input("analyse", "n_clicks"),
    State("race-key", "data"), State("athlete", "value"), State("age-group", "value"), State("hr-upload", "contents"),
    prevent_initial_call=True,
)
def analyse(_: int, key: Optional[dict], athlete: Optional[str], age_group: Optional[str], hr_contents: Optional[str]):
    if not key or not athlete:
        return no_update
    records = list(get_race_records(key["season"], key["location"], key["year"], key["gender"], key["division"]))
    field_label = "overall"
    if age_group:
        athlete_rec = next((r for r in records if r.get("name") == athlete), None)
        records = [r for r in records if str(r.get("age_group", "")) == age_group]
        if athlete_rec is not None and athlete_rec not in records:
            records.append(athlete_rec)  # always include the athlete so they can be compared
        field_label = f"age group {age_group}"

    hr_df, hr_error = parse_hr_upload(hr_contents)
    analyser = build_analyser(records, athlete, None, hr_df)
    if not analyser.athlete_record:
        return dbc.Alert(f"Couldn't find {athlete} in this race.", color="danger")
    report = render_report(analyser, field_label)
    if hr_error:
        report.insert(1, dbc.Alert(hr_error, color="warning"))
    return report


if __name__ == "__main__":
    app.run(
        debug=os.environ.get("DASH_DEBUG", "").lower() in ("1", "true"),
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "8050")),
    )
