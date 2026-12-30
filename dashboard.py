import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from analysis import load_grades_data, load_xapi_data

st.set_page_config(
    page_title="Student Performance Dashboard",
    page_icon="📊",
    layout="wide",
)

st.title("Student Performance & Early-Warning Dashboard")
st.caption(
    "Interactive analytics aligned with the IEEE Literature Survey — separating "
    "Student Alcohol Consumption (Grades) and XAPI-Edu-Data (LMS Engagement)."
)

# --- Load both datasets independently ---
try:
    grades_raw = load_grades_data()
    xapi_raw = load_xapi_data()
except FileNotFoundError as e:
    st.error(str(e))
    st.stop()

# --- Phase 4: Global Sidebar Filters (Grades Dataset) ---
st.sidebar.header("Filters (Grades Dataset)")

selected_subjects = st.sidebar.multiselect(
    "Subject",
    options=sorted(grades_raw["subject"].unique()),
    default=sorted(grades_raw["subject"].unique()),
)
selected_schools = st.sidebar.multiselect(
    "School (GP / MS)",
    options=sorted(grades_raw["school"].unique()),
    default=sorted(grades_raw["school"].unique()),
)
selected_gender = st.sidebar.multiselect(
    "Gender",
    options=sorted(grades_raw["sex"].unique()),
    default=sorted(grades_raw["sex"].unique()),
)
selected_address = st.sidebar.multiselect(
    "Area (U = Urban, R = Rural)",
    options=sorted(grades_raw["address"].unique()),
    default=sorted(grades_raw["address"].unique()),
)
selected_risk = st.sidebar.multiselect(
    "Risk Tier",
    options=["No Risk", "Monitor", "Prompt Mentoring"],
    default=["No Risk", "Monitor", "Prompt Mentoring"],
)

grades = grades_raw[
    grades_raw["subject"].isin(selected_subjects)
    & grades_raw["school"].isin(selected_schools)
    & grades_raw["sex"].isin(selected_gender)
    & grades_raw["address"].isin(selected_address)
    & grades_raw["risk_tier"].isin(selected_risk)
].copy()

st.sidebar.markdown("---")
st.sidebar.caption(
    f"Showing **{len(grades)}** of **{len(grades_raw)}** Grades records "
    f"and **{len(xapi_raw)}** XAPI records."
)

if grades.empty:
    st.warning("No students match the current sidebar filters. Adjust your selection.")
    st.stop()

# --- Phase 3: 4 Core Dashboard Views ---
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "1. Overview (Marks & Completion)",
        "2. Attendance & Engagement",
        "3. Subject & Group Comparison",
        "4. Student Support & Early Warning",
    ]
)

# =========================
# TAB 1: OVERVIEW
# =========================
with tab1:
    st.subheader("Key Performance Indicators")
    total_students = len(grades)
    mean_g3 = grades["G3"].mean()
    pass_rate = (grades["G3"] >= 10).mean() * 100
    at_risk_count = (grades["warning_score"] >= 2).sum()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Students", f"{total_students}")
    c2.metric("Mean Final Grade (G3)", f"{mean_g3:.2f} / 20")
    c3.metric("Completion / Pass Rate", f"{pass_rate:.1f}%")
    c4.metric("At-Risk (2+ Signs)", f"{at_risk_count}")

    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown("**Final Grade (G3) Distribution (Fig. 1)**")
        fig_hist = px.histogram(
            grades,
            x="G3",
            color="subject",
            barmode="overlay",
            nbins=21,
            opacity=0.7,
            labels={"G3": "Final Grade (G3)", "count": "Students", "subject": "Subject"},
        )
        fig_hist.update_traces(
            hovertemplate="Grade: %{x}<br>Students: %{y}<extra>%{fullData.name}</extra>"
        )
        fig_hist.add_vline(
            x=10, line_dash="dash", line_color="red", annotation_text="Pass (10)"
        )
        st.plotly_chart(fig_hist, use_container_width=True)

    with col_right:
        st.markdown("**Course Completion Proxy Share (Fig. 5)**")
        comp_df = (
            grades.groupby(["subject", "completion_proxy"])
            .size()
            .reset_index(name="count")
        )
        comp_df["pct"] = (
            comp_df["count"] / comp_df.groupby("subject")["count"].transform("sum") * 100
        )
        fig_comp = px.bar(
            comp_df,
            x="subject",
            y="pct",
            color="completion_proxy",
            text=comp_df["pct"].round(1).astype(str) + "%",
            labels={
                "subject": "Subject",
                "pct": "Share (%)",
                "completion_proxy": "Status",
            },
            color_discrete_map={
                "Completed (Pass)": "#2ecc71",
                "Failed": "#f39c12",
                "Grade 0 (Possible Withdrawal/Absent)": "#e74c3c",
            },
        )
        fig_comp.update_layout(barmode="stack")
        fig_comp.update_traces(
            hovertemplate="%{x}<br>%{fullData.name}: %{y:.1f}% (n=%{customdata[0]})<extra></extra>",
            customdata=comp_df[["count"]].values,
        )
        st.plotly_chart(fig_comp, use_container_width=True)

# =========================
# TAB 2: ATTENDANCE & ENGAGEMENT
# =========================
with tab2:
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Pass Rate by Absence Band — Grades Data (Fig. 3)**")
        band_order = ["0", "1-5", "6-10", "11-20", ">20"]
        abs_df = (
            grades.groupby("absence_band")
            .agg(
                total=("G3", "count"),
                passed=("G3", lambda s: (s >= 10).sum()),
            )
            .reindex(band_order)
            .fillna(0)
            .reset_index()
        )
        abs_df["pass_rate"] = abs_df.apply(
            lambda r: (r["passed"] / r["total"] * 100) if r["total"] > 0 else 0, axis=1
        )
        fig_abs = px.bar(
            abs_df,
            x="absence_band",
            y="pass_rate",
            text=abs_df["pass_rate"].round(1).astype(str) + "%",
            custom_data=["total", "passed"],
            labels={"absence_band": "Absence Band", "pass_rate": "Pass Rate (%)"},
        )
        fig_abs.update_traces(
            hovertemplate=(
                "Band: %{x}<br>Pass Rate: %{y:.1f}%<br>"
                "Passed: %{customdata[1]} / %{customdata[0]}<extra></extra>"
            )
        )
        st.plotly_chart(fig_abs, use_container_width=True)
        st.info(
            "Note: Students with G3 = 0 often show zero recorded absences "
            "(possible withdrawal or exam absence rather than perfect attendance)."
        )

    with col2:
        st.markdown("**Performance Class by Absence Band — XAPI Data (Fig. 4)**")
        if "StudentAbsenceDays" in xapi_raw.columns and "Class" in xapi_raw.columns:
            xapi_abs = (
                xapi_raw.groupby(["StudentAbsenceDays", "Class"])
                .size()
                .reset_index(name="count")
            )
            xapi_abs["pct"] = (
                xapi_abs["count"]
                / xapi_abs.groupby("StudentAbsenceDays")["count"].transform("sum")
                * 100
            )
            fig_xapi_abs = px.bar(
                xapi_abs,
                x="StudentAbsenceDays",
                y="pct",
                color="Class",
                barmode="group",
                text=xapi_abs["pct"].round(1).astype(str) + "%",
                category_orders={"Class": ["L", "M", "H"]},
                labels={
                    "StudentAbsenceDays": "Absence Days",
                    "pct": "Share (%)",
                    "Class": "Performance Class",
                },
            )
            st.plotly_chart(fig_xapi_abs, use_container_width=True)

    st.markdown("**LMS Activity Counts by Performance Class — XAPI Data (Fig. 8)**")
    lms_cols = ["raisedhands", "VisITedResources", "AnnouncementsView", "Discussion"]
    available_lms = [c for c in lms_cols if c in xapi_raw.columns]
    if available_lms:
        lms_avg = (
            xapi_raw.groupby("Class")[available_lms]
            .mean()
            .reset_index()
            .melt(id_vars="Class", var_name="Activity", value_name="Average Count")
        )
        fig_lms = px.bar(
            lms_avg,
            x="Activity",
            y="Average Count",
            color="Class",
            barmode="group",
            category_orders={"Class": ["L", "M", "H"]},
            labels={"Class": "Performance Class"},
        )
        fig_lms.update_traces(
            hovertemplate="%{x}<br>Class %{fullData.name}: %{y:.1f}<extra></extra>"
        )
        st.plotly_chart(fig_lms, use_container_width=True)

# =========================
# TAB 3: SUBJECT & GROUP COMPARISON
# =========================
with tab3:
    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown("**12-Subject Performance Breakdown — XAPI Data (Fig. 6)**")
        if "Topic" in xapi_raw.columns and "Class" in xapi_raw.columns:
            subj_df = (
                xapi_raw.groupby(["Topic", "Class"]).size().reset_index(name="count")
            )
            subj_totals = subj_df.groupby("Topic")["count"].sum().to_dict()
            subj_df["Topic_Label"] = subj_df["Topic"].apply(
                lambda t: f"{t} (n={subj_totals[t]})"
            )
            subj_df["pct"] = (
                subj_df["count"]
                / subj_df.groupby("Topic")["count"].transform("sum")
                * 100
            )
            fig_subj = px.bar(
                subj_df,
                y="Topic_Label",
                x="pct",
                color="Class",
                orientation="h",
                category_orders={"Class": ["L", "M", "H"]},
                labels={"Topic_Label": "Subject (Sample Size)", "pct": "Share (%)"},
            )
            fig_subj.update_layout(barmode="stack", height=450)
            st.plotly_chart(fig_subj, use_container_width=True)

    with col_b:
        st.markdown("**Pass Rate by Student Group — Grades Data (Fig. 7)**")
        group_col = st.selectbox(
            "Compare pass rate by:",
            options=["sex", "school", "address", "flag_past_failure"],
            format_func=lambda x: {
                "sex": "Gender",
                "school": "School (GP vs. MS)",
                "address": "Urban vs. Rural",
                "flag_past_failure": "Past Failure (0 = No, 1 = Yes)",
            }[x],
        )
        grp_df = (
            grades.groupby(group_col)
            .agg(total=("G3", "count"), passed=("G3", lambda s: (s >= 10).sum()))
            .reset_index()
        )
        grp_df["pass_rate"] = grp_df["passed"] / grp_df["total"] * 100
        grp_df["label"] = grp_df[group_col].astype(str) + " (n=" + grp_df["total"].astype(str) + ")"
        fig_grp = px.bar(
            grp_df,
            x="label",
            y="pass_rate",
            text=grp_df["pass_rate"].round(1).astype(str) + "%",
            labels={"label": "Group", "pass_rate": "Pass Rate (%)"},
        )
        st.plotly_chart(fig_grp, use_container_width=True)

    st.markdown("**Grade Trajectory (G1 → G2 → G3) by Final Outcome (Fig. 2)**")
    traj = grades.copy()
    traj["outcome"] = traj["G3"].apply(
        lambda g: "Fail (<10)" if g < 10 else ("Strong (≥14)" if g >= 14 else "Pass (10–13)")
    )
    traj_avg = (
        traj.groupby("outcome")[["G1", "G2", "G3"]]
        .mean()
        .reset_index()
        .melt(id_vars="outcome", var_name="Term", value_name="Average Grade")
    )
    fig_traj = px.line(
        traj_avg,
        x="Term",
        y="Average Grade",
        color="outcome",
        markers=True,
        labels={"outcome": "Final Outcome"},
    )
    fig_traj.update_yaxes(range=[0, 20])
    st.plotly_chart(fig_traj, use_container_width=True)

# =========================
# TAB 4: STUDENT SUPPORT & EARLY WARNING LIST
# =========================
with tab4:
    st.subheader("Early-Warning Rule Comparison & Mentoring Roster")

    rule_choice = st.radio(
        "Select Early-Warning Rule:",
        options=[
            "Rule A (G1 < 10)",
            "Rule B (G1 < 10, past failure, or absences > 10)",
            "Rule C (G2 < 10)",
        ],
        horizontal=True,
    )

    ew = grades.copy()
    ew["actual_fail"] = ew["G3"] < 10

    if rule_choice.startswith("Rule A"):
        ew["flagged"] = ew["G1"] < 10
    elif rule_choice.startswith("Rule B"):
        ew["flagged"] = (ew["G1"] < 10) | (ew["failures"] > 0) | (ew["absences"] > 10)
    else:
        ew["flagged"] = ew["G2"] < 10

    tp = int((ew["flagged"] & ew["actual_fail"]).sum())
    fp = int((ew["flagged"] & ~ew["actual_fail"]).sum())
    fn = int((~ew["flagged"] & ew["actual_fail"]).sum())
    recall = (tp / (tp + fn) * 100) if (tp + fn) > 0 else 0.0
    precision = (tp / (tp + fp) * 100) if (tp + fp) > 0 else 0.0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Flagged Students", int(ew["flagged"].sum()))
    m2.metric("True Positives (Caught Fails)", tp)
    m3.metric("Recall", f"{recall:.1f}%")
    m4.metric("Precision", f"{precision:.1f}%")

    def build_reason(row):
        reasons = []
        if row["flag_g1_low"]:
            reasons.append("G1 < 10")
        if row["flag_g2_low"]:
            reasons.append("G2 < 10")
        if row["flag_past_failure"]:
            reasons.append(f"{row['failures']} past failure(s)")
        if row["flag_high_absences"]:
            reasons.append(f"{row['absences']} absences (>10)")
        return ", ".join(reasons) if reasons else "No warning signs"

    def suggest_action(score):
        if score == 4:
            return "Immediate 1-on-1 mentoring & attendance outreach"
        elif score >= 2:
            return "Schedule academic advising & tutoring check-in"
        elif score == 1:
            return "Monitor next assessment & send study resources"
        return "No action needed"

    ew["Reason for Flag"] = ew.apply(build_reason, axis=1)
    ew["Suggested Action"] = ew["warning_score"].apply(suggest_action)

    display_cols = [
        "subject",
        "school",
        "sex",
        "age",
        "G1",
        "G2",
        "G3",
        "absences",
        "failures",
        "warning_score",
        "risk_tier",
        "Reason for Flag",
        "Suggested Action",
    ]
    available_cols = [c for c in display_cols if c in ew.columns]

    flagged_table = ew[ew["flagged"]].sort_values(
        by=["warning_score", "G3"], ascending=[False, True]
    )[available_cols]

    st.dataframe(flagged_table, use_container_width=True, height=400)

    csv_data = flagged_table.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Download Flagged Mentoring Roster (CSV)",
        data=csv_data,
        file_name="flagged_students_mentoring_list.csv",
        mime="text/csv",
    )

# --- Phase 6: Ethics & Limitations Notice ---
st.markdown("---")
st.caption(
    "**Ethics & Limitations Notice:** Early-warning flags are designed solely to "
    "prompt supportive human mentoring—never automated penalties or grading decisions. "
    "The public Kaggle datasets are historical proxies and require local validation "
    "before real-world institutional deployment."
)