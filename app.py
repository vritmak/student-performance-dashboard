import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

# 1. Page Configuration
st.set_page_config(
    page_title="Student Performance Dashboard",
    page_icon="🎓",
    layout="wide"
)

st.title("🎓 Student Performance Analysis Dashboard")
st.markdown(
    "Upload **any student CSV dataset** from the sidebar to automatically calculate averages, "
    "spot top performers, compare subjects, analyze attendance impact, and discover subject correlations."
)

# 2. Helper Functions (Cached for speed)
@st.cache_data
def generate_sample_data():
    """Generates a realistic 100-student sample CSV for instant testing."""
    np.random.seed(42)
    n = 100
    attendance = np.random.randint(55, 100, size=n)
    math = np.clip((attendance * 0.65 + np.random.normal(20, 10, n)).astype(int), 0, 100)
    science = np.clip((math * 0.5 + attendance * 0.3 + np.random.normal(10, 8, n)).astype(int), 0, 100)
    english = np.clip((attendance * 0.5 + np.random.normal(30, 12, n)).astype(int), 0, 100)
    history = np.clip((english * 0.4 + attendance * 0.3 + np.random.normal(20, 10, n)).astype(int), 0, 100)
    cs = np.clip((math * 0.6 + np.random.normal(30, 9, n)).astype(int), 0, 100)

    return pd.DataFrame({
        "Student_ID": [f"STU_{i:03d}" for i in range(1, n + 1)],
        "Name": [f"Student {i}" for i in range(1, n + 1)],
        "Attendance_Pct": attendance,
        "Math": math,
        "Science": science,
        "English": english,
        "History": history,
        "Computer_Science": cs
    })

@st.cache_data
def load_csv(file):
    return pd.read_csv(file)

# 3. Sidebar: Upload CSV or Use Sample Data
st.sidebar.header("1. Upload Dataset")
uploaded_file = st.sidebar.file_uploader("Upload your CSV file", type=["csv"])

sample_df = generate_sample_data()

# Allow users to download the sample CSV if they want a template
st.sidebar.download_button(
    label="📥 Download Sample CSV Template",
    data=sample_df.to_csv(index=False).encode("utf-8"),
    file_name="sample_student_data.csv",
    mime="text/csv"
)

if uploaded_file is not None:
    try:
        df = load_csv(uploaded_file)
        st.sidebar.success(f"Loaded `{uploaded_file.name}` ({len(df)} rows)")
    except Exception as e:
        st.error(f"Error reading CSV file: {e}")
        st.stop()
else:
    st.info("👈 No CSV uploaded yet. Currently displaying the **built-in sample dataset**. Upload a CSV in the sidebar to analyze your own data!")
    df = sample_df.copy()

# 4. Sidebar: Dynamic Column Mapping
st.sidebar.header("2. Map Your Columns")

all_cols = df.columns.tolist()
numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
non_numeric_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()

if not numeric_cols:
    st.error("Your CSV does not contain any numeric columns to analyze.")
    st.stop()

# Smart default for Student Name / ID column
name_options = ["(Use Row Number)"] + all_cols
default_name_idx = 0
for idx, col in enumerate(all_cols):
    if any(k in col.lower() for k in ["name", "student", "id"]):
        default_name_idx = idx + 1
        break
else:
    if non_numeric_cols:
        default_name_idx = all_cols.index(non_numeric_cols[0]) + 1

selected_name_col = st.sidebar.selectbox(
    "Student Name / ID Column",
    options=name_options,
    index=default_name_idx
)

# Smart default for Attendance column (Optional)
attendance_options = ["None (Skip Attendance Analysis)"] + numeric_cols
default_att_idx = 0
for idx, col in enumerate(numeric_cols):
    if any(k in col.lower() for k in ["attend", "presence"]):
        default_att_idx = idx + 1
        break

selected_att_col = st.sidebar.selectbox(
    "Attendance Column (Optional)",
    options=attendance_options,
    index=default_att_idx
)

# Smart default for Subject columns
available_subject_cols = [c for c in numeric_cols if c != selected_att_col]
default_subjects = [
    c for c in available_subject_cols
    if not any(skip in c.lower() for skip in ["id", "roll", "total", "avg", "average", "age"])
]
if not default_subjects:
    default_subjects = available_subject_cols[:5]

subject_cols = st.sidebar.multiselect(
    "Select Subject Score Columns",
    options=available_subject_cols,
    default=default_subjects
)

if not subject_cols:
    st.warning("⚠️ Please select at least one subject column in the sidebar to generate the analysis.")
    st.stop()

# 5. Prepare Working DataFrame & Compute Averages
work_df = df.copy()

if selected_name_col == "(Use Row Number)":
    student_col = "Student_Label"
    work_df[student_col] = [f"Student {i + 1}" for i in range(len(work_df))]
else:
    student_col = selected_name_col
    work_df[student_col] = work_df[student_col].astype(str)

work_df["Total_Marks"] = work_df[subject_cols].sum(axis=1).round(2)
work_df["Average_Marks"] = work_df[subject_cols].mean(axis=1).round(2)

# Top-level KPIs
overall_avg = work_df["Average_Marks"].mean()
highest_avg = work_df["Average_Marks"].max()
top_student_row = work_df.loc[work_df["Average_Marks"].idxmax()]
best_subject = work_df[subject_cols].mean().idxmax()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Students", f"{len(work_df)}")
col2.metric("Overall Class Average", f"{overall_avg:.2f}")
col3.metric("Highest Student Avg", f"{highest_avg:.2f}", delta=f"{top_student_row[student_col]}")
col4.metric("Highest Scoring Subject", best_subject, delta=f"{work_df[best_subject].mean():.2f} avg")

st.divider()

# 6. Interactive Visualization Tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🏆 Top Performers",
    "📚 Subject-Wise Comparison",
    "📈 Attendance vs. Marks",
    "🔗 Subject Correlations",
    "📄 Data Explorer"
])

# --- TAB 1: Top Performers ---
with tab1:
    st.subheader("Top Performing Students")
    top_n = st.slider("Select number of top students to display", min_value=3, max_value=min(25, len(work_df)), value=min(5, len(work_df)))

    top_students = work_df.nlargest(top_n, "Average_Marks")
    display_cols = [student_col] + ([selected_att_col] if selected_att_col != "None (Skip Attendance Analysis)" else []) + subject_cols + ["Total_Marks", "Average_Marks"]

    c1, c2 = st.columns([1.2, 1])
    with c1:
        st.markdown(f"**Top {top_n} Students Leaderboard**")
        st.dataframe(top_students[display_cols], width="stretch", hide_index=True)

    with c2:
        fig_top = px.bar(
            top_students.sort_values("Average_Marks", ascending=True),
            x="Average_Marks",
            y=student_col,
            orientation="h",
            text="Average_Marks",
            color="Average_Marks",
            color_continuous_scale="Viridis",
            title=f"Top {top_n} Students by Average Marks"
        )
        fig_top.update_traces(texttemplate="%{text:.2f}", textposition="outside")
        fig_top.update_layout(showlegend=False, coloraxis_showscale=False, yaxis_title="")
        st.plotly_chart(fig_top, width="stretch")

    st.subheader("Highest Scorer in Each Subject")
    toppers_data = []
    for subj in subject_cols:
        max_val = work_df[subj].max()
        names = work_df.loc[work_df[subj] == max_val, student_col].tolist()
        toppers_data.append({
            "Subject": subj,
            "Highest Score": max_val,
            "Top Scorer(s)": ", ".join(names[:5]) + ("..." if len(names) > 5 else "")
        })
    st.dataframe(pd.DataFrame(toppers_data), width="stretch", hide_index=True)

# --- TAB 2: Subject-Wise Comparison ---
with tab2:
    st.subheader("Subject-Wise Performance Analysis")

    subj_means = work_df[subject_cols].mean().reset_index()
    subj_means.columns = ["Subject", "Average Marks"]
    subj_means = subj_means.sort_values("Average Marks", ascending=False)

    col_a, col_b = st.columns(2)
    with col_a:
        fig_bar = px.bar(
            subj_means,
            x="Subject",
            y="Average Marks",
            color="Subject",
            text="Average Marks",
            title="Average Marks by Subject"
        )
        fig_bar.update_traces(texttemplate="%{text:.2f}", textposition="outside")
        fig_bar.update_layout(showlegend=False)
        st.plotly_chart(fig_bar, width="stretch")

    with col_b:
        df_melted = work_df.melt(value_vars=subject_cols, var_name="Subject", value_name="Marks")
        fig_box = px.box(
            df_melted,
            x="Subject",
            y="Marks",
            color="Subject",
            title="Score Distribution & Outliers Across Subjects"
        )
        fig_box.update_layout(showlegend=False)
        st.plotly_chart(fig_box, width="stretch")

    st.markdown("**Detailed Subject Statistics**")
    stats_df = work_df[subject_cols].agg(["count", "mean", "median", "min", "max", "std"]).T.round(2)
    stats_df.index.name = "Subject"
    st.dataframe(stats_df.reset_index(), width="stretch", hide_index=True)

# --- TAB 3: Attendance vs. Marks ---
with tab3:
    st.subheader("Attendance vs. Average Marks")

    if selected_att_col == "None (Skip Attendance Analysis)":
        st.info("No attendance column selected. Choose an attendance column in the sidebar to view this chart.")
    else:
        valid_att = work_df[[student_col, selected_att_col, "Average_Marks"]].dropna()

        if len(valid_att) < 2 or valid_att[selected_att_col].nunique() < 2:
            st.warning("Not enough varied attendance data to plot a trend.")
        else:
            att_corr = valid_att[selected_att_col].corr(valid_att["Average_Marks"])
            st.metric("Pearson Correlation (Attendance vs. Average Marks)", f"{att_corr:.2f}")

            fig_att = px.scatter(
                valid_att,
                x=selected_att_col,
                y="Average_Marks",
                hover_name=student_col,
                title=f"{selected_att_col} vs. Average Marks",
                opacity=0.75
            )

            # Add regression trendline using NumPy (no extra libraries needed)
            slope, intercept = np.polyfit(valid_att[selected_att_col], valid_att["Average_Marks"], 1)
            x_line = np.linspace(valid_att[selected_att_col].min(), valid_att[selected_att_col].max(), 100)
            y_line = slope * x_line + intercept

            fig_att.add_trace(
                go.Scatter(
                    x=x_line,
                    y=y_line,
                    mode="lines",
                    name="Trendline",
                    line=dict(color="red", width=2)
                )
            )
            st.plotly_chart(fig_att, width="stretch")

# --- TAB 4: Subject Correlations ---
with tab4:
    st.subheader("Correlation Between Different Subjects")

    if len(subject_cols) < 2:
        st.warning("Select at least 2 subject columns in the sidebar to compute correlations.")
    else:
        corr_matrix = work_df[subject_cols].corr().round(2)

        fig_corr = px.imshow(
            corr_matrix,
            text_auto=".2f",
            aspect="auto",
            color_continuous_scale="RdBu_r",
            zmin=-1,
            zmax=1,
            title="Subject Correlation Heatmap"
        )
        st.plotly_chart(fig_corr, width="stretch")

        # Automatically highlight the strongest pair
        corr_pairs = corr_matrix.where(np.triu(np.ones(corr_matrix.shape), k=1).astype(bool)).stack()
        if not corr_pairs.empty:
            strongest_pair = corr_pairs.idxmax()
            strongest_val = corr_pairs.max()
            st.success(f"💡 **Strongest Subject Relationship:** **{strongest_pair[0]}** and **{strongest_pair[1]}** (Correlation: **{strongest_val:.2f}**)")

# --- TAB 5: Data Explorer ---
with tab5:
    st.subheader("Processed Dataset & Export")
    search_query = st.text_input("Search by Student Name / ID", "")

    filtered_df = work_df[display_cols]
    if search_query:
        filtered_df = filtered_df[filtered_df[student_col].str.contains(search_query, case=False, na=False)]

    st.dataframe(filtered_df, width="stretch", hide_index=True)

    st.download_button(
        label="📥 Download Processed Results (with Totals & Averages)",
        data=filtered_df.to_csv(index=False).encode("utf-8"),
        file_name="processed_student_performance.csv",
        mime="text/csv"
    )

