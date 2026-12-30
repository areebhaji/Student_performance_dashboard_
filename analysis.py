import pandas as pd
import streamlit as st
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"


def _read_csv_auto(filepath: Path) -> pd.DataFrame:
    """Read CSV safely regardless of comma or semicolon delimiter."""
    if not filepath.exists():
        raise FileNotFoundError(
            f"Missing dataset file: {filepath}. Please place it in the data/ folder."
        )
    df = pd.read_csv(filepath, sep=None, engine="python")
    df.columns = df.columns.str.strip()
    return df


def _clean_and_engineer_grades(df: pd.DataFrame, subject_name: str) -> pd.DataFrame:
    """Phase 2 cleaning and feature engineering for the Grades dataset."""
    df = df.copy()
    df["subject"] = subject_name

    # Verify numeric types
    for col in ["G1", "G2", "G3", "absences", "failures"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    # Verify categorical types
    for col in ["school", "sex", "address"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    # Course Completion Proxy
    def get_completion_proxy(g3: int) -> str:
        if g3 >= 10:
            return "Completed (Pass)"
        elif g3 >= 1:
            return "Failed"
        return "Grade 0 (Possible Withdrawal/Absent)"

    df["completion_proxy"] = df["G3"].apply(get_completion_proxy)

    # Absence Bands: 0, 1-5, 6-10, 11-20, >20
    df["absence_band"] = pd.cut(
        df["absences"],
        bins=[-1, 0, 5, 10, 20, float("inf")],
        labels=["0", "1-5", "6-10", "11-20", ">20"],
    ).astype(str)

    # Warning Sign Score (0-4)
    df["flag_g1_low"] = (df["G1"] < 10).astype(int)
    df["flag_g2_low"] = (df["G2"] < 10).astype(int)
    df["flag_past_failure"] = (df["failures"] > 0).astype(int)
    df["flag_high_absences"] = (df["absences"] > 10).astype(int)

    df["warning_score"] = (
        df["flag_g1_low"]
        + df["flag_g2_low"]
        + df["flag_past_failure"]
        + df["flag_high_absences"]
    )

    # Risk Tier: 0 -> No Risk, 1 -> Monitor, 2+ -> Prompt Mentoring
    def get_risk_tier(score: int) -> str:
        if score == 0:
            return "No Risk"
        elif score == 1:
            return "Monitor"
        return "Prompt Mentoring"

    df["risk_tier"] = df["warning_score"].apply(get_risk_tier)
    return df


@st.cache_data
def load_grades_data() -> pd.DataFrame:
    """Load Mathematics (395 rows) and Portuguese (649 rows) datasets."""
    mat = _clean_and_engineer_grades(
        _read_csv_auto(DATA_DIR / "student-mat.csv"), "Mathematics"
    )
    por = _clean_and_engineer_grades(
        _read_csv_auto(DATA_DIR / "student-por.csv"), "Portuguese"
    )
    return pd.concat([mat, por], ignore_index=True)


@st.cache_data
def load_xapi_data() -> pd.DataFrame:
    """Load XAPI-Edu-Data (480 rows) independently — never merged with Grades data."""
    df = _read_csv_auto(DATA_DIR / "xAPI-Edu-Data.csv")

    for col in ["raisedhands", "VisITedResources", "AnnouncementsView", "Discussion"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    for col in ["Topic", "Class", "StudentAbsenceDays"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    return df