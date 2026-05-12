"""
Cricket Score Tracker
A full-featured Streamlit app for tracking live cricket matches,
ball-by-ball commentary, player stats, and historical records.

No API keys required - uses an in-memory live match engine and a
synthetic-but-realistic historical dataset.
"""
from __future__ import annotations

import io
import random
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Cricket Score Tracker",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded",
)


@dataclass
class Batter:
    name: str
    runs: int = 0
    balls: int = 0
    fours: int = 0
    sixes: int = 0
    out: bool = False
    how_out: str = ""

    @property
    def strike_rate(self) -> float:
        return round((self.runs / self.balls) * 100, 2) if self.balls else 0.0


@dataclass
class Bowler:
    name: str
    balls: int = 0
    runs: int = 0
    wickets: int = 0
    maidens: int = 0

    @property
    def overs(self) -> str:
        return f"{self.balls // 6}.{self.balls % 6}"

    @property
    def economy(self) -> float:
        return round((self.runs / self.balls) * 6, 2) if self.balls else 0.0


@dataclass
class Innings:
    batting_team: str
    bowling_team: str
    runs: int = 0
    wickets: int = 0
    balls: int = 0
    target: Optional[int] = None
    max_overs: int = 20
    batters: dict = field(default_factory=dict)
    bowlers: dict = field(default_factory=dict)
    striker: Optional[str] = None
    non_striker: Optional[str] = None
    current_bowler: Optional[str] = None
    timeline: list = field(default_factory=list)

    @property
    def overs(self) -> str:
        return f"{self.balls // 6}.{self.balls % 6}"

    @property
    def run_rate(self) -> float:
        return round((self.runs / self.balls) * 6, 2) if self.balls else 0.0

    @property
    def required_rate(self) -> Optional[float]:
        if self.target is None:
            return None
        balls_left = self.max_overs * 6 - self.balls
        if balls_left <= 0:
            return None
        return round(((self.target - self.runs) / balls_left) * 6, 2)


TEAMS = [
    "India", "Australia", "England", "Pakistan", "South Africa",
    "New Zealand", "West Indies", "Sri Lanka", "Bangladesh", "Afghanistan",
]

VENUES = [
    ("Eden Gardens", "Kolkata"),
    ("Wankhede Stadium", "Mumbai"),
    ("MCG", "Melbourne"),
    ("Lord's", "London"),
    ("SCG", "Sydney"),
    ("Newlands", "Cape Town"),
    ("Gaddafi Stadium", "Lahore"),
    ("R. Premadasa", "Colombo"),
    ("Sher-e-Bangla", "Dhaka"),
    ("Basin Reserve", "Wellington"),
]

FORMATS = ["T20I", "ODI", "Test"]


@st.cache_data(show_spinner=False)
def load_history(n_matches: int = 400) -> pd.DataFrame:
    rng = random.Random(42)
    rows = []
    start = date(2018, 1, 1)
    for i in range(n_matches):
        team_a, team_b = rng.sample(TEAMS, 2)
        fmt = rng.choices(FORMATS, weights=[5, 3, 2])[0]
        venue, city = rng.choice(VENUES)
        if fmt == "T20I":
            score_a = rng.randint(120, 220)
            score_b = rng.randint(110, 220)
            wkts_a, wkts_b = rng.randint(3, 10), rng.randint(3, 10)
            overs = 20
        elif fmt == "ODI":
            score_a = rng.randint(200, 380)
            score_b = rng.randint(180, 380)
            wkts_a, wkts_b = rng.randint(4, 10), rng.randint(4, 10)
            overs = 50
        else:
            score_a = rng.randint(180, 600)
            score_b = rng.randint(150, 580)
            wkts_a, wkts_b = 10, rng.randint(5, 10)
            overs = 90

        if score_a > score_b:
            winner, margin = team_a, f"{score_a - score_b} runs"
        elif score_b > score_a:
            winner = team_b
            margin = f"{10 - wkts_b} wickets" if fmt != "Test" else f"{score_b - score_a} runs"
        else:
            winner, margin = "Tie", "-"

        rows.append({
            "date": date.fromordinal(start.toordinal() + i * 7 + rng.randint(0, 5)),
            "format": fmt,
            "team_a": team_a,
            "team_b": team_b,
            "venue": venue,
            "city": city,
            "score_a": score_a,
            "wickets_a": wkts_a,
            "score_b": score_b,
            "wickets_b": wkts_b,
            "overs_per_innings": overs,
            "winner": winner,
            "margin": margin,
        })
    return pd.DataFrame(rows)

PLAYERS = {
    "India": ["Rohit Sharma", "Shubman Gill", "Virat Kohli", "KL Rahul", "Suryakumar Yadav",
              "Hardik Pandya", "Ravindra Jadeja", "Jasprit Bumrah", "Mohammed Shami",
              "Kuldeep Yadav", "Mohammed Siraj"],
    "Australia": ["David Warner", "Travis Head", "Steve Smith", "Marnus Labuschagne",
                  "Glenn Maxwell", "Mitchell Marsh", "Pat Cummins", "Mitchell Starc",
                  "Josh Hazlewood", "Adam Zampa", "Alex Carey"],
    "England": ["Jonny Bairstow", "Joe Root", "Harry Brook", "Ben Stokes", "Jos Buttler",
                "Moeen Ali", "Sam Curran", "Chris Woakes", "Mark Wood", "Adil Rashid", "Jofra Archer"],
    "Pakistan": ["Babar Azam", "Mohammad Rizwan", "Fakhar Zaman", "Imam-ul-Haq",
                 "Iftikhar Ahmed", "Shadab Khan", "Mohammad Nawaz", "Shaheen Afridi",
                 "Naseem Shah", "Haris Rauf", "Sarfaraz Ahmed"],
    "South Africa": ["Quinton de Kock", "Temba Bavuma", "Rassie van der Dussen",
                     "Aiden Markram", "David Miller", "Heinrich Klaasen", "Marco Jansen",
                     "Kagiso Rabada", "Anrich Nortje", "Tabraiz Shamsi", "Keshav Maharaj"],
    "New Zealand": ["Devon Conway", "Will Young", "Kane Williamson", "Daryl Mitchell",
                    "Tom Latham", "Glenn Phillips", "Mitchell Santner", "Tim Southee",
                    "Trent Boult", "Lockie Ferguson", "Matt Henry"],
    "West Indies": ["Brandon King", "Kyle Mayers", "Shai Hope", "Nicholas Pooran",
                    "Rovman Powell", "Jason Holder", "Akeal Hosein", "Alzarri Joseph",
                    "Jayden Seales", "Romario Shepherd", "Shimron Hetmyer"],
    "Sri Lanka": ["Pathum Nissanka", "Kusal Mendis", "Charith Asalanka", "Dasun Shanaka",
                  "Wanindu Hasaranga", "Dhananjaya de Silva", "Maheesh Theekshana",
                  "Dushmantha Chameera", "Lahiru Kumara", "Kasun Rajitha", "Dimuth Karunaratne"],
    "Bangladesh": ["Litton Das", "Tanzid Hasan", "Najmul Hossain Shanto", "Towhid Hridoy",
                   "Mushfiqur Rahim", "Mahmudullah", "Shakib Al Hasan", "Mehidy Hasan",
                   "Taskin Ahmed", "Shoriful Islam", "Mustafizur Rahman"],
    "Afghanistan": ["Rahmanullah Gurbaz", "Ibrahim Zadran", "Rahmat Shah", "Hashmatullah Shahidi",
                    "Mohammad Nabi", "Najibullah Zadran", "Rashid Khan", "Mujeeb Ur Rahman",
                    "Naveen-ul-Haq", "Fazalhaq Farooqi", "Azmatullah Omarzai"],
}


def _new_innings(batting: str, bowling: str, target: Optional[int], overs: int) -> Innings:
    bat = list(PLAYERS.get(batting, [f"{batting} Player {i+1}" for i in range(11)]))[:11]
    bowl = list(PLAYERS.get(bowling, [f"{bowling} Player {i+1}" for i in range(11)]))[:11]
    inns = Innings(
        batting_team=batting,
        bowling_team=bowling,
        target=target,
        max_overs=overs,
    )
    inns.batters = {name: Batter(name=name) for name in bat}
    inns.bowlers = {name: Bowler(name=name) for name in bowl}
    inns.striker = bat[0]
    inns.non_striker = bat[1]
    inns.current_bowler = bowl[-1]
    return inns


def init_state() -> None:
    if "innings" not in st.session_state:
        st.session_state.innings = _new_innings("India", "Australia", None, 20)
    if "first_innings_summary" not in st.session_state:
        st.session_state.first_innings_summary = None


init_state()


def _swap_strike(inns: Innings) -> None:
    inns.striker, inns.non_striker = inns.non_striker, inns.striker


def _next_batter(inns: Innings) -> Optional[str]:
    for name, b in inns.batters.items():
        if not b.out and name != inns.striker and name != inns.non_striker:
            return name
    return None


def record_ball(event: str, runs: int = 0, wicket_type: str = "") -> str:
    inns = st.session_state.innings
    if inns.striker is None or inns.current_bowler is None:
        return "Striker / bowler not set."

    striker = inns.batters[inns.striker]
    bowler = inns.bowlers[inns.current_bowler]
    legal_ball = event not in ("wide", "no_ball")
    log_extra = ""

    if event == "run":
        inns.runs += runs
        striker.runs += runs
        striker.balls += 1
        if runs == 4:
            striker.fours += 1
        elif runs == 6:
            striker.sixes += 1
        bowler.runs += runs
        bowler.balls += 1
        if runs % 2 == 1:
            _swap_strike(inns)
    elif event == "wide":
        inns.runs += 1 + runs
        bowler.runs += 1 + runs
        log_extra = f" (+{runs} byes)" if runs else ""
    elif event == "no_ball":
        inns.runs += 1 + runs
        striker.runs += runs
        bowler.runs += 1 + runs
        log_extra = f" (+{runs} off the bat)" if runs else ""
    elif event in ("bye", "leg_bye"):
        inns.runs += runs
        striker.balls += 1
        bowler.balls += 1
        if runs % 2 == 1:
            _swap_strike(inns)
    elif event == "wicket":
        striker.balls += 1
        striker.out = True
        striker.how_out = wicket_type or f"b {bowler.name}"
        bowler.balls += 1
        bowler.wickets += 1
        inns.wickets += 1
        nxt = _next_batter(inns)
        inns.striker = nxt
        log_extra = f" - {striker.name} {striker.how_out}"

    if legal_ball:
        inns.balls += 1
        if inns.balls % 6 == 0:
            _swap_strike(inns)

    line = {
        "wide": "Wd",
        "no_ball": "Nb",
        "bye": f"{runs}b",
        "leg_bye": f"{runs}lb",
        "wicket": "W",
        "run": str(runs),
    }[event]

    entry = {
        "over": inns.overs,
        "bowler": bowler.name,
        "striker": striker.name,
        "event": line + log_extra,
        "score": f"{inns.runs}/{inns.wickets}",
    }
    inns.timeline.append(entry)

    if inns.wickets >= 10 or inns.balls >= inns.max_overs * 6:
        _close_innings_if_needed()
    if inns.target is not None and inns.runs >= inns.target:
        _close_innings_if_needed(chased=True)

    return f"Over {entry['over']}: {entry['event']} -> {entry['score']}"


def _close_innings_if_needed(chased: bool = False) -> None:
    inns = st.session_state.innings
    if st.session_state.first_innings_summary is None and not chased:
        st.session_state.first_innings_summary = {
            "team": inns.batting_team,
            "runs": inns.runs,
            "wickets": inns.wickets,
            "overs": inns.overs,
        }


def undo_last_ball() -> None:
    inns = st.session_state.innings
    if inns.timeline:
        inns.timeline.pop()

with st.sidebar:
    st.title("🏏 Match Control")
    st.caption("Set up a new match or continue the current one.")

    with st.expander("New match setup", expanded=False):
        c1, c2 = st.columns(2)
        team_a = c1.selectbox("Batting team", TEAMS, index=0, key="setup_a")
        team_b = c2.selectbox("Bowling team", TEAMS, index=1, key="setup_b")
        overs = st.select_slider("Overs / innings", [5, 10, 20, 50], value=20)
        target = st.number_input("Target (0 = first innings)", min_value=0, value=0, step=1)
        if st.button("Start fresh innings", use_container_width=True):
            if team_a == team_b:
                st.error("Pick two different teams.")
            else:
                st.session_state.innings = _new_innings(
                    team_a, team_b, target if target > 0 else None, overs
                )
                if target == 0:
                    st.session_state.first_innings_summary = None
                st.success(f"{team_a} v {team_b} - {overs} overs ready.")

    st.divider()
    inns = st.session_state.innings
    st.metric(
        f"{inns.batting_team}",
        f"{inns.runs}/{inns.wickets}",
        delta=f"{inns.overs} ov | RR {inns.run_rate}",
    )
    if inns.target:
        need = inns.target - inns.runs
        st.metric(
            f"Chasing {inns.target}",
            f"{max(need, 0)} runs to win",
            delta=f"RRR {inns.required_rate}" if inns.required_rate else "-",
        )
    if st.session_state.first_innings_summary:
        s = st.session_state.first_innings_summary
        st.caption(f"1st innings: **{s['team']}** {s['runs']}/{s['wickets']} ({s['overs']} ov)")


st.title("🏏 Cricket Score Tracker")
st.caption("Live ball-by-ball scorer | player stats | historical record explorer")

tab_live, tab_score, tab_history, tab_h2h, tab_about = st.tabs([
    "🎯 Live Scoring",
    "📋 Scorecard",
    "📊 History Explorer",
    "⚔️ Head-to-Head",
    "ℹ️ About",
])

with tab_live:
    inns = st.session_state.innings

    top1, top2, top3, top4 = st.columns(4)
    top1.metric("Score", f"{inns.runs}/{inns.wickets}")
    top2.metric("Overs", f"{inns.overs} / {inns.max_overs}")
    top3.metric("Run rate", f"{inns.run_rate}")
    top4.metric(
        "Required rate" if inns.target else "Target",
        f"{inns.required_rate}" if inns.required_rate else ("-" if inns.target is None else "Reached"),
    )

    st.subheader("On the field")
    c1, c2, c3 = st.columns(3)

    available_batters = [n for n, b in inns.batters.items() if not b.out]
    striker_idx = available_batters.index(inns.striker) if inns.striker in available_batters else 0
    inns.striker = c1.selectbox(
        "Striker *",
        available_batters,
        index=striker_idx if available_batters else 0,
        key="striker_sel",
    )

    non_strike_pool = [n for n in available_batters if n != inns.striker]
    ns_idx = non_strike_pool.index(inns.non_striker) if inns.non_striker in non_strike_pool else 0
    if non_strike_pool:
        inns.non_striker = c2.selectbox(
            "Non-striker", non_strike_pool, index=ns_idx, key="nonstriker_sel"
        )

    bowler_pool = list(inns.bowlers.keys())
    bw_idx = bowler_pool.index(inns.current_bowler) if inns.current_bowler in bowler_pool else 0
    inns.current_bowler = c3.selectbox("Bowler", bowler_pool, index=bw_idx, key="bowler_sel")

    st.subheader("Record a ball")
    runs_row = st.columns(7)
    for i, run in enumerate([0, 1, 2, 3, 4, 5, 6]):
        if runs_row[i].button(f"{run}", use_container_width=True, key=f"run_{run}"):
            st.toast(record_ball("run", runs=run))

    extras_row = st.columns(5)
    if extras_row[0].button("Wide", use_container_width=True):
        st.toast(record_ball("wide"))
    if extras_row[1].button("No ball", use_container_width=True):
        st.toast(record_ball("no_ball"))
    if extras_row[2].button("Bye 1", use_container_width=True):
        st.toast(record_ball("bye", runs=1))
    if extras_row[3].button("Leg bye 1", use_container_width=True):
        st.toast(record_ball("leg_bye", runs=1))
    if extras_row[4].button("Undo", use_container_width=True):
        undo_last_ball()
        st.toast("Last ball removed from timeline.")

    with st.expander("Record a wicket"):
        wkt_kind = st.selectbox("How out?", ["bowled", "caught", "lbw", "run out", "stumped", "hit wicket"])
        if st.button("Wicket!", type="primary"):
            st.toast(record_ball("wicket", wicket_type=wkt_kind))

    st.subheader("Recent timeline")
    if inns.timeline:
        tl = pd.DataFrame(inns.timeline[::-1]).head(15)
        st.dataframe(tl, hide_index=True, use_container_width=True)
    else:
        st.info("No balls bowled yet - use the buttons above to start scoring.")

with tab_score:
    inns = st.session_state.innings
    st.subheader(f"{inns.batting_team} - Batting")
    bat_df = pd.DataFrame([
        {
            "Batter": b.name + (" *" if b.name == inns.striker and not b.out else ""),
            "Status": b.how_out if b.out else ("not out" if b.balls else "yet to bat"),
            "R": b.runs, "B": b.balls, "4s": b.fours, "6s": b.sixes, "SR": b.strike_rate,
        }
        for b in inns.batters.values()
    ])
    st.dataframe(bat_df, hide_index=True, use_container_width=True)

    st.subheader(f"{inns.bowling_team} - Bowling")
    bowl_df = pd.DataFrame([
        {
            "Bowler": b.name + (" *" if b.name == inns.current_bowler else ""),
            "O": b.overs, "R": b.runs, "W": b.wickets, "Econ": b.economy,
        }
        for b in inns.bowlers.values() if b.balls > 0
    ])
    if bowl_df.empty:
        st.info("No bowling figures yet.")
    else:
        st.dataframe(bowl_df, hide_index=True, use_container_width=True)

    buf = io.StringIO()
    bat_df.to_csv(buf, index=False)
    buf.write("\n")
    bowl_df.to_csv(buf, index=False)
    st.download_button(
        "Download scorecard (CSV)",
        buf.getvalue(),
        file_name=f"{inns.batting_team}_vs_{inns.bowling_team}_scorecard.csv",
        mime="text/csv",
    )

with tab_history:
    df = load_history()
    st.subheader("Historical match record")
    st.caption(f"{len(df)} synthetic-but-realistic matches across {df['format'].nunique()} formats.")

    f1, f2, f3 = st.columns(3)
    fmt_sel = f1.multiselect("Format", FORMATS, default=FORMATS)
    team_sel = f2.multiselect("Team involved", TEAMS, default=[])
    year_min = int(pd.to_datetime(df["date"]).dt.year.min())
    year_max = int(pd.to_datetime(df["date"]).dt.year.max())
    yr = f3.slider("Year range", year_min, year_max, (year_min, year_max))

    mask = df["format"].isin(fmt_sel)
    mask &= pd.to_datetime(df["date"]).dt.year.between(yr[0], yr[1])
    if team_sel:
        mask &= df["team_a"].isin(team_sel) | df["team_b"].isin(team_sel)
    filt = df[mask].copy().sort_values("date", ascending=False)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Matches", len(filt))
    if len(filt):
        m2.metric("Avg 1st-bat score", f"{filt['score_a'].mean():.1f}")
        m3.metric("Avg 2nd-bat score", f"{filt['score_b'].mean():.1f}")
        m4.metric("Ties", int((filt['winner'] == 'Tie').sum()))

    st.dataframe(filt, hide_index=True, use_container_width=True, height=320)

    if len(filt):
        st.subheader("Wins by team")
        wins = (
            filt[filt["winner"] != "Tie"]
            .groupby("winner").size().sort_values(ascending=False).rename("wins")
        )
        st.bar_chart(wins)

        st.subheader("Average score by venue")
        venue_avg = (
            filt.assign(total=(filt["score_a"] + filt["score_b"]) / 2)
            .groupby("venue")["total"].mean().sort_values(ascending=False)
        )
        st.bar_chart(venue_avg)

with tab_h2h:
    df = load_history()
    st.subheader("Head-to-head record")

    c1, c2, c3 = st.columns(3)
    h2h_a = c1.selectbox("Team A", TEAMS, index=0, key="h2h_a")
    h2h_b = c2.selectbox("Team B", TEAMS, index=1, key="h2h_b")
    h2h_fmt = c3.selectbox("Format", ["All"] + FORMATS, index=0)

    if h2h_a == h2h_b:
        st.warning("Pick two different teams.")
    else:
        sub = df[
            ((df["team_a"] == h2h_a) & (df["team_b"] == h2h_b))
            | ((df["team_a"] == h2h_b) & (df["team_b"] == h2h_a))
        ]
        if h2h_fmt != "All":
            sub = sub[sub["format"] == h2h_fmt]

        wins_a = (sub["winner"] == h2h_a).sum()
        wins_b = (sub["winner"] == h2h_b).sum()
        ties = (sub["winner"] == "Tie").sum()

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Matches", len(sub))
        k2.metric(f"{h2h_a} wins", int(wins_a))
        k3.metric(f"{h2h_b} wins", int(wins_b))
        k4.metric("Ties", int(ties))

        if len(sub):
            chart_df = pd.DataFrame(
                {"team": [h2h_a, h2h_b, "Tie"], "wins": [wins_a, wins_b, ties]}
            ).set_index("team")
            st.bar_chart(chart_df)

            st.subheader("All meetings")
            display = sub.sort_values("date", ascending=False)[
                ["date", "format", "venue", "team_a", "score_a", "wickets_a",
                 "team_b", "score_b", "wickets_b", "winner", "margin"]
            ]
            st.dataframe(display, hide_index=True, use_container_width=True)
        else:
            st.info("No recorded matches between these two in the selected filters.")

with tab_about:
    st.subheader("About this app")
    st.markdown(
        """
**Cricket Score Tracker** is a self-contained Streamlit app - no API keys,
no internet calls. Everything runs locally on a small in-memory match
engine and a deterministic synthetic dataset.

#### What you can do
- **Live Scoring** - record a match ball-by-ball with proper striker
  rotation, extras, wickets, and undo.
- **Scorecard** - auto-generated batting & bowling cards, exportable as CSV.
- **History Explorer** - filter ~400 generated matches by format, team,
  year; see win counts and venue-wise averages.
- **Head-to-Head** - compare any two teams across formats.

#### How the scoring engine handles things
- **Strike rotation** on odd runs and at the end of each over.
- **Extras** - wides/no-balls do not consume a legal ball; byes/leg-byes
  do not credit the striker but do consume one.
- **Wickets** - current striker is marked out and replaced by the next
  available batter.

The dataset is seeded (`random.Random(42)`) so reloads stay consistent.
"""
    )
    st.caption("Built with Streamlit + pandas")
