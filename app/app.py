"""MetroCare - Emergency room analysis: Streamlit app.

Reproduces the whole pipeline (ingestion, transformation, macro analysis)
and lets the user export the insights.

Run it from the project root:

    uv run streamlit run app/app.py
"""

import io
import re
import zipfile
from pathlib import Path
from typing import IO

import altair as alt
import matplotlib

matplotlib.use("Agg")  # no GUI backend: the figures are rendered by Streamlit

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.figure import Figure
from openpyxl.drawing.image import Image

PART_COLUMNS = {
    "date",
    "patient_id",
    "patient_gender",
    "patient_birthday_year",
    "date_year_admission",
    "date_year_birthday",
    "patient_sat_score_on_20",
    "patient_first_inital",
    "patient_last_name",
    "patient_race",
    "patient_admin_flag",
    "patient_waittime",
    "department_referral",
}
MAPPING_COLUMNS = {"patient_gender", "patient_gender_description"}
ASSETS_DIR = Path(__file__).resolve().parent / "assets"
NO_REFERRAL = "None"  # value of department_referral when the patient was not referred

Source = IO[bytes]

# Colours of the graphs
GENDER_COLORS = {"Female": "#ec4899", "Male": "#3b82f6"}  # pink, blue
OTHER_COLOR = "#9ca3af"  # grey, for "Not Communicated"
DEPARTMENT_COLOR = "#0369a1"  # blue, for the departments


# --- Ingestion and transformation ----------------------------------------------


def check_columns(df: pd.DataFrame, required: set[str], name: str) -> pd.DataFrame:
    """Check that a table contains the expected columns."""
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"{name} is missing the columns: {sorted(missing)}")
    return df


def read_part(source: Source, name: str) -> pd.DataFrame:
    """Read one part of the ER visits (CSV separated by ";")."""
    # utf-8-sig removes the invisible BOM character at the start of the files
    df = pd.read_csv(source, sep=";", encoding="utf-8-sig")
    return check_columns(df, PART_COLUMNS, name)


def load_data(
    part_files: list[Source], mapping_file: Source
) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Ingestion: load any number of ER parts and the gender mapping table.

    The parts are returned in a dictionary {file name: DataFrame}.
    """
    parts = {}
    for file in part_files:
        name = getattr(file, "name", "part")
        if name in parts:
            raise ValueError(f"The file {name} was loaded twice")
        parts[name] = read_part(file, name)
    gender_mapping = check_columns(
        pd.read_excel(mapping_file), MAPPING_COLUMNS, "gender mapping"
    )
    return parts, gender_mapping


def consolidate(
    parts: dict[str, pd.DataFrame], gender_mapping: pd.DataFrame
) -> pd.DataFrame:
    """Transformation: concatenate the parts, then merge the gender mapping table."""
    visits = pd.concat(parts.values(), ignore_index=True)
    df_final = visits.merge(gender_mapping, on="patient_gender", how="left")

    df_final["department_referral"] = df_final["department_referral"].fillna(
        NO_REFERRAL
    )

    if len(df_final) != len(visits):
        raise ValueError(
            "The merge changed the number of lines: "
            "patient_gender must be unique in the mapping table"
        )
    unmapped = df_final.loc[
        df_final["patient_gender_description"].isna(), "patient_gender"
    ].unique()
    if len(unmapped) > 0:
        raise ValueError(
            f"Gender codes missing from the mapping table: {list(unmapped)}"
        )
    return df_final


def quality_checks(
    parts: dict[str, pd.DataFrame], df_final: pd.DataFrame
) -> pd.DataFrame:
    """Return a table of checks proving that the consolidation is correct."""
    same_length = len(df_final) == sum(len(df) for df in parts.values())
    checks = {
        "Check": [
            "Lines after concatenation = sum of the parts",
            "Lines unchanged by the gender merge",
            "Every visit has a gender",
            "Duplicated patient_id",
            "Visits without a satisfaction score",
        ],
        "Result": [
            same_length,
            same_length,
            bool(df_final["patient_gender_description"].notna().all()),
            int(df_final["patient_id"].duplicated().sum()),
            int(df_final["patient_sat_score_on_20"].isna().sum()),
        ],
    }
    return pd.DataFrame(checks).astype({"Result": str})


# --- Macro analysis ------------------------------------------------------------


def compute_shapes(datasets: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Number of lines and columns of each dataset."""
    shapes = {
        "dataset": list(datasets),
        "nb_lines": [df.shape[0] for df in datasets.values()],
        "nb_columns": [df.shape[1] for df in datasets.values()],
    }
    return pd.DataFrame(shapes)


def visits_per_gender(df: pd.DataFrame) -> pd.Series:
    """Number of visits for each gender."""
    return df["patient_gender_description"].value_counts()


def visits_per_department(df: pd.DataFrame) -> pd.Series:
    """Number of visits for each department (visits without referral excluded)."""
    referred = df[df["department_referral"] != NO_REFERRAL]
    return referred["department_referral"].value_counts()


def headline_kpis(df: pd.DataFrame) -> dict[str, float]:
    """The key figures displayed at the top of the analysis page."""
    return {
        "Visits": len(df),
        "Average waiting time": df["patient_waittime"].mean(),
        "Average satisfaction": df["patient_sat_score_on_20"].mean(),
        "Referred to a department": (df["department_referral"] != NO_REFERRAL).mean(),
    }


def answer_business_questions(df: pd.DataFrame) -> dict[str, object]:
    """Return a dictionary {question: answer} for the business questions."""
    by_gender = visits_per_gender(df)
    top3 = visits_per_department(df).head(3)

    return {
        "How many visits were there at the hospital": len(df),
        "How many visits for women": int(by_gender.get("Female", 0)),
        "How many visits for men": int(by_gender.get("Male", 0)),
        "How many visits with gender not communicated": int(
            by_gender.get("Not Communicated", 0)
        ),
        "What are the top 3 departments with the most visits": ", ".join(
            f"{dept} ({n})" for dept, n in top3.items()
        )
        or "No department in the selection",
        "How many visits had no department referral": int(
            (df["department_referral"] == NO_REFERRAL).sum()
        ),
        "What is the average satisfaction of the patients (on 20)": round(
            df["patient_sat_score_on_20"].mean(), 2
        ),
        "How many patients gave a satisfaction score": int(
            df["patient_sat_score_on_20"].notna().sum()
        ),
        "What is the average waiting time of the patients (min)": round(
            df["patient_waittime"].mean(), 2
        ),
    }


def build_insights_table(
    parts: dict[str, pd.DataFrame],
    gender_mapping: pd.DataFrame,
    df_final: pd.DataFrame,
    df_filtered: pd.DataFrame,
) -> pd.DataFrame:
    """Question / Answer table: dataset sizes, then business questions on the filtered data."""
    answers = {
        **{f"How many lines are in {name}": len(df) for name, df in parts.items()},
        "How many lines are in the gender mapping": len(gender_mapping),
        "How many lines are exact duplicates": int(df_final.duplicated().sum()),
        "Visits selected by the filters": f"{len(df_filtered)} of {len(df_final)}",
        **answer_business_questions(df_filtered),
    }
    table = pd.DataFrame(list(answers.items()), columns=["Question", "Answer"])
    # "n/a" when a value cannot be computed (e.g. no satisfaction score left after filtering)
    table["Answer"] = table["Answer"].astype(str).replace("nan", "n/a")
    return table


# --- Charts --------------------------------------------------------------------


def bar_chart(series: pd.Series, title: str, colors: list[str], rot: int = 0) -> Figure:
    """Bar chart of the number of visits."""
    fig, ax = plt.subplots()
    series.plot.bar(ax=ax, title=title, rot=rot, color=colors)
    ax.set_xlabel("")
    ax.set_ylabel("Number of visits")
    return fig


def gender_colors(categories: list[str]) -> list[str]:
    """Pink for women, blue for men, grey for any other gender."""
    return [GENDER_COLORS.get(category, OTHER_COLOR) for category in categories]


def make_graphs(df: pd.DataFrame) -> dict[str, Figure]:
    """Create the graphs of the analysis, keyed by title (empty graphs are skipped)."""
    by_gender = visits_per_gender(df)
    by_department = visits_per_department(df)
    graphs = {}
    if not by_gender.empty:
        graphs["Number of visits per gender"] = bar_chart(
            by_gender,
            "Number of visits per gender",
            gender_colors(list(by_gender.index)),
        )
    if not by_department.empty:
        graphs["Number of visits per department"] = bar_chart(
            by_department,
            "Number of visits per department",
            [DEPARTMENT_COLOR] * len(by_department),
            rot=45,
        )
    return graphs


def interactive_bar_chart(
    series: pd.Series, title: str, colors: list[str], label_angle: int = 0
) -> alt.Chart:
    """Interactive bar chart (tooltip on hover) of the number of visits."""
    data = series.rename("visits").rename_axis("category").reset_index()
    categories = list(data["category"])
    return (
        alt.Chart(data, title=title)
        .mark_bar()
        .encode(
            x=alt.X(
                "category:N",
                title=None,
                sort=categories,
                axis=alt.Axis(labelAngle=-label_angle),
            ),
            y=alt.Y("visits:Q", title="Number of visits"),
            color=alt.Color(
                "category:N",
                scale=alt.Scale(domain=categories, range=colors),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("category:N", title="Category"),
                alt.Tooltip("visits:Q", title="Visits", format=",d"),
            ],
        )
    )


def make_interactive_charts(df: pd.DataFrame) -> dict[str, alt.Chart]:
    """Interactive version of the graphs, displayed in the app (empty graphs are skipped)."""
    by_gender = visits_per_gender(df)
    by_department = visits_per_department(df)
    charts = {}
    if not by_gender.empty:
        charts["Number of visits per gender"] = interactive_bar_chart(
            by_gender,
            "Number of visits per gender",
            gender_colors(list(by_gender.index)),
        )
    if not by_department.empty:
        charts["Number of visits per department"] = interactive_bar_chart(
            by_department,
            "Number of visits per department",
            [DEPARTMENT_COLOR] * len(by_department),
            label_angle=45,
        )
    return charts


# --- Export --------------------------------------------------------------------


def figure_to_png(fig: Figure) -> bytes:
    """Render a figure as PNG bytes."""
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", bbox_inches="tight")
    return buffer.getvalue()


def png_file_name(title: str) -> str:
    """File name of a graph, built from its title."""
    return re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_") + ".png"


def to_excel_bytes(df: pd.DataFrame, sheet_name: str) -> bytes:
    """A table as Excel bytes."""
    buffer = io.BytesIO()
    df.to_excel(buffer, sheet_name=sheet_name, index=False, engine="openpyxl")
    return buffer.getvalue()


def report_to_excel_bytes(
    df_shapes: pd.DataFrame,
    df_filtered: pd.DataFrame,
    df_insights: pd.DataFrame,
    graphs: dict[str, Figure],
) -> bytes:
    """The analysis report as Excel bytes: one sheet per question, plus a sheet of graphs."""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_shapes.to_excel(writer, sheet_name="technical_q1_shapes", index=False)
        pd.DataFrame({"column": df_filtered.columns}).to_excel(
            writer, sheet_name="technical_q2_columns", index=False
        )
        df_filtered.head(5).to_excel(
            writer, sheet_name="technical_q3_head", index=False
        )
        df_filtered.tail(5).to_excel(
            writer, sheet_name="technical_q4_tail", index=False
        )
        df_filtered.describe(include="all").to_excel(
            writer, sheet_name="technical_q5_describe"
        )
        df_insights.to_excel(writer, sheet_name="business_questions", index=False)

        sheet = writer.book.create_sheet("graphs")
        for i, fig in enumerate(graphs.values()):
            sheet.add_image(Image(io.BytesIO(figure_to_png(fig))), f"A{1 + 25 * i}")
    return buffer.getvalue()


def graphs_to_zip_bytes(graphs: dict[str, Figure]) -> bytes:
    """All the graphs as PNG files in a zip archive."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for title, fig in graphs.items():
            archive.writestr(png_file_name(title), figure_to_png(fig))
    return buffer.getvalue()


# --- User interface ------------------------------------------------------------


@st.cache_data(show_spinner=False)
def read_css(path: Path) -> str:
    """Read the CSS file (cached: no disk access on every rerun)."""
    return path.read_text(encoding="utf-8") if path.exists() else ""


def load_style() -> None:
    """Inject the custom CSS of the app."""
    css = read_css(ASSETS_DIR / "style.css")
    if css:
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def display_header() -> None:
    """Centered title, then subtitle, description and authors aligned on the left."""
    st.title("MetroCare - Emergency Room Analysis")
    st.markdown(
        """
        <div class="app-description">
            <p class="app-subtitle">Ingestion → Transformation → Analysis → Export</p>
            <p class="app-text">
                MetroCare turns the raw emergency room files into insights.
                Load the ER parts and the gender mapping, and the app consolidates
                them, answers the business questions (visits per gender and
                department, satisfaction, waiting time), draws interactive graphs
                and lets you filter the visits and export the results.
            </p>
            <p class="app-author">
                Group 1: Constance Bartouilh de Taillac · Kirishana Kiritharan ·
                Ioanna Mouchlidi
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()


def sidebar_header() -> None:
    """Sidebar: hospital logo and name."""
    with st.sidebar:
        logo_column, name_column = st.columns([1, 3], vertical_alignment="center")
        logo_column.image(str(ASSETS_DIR / "logo.svg"), width=48)
        name_column.markdown("**MetroCare**  \nEmergency Room")
        st.divider()


def choose_inputs() -> tuple[list[Source], Source]:
    """Sidebar: the user loads the files here, whatever the number of parts."""
    st.sidebar.header("📁 Data files")
    part_files = st.sidebar.file_uploader(
        "ER parts (CSV): load as many as you have",
        type="csv",
        accept_multiple_files=True,
    )
    mapping_file = st.sidebar.file_uploader("Gender mapping (Excel)", type="xlsx")
    if not part_files or not mapping_file:
        st.info("Load the ER parts and the gender mapping in the sidebar to start.")
        st.stop()
    return part_files, mapping_file


def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Sidebar: filter the visits. The analysis and the export use the filtered data."""
    st.sidebar.header("🔎 Filters")
    genders = sorted(df["patient_gender_description"].unique())
    departments = sorted(df["department_referral"].unique())
    years = sorted(df["date_year_admission"].unique())
    selected_genders = st.sidebar.multiselect("Gender", genders, default=genders)
    selected_departments = st.sidebar.multiselect(
        "Department referral", departments, default=departments
    )
    selected_years = st.sidebar.multiselect("Year of admission", years, default=years)

    mask = (
        df["patient_gender_description"].isin(selected_genders)
        & df["department_referral"].isin(selected_departments)
        & df["date_year_admission"].isin(selected_years)
    )
    filtered = df[mask]
    st.sidebar.caption(f"{len(filtered):,} of {len(df):,} visits selected")
    return filtered


def main() -> None:
    """Run the pipeline and display the four tabs."""
    st.set_page_config(
        page_title="MetroCare - Emergency Room Analysis",
        page_icon="🏥",
        layout="wide",
    )
    load_style()
    display_header()

    sidebar_header()
    try:
        parts, gender_mapping = load_data(*choose_inputs())
        df_final = consolidate(parts, gender_mapping)
    except ValueError as error:
        st.error(f"Could not run the pipeline: {error}")
        st.stop()

    datasets = {**parts, "gender mapping": gender_mapping}
    df_filtered = apply_filters(df_final)
    if df_filtered.empty:
        st.warning("No visit matches the filters: widen the selection.")
        st.stop()

    df_shapes = compute_shapes(
        {**datasets, "final dataset": df_final, "filtered dataset": df_filtered}
    )
    df_insights = build_insights_table(parts, gender_mapping, df_final, df_filtered)

    tab_ingest, tab_transform, tab_analysis, tab_export = st.tabs(
        ["📥 1. Ingestion", "🔄 2. Transformation", "📊 3. Analysis", "📤 4. Export"]
    )

    with tab_ingest:
        st.subheader("🗂️ Raw files")
        st.dataframe(df_shapes.iloc[: len(datasets)], hide_index=True)
        for name, df in datasets.items():
            with st.expander(f"{name} ({df.shape[0]} lines)"):
                st.dataframe(df.head(20))

    with tab_transform:
        st.subheader("🧩 Consolidation")
        st.markdown(
            f"1. Concatenate the {len(parts)} ER parts\n"
            "2. Left-merge the gender mapping on `patient_gender`\n"
            '3. Replace the missing department by "None" (= no referral)'
        )
        st.dataframe(quality_checks(parts, df_final), hide_index=True)
        st.write(
            f"Final dataset: {df_final.shape[0]} lines, {df_final.shape[1]} columns"
        )
        st.dataframe(df_final.head(50))
        st.subheader("📈 Summary statistics")
        st.dataframe(df_final.describe())
        st.dataframe(df_final.describe(include="all").astype(str))

    with tab_analysis:
        kpis = headline_kpis(df_filtered)
        cols = st.columns(len(kpis))
        cols[0].metric("Visits", f"{kpis['Visits']:,}", border=True)
        cols[1].metric(
            "Average waiting time",
            f"{kpis['Average waiting time']:.1f} min",
            border=True,
        )
        cols[2].metric(
            "Average satisfaction",
            f"{kpis['Average satisfaction']:.1f} / 20",
            border=True,
        )
        cols[3].metric(
            "Referred to a department",
            f"{kpis['Referred to a department']:.1%}",
            border=True,
        )

        st.subheader("💼 Business questions")
        st.dataframe(df_insights, hide_index=True, width="stretch")

        st.subheader("📉 Graphs")
        left, right = st.columns(2)
        for i, chart in enumerate(make_interactive_charts(df_filtered).values()):
            (left if i % 2 == 0 else right).altair_chart(chart, width="stretch")

    with tab_export:
        st.subheader("⬇️ Download the insights")
        st.caption(
            f"The report and the graphs use the {len(df_filtered):,} filtered visits."
        )
        graphs = make_graphs(df_filtered)
        st.download_button(
            "Analysis report (Excel)",
            report_to_excel_bytes(df_shapes, df_filtered, df_insights, graphs),
            file_name="metrocare_analysis.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        st.download_button(
            "Filtered dataset (Excel)",
            to_excel_bytes(df_filtered, "metrocare_final"),
            file_name="metrocare_final.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        st.download_button(
            "Graphs (PNG, zip)",
            graphs_to_zip_bytes(graphs),
            file_name="metrocare_graphs.zip",
            mime="application/zip",
        )
    plt.close("all")


main()
