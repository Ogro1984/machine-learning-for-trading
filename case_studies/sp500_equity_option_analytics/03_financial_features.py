# ---
# jupyter:
#   jupytext:
#     cell_metadata_filter: tags,-all
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.18.1
#   kernelspec:
#     display_name: Python 3 (ipykernel)
#     language: python
#     name: python3
# ---

# %% [markdown]
# # S&P 500 Equity Option Analytics: Feature Engineering
#
# Most feature matrices in this book are built from one market's own history. This one is built
# from two. Every trading day, the options listed on a name are quoted at a range of strikes and
# expiry dates, and the implied volatility of each one is the volatility that would justify its
# price. Summarized across strike and expiry, that is the name's **implied volatility surface**:
# what the option market charges today for the size of the move it expects. The share price says
# what the equity market pays for the same name. The claim under test is that the disagreement
# between the two ranks names against each other.
#
# The two sources become knowable at different moments, so *when* each one may be read is as much
# of the work here as what is computed from it. A day's surface summary is stamped at the close it
# summarizes and cannot be acted on at that close; the share price at the close *is* the snapshot
# the decision is taken at. This notebook writes that difference down once, as a per-family
# information lag, and then checks that no feature was fitted across the whole sample.
#
# ## Learning objectives
#
# - Turn an implied volatility level, which is not comparable between a utility quoted at twenty
#   and a semiconductor quoted at fifty, into a trailing z-score and a trailing percentile against
#   each name's own history, which are
# - Delay every option-derived column by the one session it takes for a day's surface to become
#   readable, leave the price columns undelayed, and take the delay from one declared number rather
#   than from a list of columns someone has to keep up to date
# - Take every trailing window inside the security rather than inside the ticker, on prices that
#   carry their own splits and dividends, and count how many rows each of those two choices changes
# - Rebuild the matrix with the holdout year withheld and compare every value on the rows the two
#   builds share, which is how a transform fitted across the sample is caught without anyone having
#   flagged it
#
# ## Book reference, prerequisites and artifacts
#
# Chapter 8, Sections 8.1-8.6. Reads the daily IV surface summary via `load_sp500_options_surface()`
# and daily equity bars via `load_sp500_daily_bars()`, plus `config/setup.yaml`. Writes
# `features/financial.parquet` with a `.digest.json` sidecar, read by
# [`04_model_based_features`](04_model_based_features.ipynb), which fits GJR-GARCH on top of it to
# turn the backward-looking variance risk premium into a forward-looking one, and by
# [`05_evaluation`](05_evaluation.ipynb), which tests fold by fold whether any of it predicts.
# [`02_labels`](02_labels.ipynb) supplies the forward returns those two stages score against.

# %%
"""S&P 500 Equity Option Analytics: Feature Engineering."""

import warnings
from datetime import date

import polars as pl
import yaml
from ml4t.engineer.features.ml import percentile_rank_features
from ml4t.engineer.features.volatility.garman_klass_volatility import garman_klass_volatility

from case_studies.utils.artifact_digest import value_digest, write_artifact
from case_studies.utils.feature_engineering import (
    EPS,
    assert_values_agree,
    assign_families,
    cross_sectional_percentile,
    families_from_config,
    family_coverage,
    plot_coverage_through_time,
    plot_cross_sectional_dispersion,
    plot_feature_distributions,
    plot_persistence,
    plot_redundancy_clusters,
    plot_timing_contract,
    register_frame,
    rolling_zscore,
    trailing_return,
    trailing_volatility,
    warmup_audit,
)
from data import load_sp500_daily_bars, load_sp500_options_surface
from utils.paths import display_path, get_case_study_dir

warnings.filterwarnings("ignore")

CASE_DIR = get_case_study_dir("sp500_equity_option_analytics")
FEATURES_DIR = CASE_DIR / "features"

# %% [markdown]
# Production runs the full window both sources cover and CI overrides `START_DATE` to shorten it.
# There is no symbol cap in the way the other case studies carry one: every percentile below is
# taken across the cross-section quoted that day, so capping the universe changes the value of a
# feature rather than the size of the run.

# %% tags=["parameters"]
START_DATE = "2017-01-01"
END_DATE = "2021-12-31"

# %% [markdown]
# ## Configuration
#
# Every window, the ranked-column mapping, the information lag, the decision horizon and the
# holdout boundary are declared in `config/setup.yaml` and bound here. A window retyped in the
# notebook is a second source of truth for a decision the register, the warmup assertion and the
# timing figure all have to agree on. The values below are the ones a reader has to hold in mind to
# follow the rest; the rest of the windows appear beside the family that uses them.

# %%
setup = yaml.safe_load((CASE_DIR / "config" / "setup.yaml").read_text())
FEATURES = setup["features"]
FAMILIES = families_from_config(setup)
WINDOWS = FEATURES["windows"]
RANKED = FEATURES["ranked"]
SURFACE = FEATURES["surface"]
PERIODS_PER_YEAR = setup["evaluation"]["periods_per_year"]
DECISION_CYCLE = int(setup["labels"]["horizons"][setup["labels"]["primary"]].rstrip("Dd"))
IV_LAG = int(setup["decision"]["iv_feature_lag"].split("_")[0])
HOLDOUT_START = date.fromisoformat(setup["evaluation"]["holdout_start"])

# The entity every trailing window is taken inside, and the key the matrix is written on.
ENTITY = "sec_id"
PANEL_KEY = ["timestamp", "symbol"]

print(f"{len(FAMILIES)} feature families are declared, each with its own lookback and lag.")
print(
    f"The book rebalances every {DECISION_CYCLE} sessions, so a feature has to hold its ordering "
    f"for {DECISION_CYCLE} sessions to be tradable; that is what Section F's decay figure looks for."
)
print(
    f"An option-derived column is read {IV_LAG} session after the close it summarizes; a price "
    "column is read at that close."
)
print(
    f"A failed volatility solve is carried forward across at most {WINDOWS['iv_forward_fill']} "
    "quoted sessions before the column is left missing."
)
print(
    f"Risk-adjusted momentum divides by an annualized volatility floored at "
    f"{WINDOWS['risk_adjusted_vol_floor']:.0%}, so a share that barely moved over the quarter "
    "cannot take an unbounded ratio into the within-date ranking."
)
print(f"Everything from {HOLDOUT_START} onward is the holdout and is not read for any choice here.")

# %% [markdown]
# ## A. What the thesis says should carry information
#
# The hypothesis is cross-sectional and it is about a disagreement: among the S&P 500 names that
# have a listed option market, the ones whose options are priced richly against what their shares
# go on to do can be ranked against each other, and that ranking pays over the following week.
# Three things follow from it.
#
# The family the hypothesis rests on is the **variance risk premium**: implied volatility against
# the volatility the share actually realized, in volatility points. It is the only family here that
# reads both markets in one number, and it is the treatment `config/setup.yaml` names for the
# causal stage. The surface families around it say where that premium is coming from: the level of
# implied volatility, its motion, and the shape of the surface across strike and across horizon.
#
# The **conditioning** is what the equity market has been doing on its own. Realized volatility and
# the asymmetry of the realized path describe the state a signal is read in, which is why the
# register marks them `state` rather than `signal`. Equity momentum is a signal, and it is here for
# an adversarial reason rather than an additive one: it is the cheap price-based ranking the
# option-derived families would have to displace to be worth their data cost.
#
# The **frame** is what makes the timing contract unusual. Two sources arrive at the same decision
# and they are not knowable at the same instant. The surface summary is stamped at the close it
# summarizes and is not published in time to act on that close, so every option-derived family
# carries a one-session lag; the share price at the close *is* the snapshot the decision is taken
# at, so the equity families carry none. The register records that as a per-family `lag`, and
# Section D draws it.
#
# The register is declared in `config/setup.yaml`, one row per family.

# %%
register_frame(FAMILIES).select(["family", "role", "inputs", "lookback (bars)", "lag (bars)"])

# %% [markdown]
# ## B. Inputs and their observability
#
# Two loaders, and the observability question is different for each.
#
# The **surface summary** is one row per name and session, reducing that day's option chains to a
# handful of quoted points: at-the-money implied volatility in three maturity buckets, the
# 25-delta put and call, the spread of the selected contract and the share of selected points whose
# implied volatility solver converged. The contract behind each point is chosen by nearest delta
# within a fixed days-to-expiry bucket rather than by moneyness, so the same column means the same
# thing for a name whose strike ladder is coarse and one whose ladder is fine. The bucket and delta
# targets are declared under `features.surface`; the selection itself lives in
# `data/equities/market/sp500/materialize_options.py`.
#
# A name has a surface row only on sessions its options actually quoted, so this panel is
# **sparse in time** and it is the panel every option-derived window counts its bars in. A
# 252-bar percentile is 252 quoted sessions for that name, which for a thinly quoted name spans
# more than a calendar year. That is stated rather than repaired: interpolating a surface onto
# sessions it was not quoted on would invent the observation the feature is about.
#
# Sparseness is not the only gap in this panel, and the second one decides how much of the matrix
# below can be filled at all. An implied volatility is **solved for** rather than quoted: the
# option's price is observed and the volatility that reproduces it is found numerically. The solve
# fails when the quote is too wide or the option too far from the money to pin a volatility down,
# and the loader returns a failed solve as a null instead of the vendor's placeholder. It also
# nulls every measure computed from a failed point, so a term-structure slope between the 30-day
# and 90-day points is missing whenever either of them is. The table below is what that leaves.
#
# The **equity bars** carry `open`, `high`, `low` and `close` as they printed, and `adj_factor`,
# the cumulative factor that puts a price on a comparable footing with the rest of that security's
# history. Multiplying gives a series in which a four-for-one split is not a three-quarter loss.
# Every return and every volatility below is taken on the adjusted series, for the same reason
# [`02_labels`](02_labels.ipynb) takes the label on it.
#
# The entity a trailing window may not cross is the **security**, and the column that identifies it
# is `sec_id` rather than the ticker: a ticker is reassigned after a merger or a spin-off and
# `adj_factor` restarts with the new security, so a window that steps across the change reads one
# company's price against another's. Both panels are keyed inside `sec_id` here and written out on
# the ticker, because the downstream join is on ticker and session.
#
# Section E measures what each of those two choices is worth on this sample.

# %%
bars = (
    load_sp500_daily_bars(start_date=START_DATE, end_date=END_DATE)
    .with_columns(pl.col("timestamp").cast(pl.Date))
    .with_columns(
        *[
            (pl.col(c) * pl.col("adj_factor")).alias(f"adj_{c}")
            for c in ("open", "high", "low", "close")
        ]
    )
    .sort([ENTITY, "timestamp"])
)
surface = (
    load_sp500_options_surface(start_date=START_DATE, end_date=END_DATE)
    .join(bars.select([*PANEL_KEY, ENTITY]), on=PANEL_KEY, how="inner")
    .sort([ENTITY, "timestamp"])
)
SURFACE_COLS = [c for c in surface.columns if c not in (*PANEL_KEY, ENTITY)]

print(f"{len(bars):,} equity bars over {bars[ENTITY].n_unique()} securities")
print(f"{len(surface):,} surface rows over {surface[ENTITY].n_unique()} securities")
print(f"{surface['timestamp'].min()} to {surface['timestamp'].max()}")
print(f"maturity buckets {SURFACE['dte_buckets']}, delta targets {SURFACE['delta_targets']}")

# %% [markdown]
# Read the coverage column first. The 30-day points solve on about four name-sessions in five, and
# coverage falls away with distance from that bucket: a 90-day option on a mid-cap name is often
# too thinly quoted to price. A combined measure is then missing whenever any of its inputs is,
# which is why the two columns at the bottom of the table are the ones taken across the widest span
# of the curve - the 90-day-to-7-day ratio, and the convexity that needs all three tenors at once.
# Nothing downstream repairs this; the families built on these columns carry it, and Section E's
# coverage figure is where it becomes visible feature by feature.

# %%
SURFACE_DESCRIPTIONS = {
    "iv_30_atm": "at-the-money implied volatility, 30-day bucket",
    "iv_7_atm": "at-the-money implied volatility, 7-day bucket",
    "iv_90_atm": "at-the-money implied volatility, 90-day bucket",
    "iv_30_put_25d": "25-delta put implied volatility, 30-day bucket",
    "iv_30_call_25d": "25-delta call implied volatility, 30-day bucket",
    "skew_rr_30_25d": "risk reversal: 25-delta put minus 25-delta call",
    "skew_to_atm_ratio": "risk reversal scaled by the at-the-money level",
    "term_slope_near_atm": "30-day at-the-money minus 7-day",
    "term_slope_far_atm": "90-day at-the-money minus 30-day",
    "term_ratio_atm": "90-day at-the-money over 7-day",
    "term_convexity": "the 7-day and 90-day levels averaged, less the 30-day",
    "spread_atm_30": "bid-ask spread of the selected 30-day contract, relative",
    "qc_converged_share": "share of the selected points whose solve converged",
}
# Polars shows ten rows of a longer frame and elides the rest; this is the longest table the
# notebook displays, and a table the reader is asked to read has to arrive whole.
pl.Config.set_tbl_rows(len(SURFACE_COLS))

pl.DataFrame(
    {
        "column": SURFACE_COLS,
        "what it is": [
            SURFACE_DESCRIPTIONS.get(c, "see data/equities/market/sp500/materialize_options.py")
            for c in SURFACE_COLS
        ],
        "coverage": [1 - surface[c].null_count() / len(surface) for c in SURFACE_COLS],
        "median": [surface[c].median() for c in SURFACE_COLS],
    }
).sort("coverage", descending=True)

# %% [markdown]
# ## C. Feature construction, one subsection per family
#
# ### C.1 The lag, and one null policy for the surface
#
# The lag is applied **first**, to the loaded columns, and everything downstream is built from the
# lagged series. Lagging the finished dynamics instead puts the correctness of every later column
# in the hands of whoever remembers to add it to the shift list, and a column added afterwards is
# then silently unlagged. The shift is by one row of this panel, which is one *quoted* session for
# that name rather than one trading session, so for a name whose options go untraded for a week the
# surface a decision reads is the last one that existed.
#
# The nulls the second step repairs are the failed solves Section B showed, and they arrive in runs:
# a name whose 90-day options are too illiquid to price on Monday is usually no easier to price on
# Tuesday. A value is therefore carried forward across a gap of up to `iv_forward_fill` rows and
# then allowed to lapse, which bounds how many missing observations a reading may bridge rather than
# how old it may be. For a name quoted every session the two are the same and the limit is a week.
# For a thinly quoted name they part company, and the calendar age of a carried value is unbounded:
# five rows can span a month. That is a real weakness of counting in rows and it is why the limit is
# small - the fewer observations a value is allowed to bridge, the less room the two readings have
# to diverge. This is the notebook's **one** null policy, applied here, once, to the surface alone,
# with what it leaves shown in Section E's coverage figure. The equity panel needs none, because a
# listed share prints a close every session it trades.


# %%
def lag_surface(df: pl.DataFrame) -> pl.DataFrame:
    """Shift every quoted column by the declared lag, then carry it a bounded distance."""
    return df.sort([ENTITY, "timestamp"]).with_columns(
        pl.col(c).shift(IV_LAG).forward_fill(WINDOWS["iv_forward_fill"]).over(ENTITY)
        for c in SURFACE_COLS
    )


# %% [markdown]
# ### C.2 Implied volatility dynamics
#
# The level of implied volatility is not comparable across names: a utility at twenty and a
# semiconductor at fifty are not a ranking. What is comparable is where each name sits against its
# **own** recent history, so the level is carried alongside its first difference, its change over
# one week and one month, its trailing z-score at two windows, and its trailing percentile. The
# percentile is `percentile_rank_features` from `ml4t.engineer.features.ml` - a rolling rank of the
# current value among the window's own values. A min-max position between the window's extremes is
# a different statistic that moves with a single outlier at either end.
#
# The skew and term-structure columns arrive already shaped as differences and ratios between
# surface points, so what is added here is only the motion: the daily change in the risk reversal
# and in the term ratio, and a z-score for each against its own recent history.


# %%
def surface_dynamics(df: pl.DataFrame) -> pl.DataFrame:
    """Change, momentum, trailing z-score and trailing percentile of the quoted surface."""
    atm, skew, term = "iv_30_atm", "skew_rr_30_25d", "term_ratio_atm"
    return df.with_columns(
        *[(pl.col(c) - pl.col(c).shift(1).over(ENTITY)).alias(f"d_{c}") for c in (atm, skew, term)],
        *[
            (pl.col(atm) - pl.col(atm).shift(w).over(ENTITY)).alias(f"iv_mom_{w}d")
            for w in WINDOWS["iv_momentum"]
        ],
        *[rolling_zscore(atm, w, ENTITY).alias(f"iv_30_atm_z_{w}") for w in WINDOWS["iv_zscore"]],
        rolling_zscore(skew, WINDOWS["skew_zscore"], ENTITY).alias(
            f"skew_rr_z_{WINDOWS['skew_zscore']}"
        ),
        rolling_zscore(term, WINDOWS["term_zscore"], ENTITY).alias(
            f"term_ratio_z_{WINDOWS['term_zscore']}"
        ),
        percentile_rank_features(atm, windows=[WINDOWS["iv_percentile"]])[
            f"rank_{WINDOWS['iv_percentile']}"
        ]
        .over(ENTITY)
        .alias(f"iv_30_atm_pct_{WINDOWS['iv_percentile']}"),
    )


# %% [markdown]
# ### C.3 Realized volatility and momentum from the equity path
#
# Both families are computed on the **full** bar panel, before the surface decides which rows
# survive. A trailing mean is a property of the security's whole history and has to read every
# session it traded, including the sessions on which its options did not quote. Joining first and
# then computing makes a one-year volatility average across a gap the security never had.
#
# `trailing_return` and `trailing_volatility` are the shared primitives, so a return and a
# volatility mean the same thing here as in the other case studies - the volatility is the
# annualized standard deviation of **log** returns, not of simple ones. Garman-Klass comes from
# `ml4t.engineer.features.volatility.garman_klass_volatility`, and the two estimators are carried
# together because each is blind where the other sees. Close-to-close reads one number per session
# and throws the rest of the bar away, so it needs a long window to settle down; Garman-Klass reads
# the high, the low, the open and the close, which is far more of what the session did, and settles
# on a much shorter one. What it cannot see is the overnight move, because every term in it is
# taken within the session - and that move is precisely what a close-to-close return spans.
#
# The asymmetry column is the average cube of the standardized return over the window. It differs
# from the textbook sample skewness in two deliberate ways, and both are worth stating because the
# name does not carry them. Each return is standardized by the volatility trailing **that** return
# rather than by one dispersion estimated across the whole window, which keeps every term computable
# at the time it applies. And the returns are not centred first, because a daily mean estimated on
# twenty observations is mostly noise and subtracting it adds more error than the bias it removes at
# this horizon. The two agree with the textbook statistic when volatility is flat across the window
# and the mean return is near zero, which is the regime a daily equity series is usually in.
#
# What is not optional is that the dispersion be the **daily** one: dividing a daily return by the
# annualized figure beside it and then cubing shrinks every value by the annualization factor cubed,
# leaving an ordering of asymmetry rather than a measure of it.
#
# Skip-month momentum runs from $t-252$ to $t-21$ and divides prices rather than subtracting
# returns, because returns compound. Risk-adjusted momentum divides the quarterly return by the
# quarterly volatility already computed rather than by a second private copy of it, and by the
# floored value the configuration declares rather than the raw one: a share that realized almost
# nothing over a quarter would otherwise carry an arbitrarily large ratio, and one such row is
# enough to distort the within-date percentile taken from the column in C.4.


# %%
def equity_features(df: pl.DataFrame) -> pl.DataFrame:
    """Realized volatility, its own dispersion and asymmetry, and the momentum ladder."""
    vol_short, vol_long = WINDOWS["realized_vol"]
    log_ret = pl.col("adj_close").log().diff().over(ENTITY)
    df = df.with_columns(log_ret.alias("_log_ret")).with_columns(
        *[
            trailing_volatility("_log_ret", w, ENTITY, periods_per_year=PERIODS_PER_YEAR).alias(
                f"rv_{w}"
            )
            for w in WINDOWS["realized_vol"]
        ],
        *[trailing_return("adj_close", w, ENTITY).alias(f"mom_{w}d") for w in WINDOWS["momentum"]],
        garman_klass_volatility(
            "adj_open",
            "adj_high",
            "adj_low",
            "adj_close",
            period=WINDOWS["garman_klass"],
            trading_periods=PERIODS_PER_YEAR,
        )
        .over(ENTITY)
        .alias(f"gk_vol_{WINDOWS['garman_klass']}"),
        (
            pl.col("adj_close").shift(WINDOWS["skip_recent"]).over(ENTITY)
            / pl.col("adj_close").shift(WINDOWS["skip_start"]).over(ENTITY).clip(lower_bound=EPS)
            - 1
        ).alias("mom_skip_recent"),
    )
    # rv_20 is annualized and the return being standardized is a daily one, so the
    # annualization is taken back out before the third moment is formed.
    daily_vol = pl.col(f"rv_{vol_short}") / PERIODS_PER_YEAR**0.5
    standardized = pl.col("_log_ret") / daily_vol.clip(lower_bound=EPS)
    return df.with_columns(
        pl.col(f"rv_{vol_short}")
        .rolling_std(WINDOWS["vol_of_vol"])
        .over(ENTITY)
        .alias(f"vol_of_vol_{WINDOWS['vol_of_vol']}"),
        standardized.pow(3)
        .rolling_mean(WINDOWS["realized_skew"])
        .over(ENTITY)
        .alias(f"realized_skew_{WINDOWS['realized_skew']}"),
        (
            pl.col(f"mom_{WINDOWS['risk_adjusted']}d")
            / pl.col(f"rv_{vol_long}").clip(lower_bound=WINDOWS["risk_adjusted_vol_floor"])
        ).alias(f"mom_risk_adj_{WINDOWS['risk_adjusted']}"),
    )


EQUITY_COLS = [
    "rv_20",
    "rv_63",
    "gk_vol_21",
    "vol_of_vol_21",
    "realized_skew_21",
    "mom_5d",
    "mom_21d",
    "mom_63d",
    "mom_126d",
    "mom_252d",
    "mom_skip_recent",
    "mom_risk_adj_63",
]

# %% [markdown]
# ### C.4 The variance risk premium and cross-sectional position
#
# The premium is the one number that reads both markets: the lagged at-the-money implied
# volatility of the coming month against the volatility the share realized over the past month,
# in volatility points, with a z-score against its own recent history beside it.
#
# Eight of the levels above are also carried as their percentile within the decision date, because
# a long-short book can only act on relative standing. `cross_sectional_percentile` takes the rank
# over one more than the count, which keeps the top name off the boundary and makes the mapping a
# percentile into $(0, 100)$ rather than a rank divided by its own maximum. The partition is the
# decision timestamp alone: every row here is one name at one decision, so there is no second key
# to rank within.


# %%
def premium_and_ranks(df: pl.DataFrame) -> pl.DataFrame:
    """The IV-RV spread, its z-score, and the within-date percentiles of eight levels."""
    vol_short = WINDOWS["realized_vol"][0]
    # The join above carries no ordering guarantee, and a rolling window reads the rows in the
    # order it finds them. Sorting here is what makes the z-score below a trailing statistic
    # rather than one taken over an arbitrary permutation of each security's history.
    df = (
        df.sort([ENTITY, "timestamp"])
        .with_columns((pl.col("iv_30_atm") - pl.col(f"rv_{vol_short}")).alias("ivrv_spread"))
        .with_columns(
            rolling_zscore("ivrv_spread", WINDOWS["vrp_zscore"], ENTITY).alias(
                f"vrp_z_{WINDOWS['vrp_zscore']}"
            )
        )
    )
    return df.with_columns(
        cross_sectional_percentile(source, "timestamp").alias(name)
        for source, name in RANKED.items()
    )


# %% [markdown]
# The four subsections compose into one function, which is what lets D.3 re-run the whole
# construction on a shorter panel and compare. The equity families are computed on the bar panel
# and joined onto the surface panel, so the matrix's universe is exactly the names that quoted
# options that session - which is the eligibility rule `config/setup.yaml` declares.


# %%
def build_features(surface: pl.DataFrame, bars: pl.DataFrame) -> pl.DataFrame:
    """Lag, dynamics, equity families, premium and percentiles, in dependency order."""
    return (
        lag_surface(surface)
        .pipe(surface_dynamics)
        .join(
            equity_features(bars).select([*PANEL_KEY, *EQUITY_COLS]),
            on=PANEL_KEY,
            how="left",
        )
        .pipe(premium_and_ranks)
    )


built = build_features(surface, bars)
feature_cols = sorted(c for c in built.columns if c not in (*PANEL_KEY, ENTITY))
print(f"{len(built):,} rows carrying {len(feature_cols)} features")

# %% [markdown]
# ## D. The timing contract
#
# ### D.1 What each construction reads
#
# Four kinds of operation appear above. A **shift** reads exactly one earlier bar of the same
# series, and it is what the information lag is. A **rolling** window - every z-score, percentile,
# return, volatility and third moment - ends at its own row and reads a fixed number of that
# security's own bars backward. A **contemporaneous** relation - the variance risk premium, and the
# skew and term columns the loader supplies - reads two quantities stamped at the same row and no
# other row at all. A **cross-sectional** statistic - the eight percentiles - is taken with
# `.over("timestamp")`, so it reads every name quoted at that decision and nothing dated before or
# after it.
#
# None of the four is fitted: no bound, scaler or encoder here has parameters estimated once and
# applied to every row. The one asymmetry worth naming is that the rolling windows on the surface
# count **quoted** bars and those on the equity panel count **trading sessions**, because the two
# panels are indexed differently; the register's lookback is in bars of the family's own frame.
#
# ### D.2 Warmup
#
# A trailing window cannot produce a value until it has enough bars to fill. The audit checks that
# length rather than describing it: a column carrying a value before its window could have filled
# is reading bars that do not exist, and that is the failure it raises on.
#
# There are three audits because there are three frames to count in, and the lag is why the first
# two differ. A surface column's window is counted in the lagged surface panel and must clear its
# window **plus** the lag, because the first bar is spent on the shift. An equity column's window is
# counted in the bar panel, where no lag applies and the count is in trading sessions. The variance
# risk premium exists in neither: it is formed after the join, so it is counted in the assembled
# panel, where the count is again in quoted bars.
#
# A column built on top of another column has to clear both windows, and the audits declare the sum
# rather than the outer window alone. The asymmetry column averages a third moment of returns
# standardized by the short realized volatility, and the volatility-of-volatility takes the
# dispersion of that same volatility, so neither can produce a value until the volatility beneath it
# has filled. Declaring only the outer window would let the audit pass a column that filled twenty
# bars too early.

# %%
warmup_audit(
    lag_surface(surface).pipe(surface_dynamics),
    {
        "iv_30_atm": IV_LAG,
        "d_iv_30_atm": IV_LAG + 1,
        "iv_mom_21d": IV_LAG + WINDOWS["iv_momentum"][1],
        "iv_30_atm_z_63": IV_LAG + WINDOWS["iv_zscore"][0],
        "iv_30_atm_z_252": IV_LAG + WINDOWS["iv_zscore"][1],
        "iv_30_atm_pct_252": IV_LAG + WINDOWS["iv_percentile"],
        "skew_rr_z_63": IV_LAG + WINDOWS["skew_zscore"],
        "term_ratio_z_63": IV_LAG + WINDOWS["term_zscore"],
    },
    entity=ENTITY,
)

# %%
warmup_audit(
    equity_features(bars),
    {
        "mom_252d": WINDOWS["momentum"][-1],
        "mom_skip_recent": WINDOWS["skip_start"],
        "rv_63": WINDOWS["realized_vol"][1],
        "rv_20": WINDOWS["realized_vol"][0],
        "gk_vol_21": WINDOWS["garman_klass"],
        "realized_skew_21": WINDOWS["realized_vol"][0] + WINDOWS["realized_skew"] - 1,
        "vol_of_vol_21": WINDOWS["realized_vol"][0] + WINDOWS["vol_of_vol"] - 1,
    },
    entity=ENTITY,
)

# %%
warmup_audit(
    built,
    {"vrp_z_63": IV_LAG + WINDOWS["vrp_zscore"]},
    entity=ENTITY,
)

# %% [markdown]
# ### D.3 Withholding the holdout changes nothing
#
# Shifted, trailing, contemporaneous and within-date statistics share a property worth checking
# directly: recomputed on panels that stop before the holdout, they reproduce the same values on
# the rows the two builds share. A parameter fitted over a whole column does not, because
# truncating the column moves the parameter and with it every row it was applied to. Comparing two
# builds tests every emitted column at once and does not depend on anyone having flagged the
# transform that fits. A value on one side against a null on the other counts as a difference.

# %%
BEFORE = pl.col("timestamp") < HOLDOUT_START
seal = assert_values_agree(
    built.filter(BEFORE),
    build_features(surface.filter(BEFORE), bars.filter(BEFORE)),
    columns=feature_cols,
    keys=PANEL_KEY,
)
seal.filter(pl.col("column").is_in(["iv_30_atm_pct_252", "vrp_z_63", "iv_rank"]))

# %% [markdown]
# ## E. Matrix assembly and coverage
#
# The panel key is `timestamp` + `symbol`, and the matrix is the surface panel's rows: one name on
# one session it quoted. Nothing the equity loader supplied that is not a feature ever reached this
# frame, because C.3 selected the twelve computed columns off the bar panel and joined those alone,
# leaving the prices, the volume and the adjustment factors behind at the join. One column is
# dropped here, `sec_id`: it is the entity every trailing window was taken inside, and it is not
# part of the key, because the downstream join is on ticker and session.
#
# The two choices Section B made are measured here rather than asserted. Building the returns on
# the printed close instead of the adjusted one changes a one-session return by more than a
# percentage point on some rows, and every trailing window containing such a row inherits it;
# taking the windows inside the ticker instead of the security lets a window span two different
# companies. Neither is visible in the matrix once it is built, which is why the counts are
# printed. The second count is of bars whose trailing year contains at least one adjusted session,
# so it says how much of the momentum ladder the choice of price series reaches - a bar early in a
# security's history is counted against the history it has.

# %%
features = built.select([*PANEL_KEY, *feature_cols]).sort(PANEL_KEY)
assert set(built.columns) - set(features.columns) == {ENTITY}, "unexpected column dropped"
assert features.select(PANEL_KEY).is_duplicated().sum() == 0, "duplicate panel key"
assignment = assign_families(feature_cols, FAMILIES)
register_frame(FAMILIES, feature_cols).select(["family", "columns", "role", "representation"])

# %%
raw = bars.with_columns(
    pl.col("close").pct_change().over(ENTITY).alias("_raw"),
    pl.col("adj_close").pct_change().over(ENTITY).alias("_adj"),
).with_columns(((pl.col("_raw") - pl.col("_adj")).abs() > 0.01).cast(pl.Int32).alias("_gap"))
N_ADJUSTED = int(raw["_gap"].sum())
N_WINDOW_HIT = int(
    (
        raw.select(pl.col("_gap").rolling_sum(WINDOWS["momentum"][-1], min_samples=1).over(ENTITY))[
            "_gap"
        ]
        > 0
    ).sum()
)
N_TICKER_CROSS = int(
    bars.sort(["symbol", "timestamp"])
    .select((pl.col(ENTITY) != pl.col(ENTITY).shift(1).over("symbol")).fill_null(False))
    .to_series()
    .sum()
)

# %% [markdown] tags=["results"]
# The matrix carries **45 features** on **530,503 rows** across **633 names**, from **2017-01-03**
# to **2021-12-31**, one row per name and quoted session. Corporate actions move a one-session
# return by more than a percentage point on **1,069** security-sessions, and **16.4%** of the bar
# panel has a one-year window containing at least one of them. That is the share of the momentum
# ladder the adjusted series changes. Fifteen ticker reassignments are kept out of every window by
# keying inside the security instead.

# %%
sessions = bars["timestamp"].unique().sort()
WARMUP_END = sessions[max(f.lookback + f.lag for f in FAMILIES)]
coverage = family_coverage(features, assignment, every="1mo")
print(
    f"{len(feature_cols)} features, {len(features):,} rows, {features['symbol'].n_unique()} names"
)
print(f"{features['timestamp'].min()} to {features['timestamp'].max()}, warmup ends {WARMUP_END}")
print(
    f"{N_ADJUSTED:,} adjusted sessions; {N_WINDOW_HIT / len(bars):.1%} of bars carry one in a "
    "one-year window"
)
print(f"{N_TICKER_CROSS} ticker reassignments the security key keeps windows out of")

# %% [markdown]
# ### F1. Coverage through time
#
# Two things are visible and they have different causes. Below the marked boundary the long-window
# families are empty by construction: a one-year percentile cannot exist until a name has quoted
# for a year, so every family climbs as its own longest window fills and the last of them levels
# off at the boundary.
#
# After it, the gap that stays open is the one Section B measured. The two price families run just
# under complete, because a name with a surface row always has a bar and the only thing still
# missing is the warmup of a name that joined the index part-way through. The option-derived
# families cannot get there: roughly a fifth of name-sessions carry no solved at-the-money
# volatility, and the carry-forward in C.1 covers a short run of failures rather than a long one.
# Skew and term structure sit lowest of all, and that is the compounding - a measure taken between
# two tenors is missing whenever either tenor is, so its coverage is nearer the product of theirs
# than either one on its own.

# %%
plot_coverage_through_time(
    coverage,
    warmup_boundary=WARMUP_END,
    title="The option families stay thinner than the price families throughout",
    subtitle="Monthly non-null share per feature family",
    alt=(
        "Line chart of non-null share by feature family by month, on a y-axis running from zero "
        "to one. Realized volatility jumps to one within the first months and stays flat there. "
        "Equity momentum climbs through 2017 and steps up to one at the marked warmup boundary "
        "at the start of 2018. Every option-derived family settles below both of them and stays "
        "there for the rest of the sample: surface quality and the cross-sectional ranks around "
        "0.9, the implied volatility level a little under that, the implied volatility dynamics "
        "and the variance risk premium around 0.7, and skew and term structure lowest at "
        "roughly 0.6. All of them are ragged month to month where the two price families are "
        "smooth."
    ),
)

# %% [markdown]
# ### F4. The timing contract
#
# The lag is the more consequential half of the contract here and the half the figure cannot
# resolve: a one-bar gap against a lookback of up to a year is thinner than the line that draws
# it, so six of the eight bars appear to touch the decision line when only two of them do. The
# register is what the warmup audit above asserted against, and it is where the lag is legible.
# What the bars do show is the span each family reads, which sets where the warmup boundary in F1
# falls, and that two of the families read the current bar and nothing else.

# %%
plot_timing_contract(
    FAMILIES,
    bar_unit="daily bars of the family's own panel",
    title="Three families read a year of history and two read only the latest bar",
    subtitle="Register lookback per family; a gap at the right edge is a lag",
    alt=(
        "Horizontal bars, one per feature family, each extending leftward from the decision "
        "line at zero by that family's lookback. The cross-sectional ranks, the implied "
        "volatility dynamics and equity momentum run the full width of the axis to minus 252 "
        "bars. Skew and term structure, the variance risk premium and realized volatility reach "
        "about minus 63. The implied volatility level and the surface quality family have a "
        "lookback of one bar and are drawn as a sliver at the right edge, the second of them "
        "behind the decision label. The one-bar information lag the register carries for the six "
        "option-derived families is too narrow to be visible at this scale."
    ),
)

# %% [markdown]
# ## F. What the features look like
#
# Four properties decide whether this matrix can be used at all: the scale each feature arrives on,
# whether the cross-section disagrees enough to rank on, how much of the set is one ordering under
# several names, and how long a value lasts. `05_evaluation` is where the matrix is tested fold by
# fold for whether any of it predicts.
#
# ### F2. Feature distributions
#
# The implied-volatility family is shown on the scales a reader would judge it: the level, its
# daily change, its motion over a month, how far it sits from its own history at two windows, and
# its trailing percentile. The same quantity looks completely different in level and in percentile
# form, which is the point of carrying both.

# %%
plot_feature_distributions(
    features,
    [
        "iv_30_atm",
        "d_iv_30_atm",
        "iv_mom_21d",
        "iv_30_atm_z_63",
        "iv_30_atm_z_252",
        "iv_30_atm_pct_252",
    ],
    title="The trailing percentile is the only one of these that arrives near uniform",
    subtitle="Implied volatility family across all name-sessions, display tails clipped",
    alt=(
        "Six histograms in two rows. At-the-money implied volatility is right-skewed, peaking "
        "near a quarter with a long tail toward one. Its daily change is an extremely narrow "
        "spike at zero; its one-month change is peaked at zero too but far wider, spanning "
        "about minus a half to three quarters. The two z-scores below them are broad, "
        "right-skewed bells, the shorter-window one running from about minus two to four and "
        "the longer-window one to about six. The trailing percentile is close to uniform across "
        "its range with a tall spike at each end."
    ),
)

# %% [markdown]
# ### F3. Cross-sectional dispersion through time
#
# A cross-sectional strategy needs the cross-section to disagree. On a date where the band narrows
# to nothing there is nothing to rank, whatever the average level of the premium. The column shown
# is the variance risk premium, implied volatility against realized, because that is the quantity
# the hypothesis ranks on and the treatment the causal stage estimates an effect for.

# %%
plot_cross_sectional_dispersion(
    features,
    "ivrv_spread",
    every="1mo",
    title="The premium turns sharply negative in the shock and its band never closes",
    subtitle="Interdecile band of implied minus realized volatility, by month",
    alt=(
        "Shaded band of the 10th to 90th percentile of the implied-minus-realized volatility "
        "spread by month, with the median drawn through it. The median sits a little above zero "
        "for most of the sample and the band runs roughly minus 0.08 to plus 0.1. In the first "
        "quarter of 2020 the median drops to about minus 0.31 and the lower edge of the band to "
        "about minus 0.6 as realized volatility overtakes implied. Through the rest of 2020 the "
        "median recovers above zero and the band stays wider than before, narrowing again "
        "during 2021. The band is never a single line."
    ),
)

# %% [markdown]
# ### F5. Redundancy structure
#
# Clustering on the distance $1 - |\rho|$ groups features that carry the same ordering, whatever
# the sign. Above the cut two features are close enough that a linear model cannot separate their
# contributions. This states the clusters. Picking one representative per cluster needs a
# fold-aware criterion, which `05_evaluation` applies.

# %%
CUT = 0.7
clusters = plot_redundancy_clusters(
    features,
    feature_cols,
    cut=CUT,
    title="The surface levels are one ordering, and the momentum ladder another",
    subtitle=r"Average linkage on $1 - |\rho_s|$, cut drawn at $|\rho_s| = 0.7$",
    alt=(
        "Dendrogram of every feature in the matrix, distance running from one on the left to "
        "zero on the right with the cut drawn as a dashed vertical line. The tightest cluster "
        "is the three at-the-money implied volatility maturities with the two 25-delta wings, "
        "which join at almost zero distance. The two realized volatility windows and the "
        "Garman-Klass estimator form a second tight cluster, and the implied volatility and "
        "realized volatility ranks attach to that combined block. The variance risk premium, "
        "its z-score and its rank form a third. Each momentum horizon sits with its own "
        "percentile and with the risk-adjusted and skip-month forms. The term structure columns "
        "form their own block apart from the far slope, which sits among the implied volatility "
        "dynamics instead, and the skew features form another block. The two surface quality "
        "features branch off at the root, sharing an ordering with nothing else."
    ),
)

# %% [markdown] tags=["results"]
# Cutting the redundancy tree at $|\rho_s| = 0.7$ leaves **24 clusters** across the **45** columns,
# so nearly half the matrix repeats an ordering another column already carries.

# %%
print(f"{len(set(clusters.values()))} clusters over {len(feature_cols)} features at cut {CUT}")

# %% [markdown]
# ### F6. Persistence and rank stability
#
# The right-hand panel compares the ordering across consecutive **rebalances**, which
# `config/setup.yaml` declares as `weekly_friday_close`. The autocorrelation on the left is of the
# feature, not of the return, and it runs to four decision cycles. A feature whose value has
# decayed before the next rebalance cannot support that cadence, however well it predicts on the
# day it is computed. It is estimated per security on pairs of dates exactly one lag apart and
# summarized by the median over securities, with a bootstrap interval over them: a correlation
# pooled over every entity-date pair would read high whenever entities sit at different levels,
# whether or not any one of them persists.
#
# The entity here is the security rather than the ticker, for the reason Section B gave and Section
# E counted. A ticker reassigned to a new company would otherwise let this measurement read one
# company's value against another's and report the result as persistence. That is why the figure is
# drawn from the panel before `sec_id` was dropped rather than from the emitted matrix.

# %%
DECISION_DATES = (
    features.group_by(pl.col("timestamp").dt.truncate("1w"))
    .agg(pl.col("timestamp").max().alias("decision"))["decision"]
    .sort()
    .to_list()
)

plot_persistence(
    built,
    ["iv_30_atm", "iv_30_atm_z_63", "ivrv_spread", "rv_20", "mom_63d"],
    entity=ENTITY,
    max_lag=4 * DECISION_CYCLE,
    decision_dates=DECISION_DATES,
    title="The premium's memory is gone in four rebalances where its inputs keep half",
    subtitle=f"Median over securities to {4 * DECISION_CYCLE} sessions",
    alt=(
        "Two panels. On the left, autocorrelation against lag in bars: all five series start "
        "near one. The quarterly return decays slowest and is still near 0.57 at twenty "
        "sessions; the realized volatility and the implied volatility level are both near 0.45 "
        "there. The implied volatility z-score and the implied-minus-realized spread decay much "
        "faster and reach nearly zero by twenty sessions, the spread the lower of the two. The "
        "bootstrap ribbon is narrow enough to be hard to see except around the implied "
        "volatility level. On the right, the cross-sectional rank correlation between "
        "consecutive weekly rebalances: the implied volatility level and the quarterly return "
        "are highest at about 0.9, the realized volatility just below them, the "
        "implied-minus-realized spread about 0.65 and the z-score lowest at about 0.55."
    ),
)

# %% [markdown]
# ## G. Emit
#
# The matrix goes to `features/financial.parquet`, and it is read twice:
# [`04_model_based_features`](04_model_based_features.ipynb) takes the implied volatility level and
# the premium from it and fits a conditional volatility model beside them, and
# [`05_evaluation`](05_evaluation.ipynb) reads the whole matrix to test fold by fold whether any of
# it predicts.
#
# Beside the parquet goes a **digest sidecar**: a small JSON file recording a hash of the values in
# the matrix, its row count and its key columns, plus a hash of each panel it was built from. The
# hash is taken over the content rather than the file's bytes, so re-writing the same values in a
# different row order leaves it alone and changing any one value moves it. That is what makes it
# useful to a later stage: a stage that recorded which matrix it trained on can tell whether the
# matrix has since changed, which the file name and the modification time cannot. This stage reads
# no upstream case-study artifact, so the inputs it records are the two loaded panels alone, each
# restricted to the columns and window actually consumed.

# %%
record = write_artifact(
    features,
    FEATURES_DIR / "financial.parquet",
    keys=PANEL_KEY,
    written_by="case_studies/sp500_equity_option_analytics/03_financial_features.py",
    inputs={
        "load_sp500_daily_bars": value_digest(
            bars.select([*PANEL_KEY, ENTITY, "open", "high", "low", "close", "adj_factor"])
        ),
        "load_sp500_options_surface": value_digest(surface.select([*PANEL_KEY, *SURFACE_COLS])),
    },
)
print(f"Wrote {display_path(FEATURES_DIR / 'financial.parquet')}, digest {record['digest']}")

# %% [markdown]
# ## Key takeaways
#
# - **State the timing contract before writing the feature.** The register fixes each family's
#   lookback and lag in the configuration, and the warmup assertion, the timing figure and the
#   review a reader can run all read those numbers rather than re-deriving them from the code.
# - **Two sources means two observability rules, applied once each.** The surface is knowable a
#   session after the close it summarizes and the share price is the snapshot itself; lagging the
#   loaded columns rather than the finished ones is what stops a column added later from being
#   silently unlagged.
# - **Match the price series and the entity to the question.** Returns need prices that carry their
#   own splits and dividends, and windows need the security rather than the ticker. Section E
#   measures both, because neither is visible in the matrix once it is built.
# - **Show that nothing was fitted across the sample by rebuilding, not by reading the code.**
#   Recomputing the panel with the later dates withheld and comparing every value on the shared rows
#   catches a transform that fits, including one nobody thought to look for.
# - **Read the matrix before modelling it.** Distribution, dispersion, redundancy and decay each
#   rule out a use: a feature with no cross-sectional spread cannot rank, and one whose ordering
#   decays inside the rebalance cycle cannot be traded at that cadence.
#
# ### Known limitations
#
# - The surface panel is sparse in time, so an option-derived window counts quoted sessions and an
#   equity window counts trading sessions. The two are the same for a continuously quoted name and
#   diverge for a thinly quoted one, and the register's lookback is in bars of its own panel.
# - A failed implied-volatility solve leaves a null that the carry-forward only partly repairs, so
#   the option-derived columns never reach the coverage of the price columns and the measures built
#   between two tenors reach it least. A model trained on this matrix therefore sees a different
#   number of rows per feature, and how each one handles a missing value is a modelling choice
#   rather than something settled here.
# - The carry-forward in C.1 makes a value stale rather than missing. It is backward-looking, so it
#   cannot leak, but a carried surface is indistinguishable from one that was quoted and did not
#   move, and nothing emitted here records how old a value is: the limit counts rows, not days, and
#   the surface-quality columns describe the last solve rather than its age. A matrix that had to
#   distinguish the two would carry the age of each carried value as its own feature.
# - The premium compares a forward-looking implied month against a backward-looking realized one.
#   `04_model_based_features` replaces the second half with a conditional forecast, which is what
#   makes the two halves comparable.
# - Every feature here is a rule written in advance. `04_model_based_features` adds the features
#   that are themselves model outputs, where the rule is estimated from the data.
