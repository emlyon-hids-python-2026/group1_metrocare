"""MetroCare - Emergency room analysis (script with functions).

Each step of the pipeline is a function and 'main()' calls them in order.

Run it from the project root:
    uv run scripts/Metrocare_functions.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from openpyxl.drawing.image import Image

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "outputs"
CONSOLIDATED_DIR = OUTPUT_DIR / "consolidated"
ANALYSIS_DIR = OUTPUT_DIR / "analysis"
GRAPHS_DIR = OUTPUT_DIR / "graphs"
LONG_WAIT_MINUTES = 45  # a wait above this threshold counts as a long wait

# --- Objective 1: consolidation ----------------------------------------------


def load_data(data_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load the two parts of the ER visits and the gender mapping table."""
    part1 = pd.read_csv(
        data_dir / "HospitalER-Part1.csv", sep=";", encoding="utf-8-sig"
    )
    part2 = pd.read_csv(
        data_dir / "HospitalER-Part2.csv", sep=";", encoding="utf-8-sig"
    )
    gender_mapping = pd.read_excel(data_dir / "Mapping_Table_Hospital.xlsx")
    return part1, part2, gender_mapping


def consolidate(
    part1: pd.DataFrame, part2: pd.DataFrame, gender_mapping: pd.DataFrame
) -> pd.DataFrame:
    """Concatenate the two parts, then merge them with the gender mapping table."""
    visits = pd.concat([part1, part2], ignore_index=True)
    df_final = visits.merge(gender_mapping, on="patient_gender", how="left")

    df_final["department_referral"] = df_final["department_referral"].fillna("None")

    assert len(df_final) == len(visits), "The merge changed the number of lines"
    assert df_final["patient_gender_description"].notna().all(), (
        "Some gender codes are not in the mapping table"
    )
    return df_final


# --- Objective 2: questions ----------------------------------------------------


def compute_shapes(datasets: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Technical Q1: number of lines and columns of each dataset."""
    return pd.DataFrame(
        {
            "dataset": list(datasets),
            "nb_lines": [df.shape[0] for df in datasets.values()],
            "nb_columns": [df.shape[1] for df in datasets.values()],
        }
    )


def visits_per_gender(df: pd.DataFrame) -> pd.Series:
    """Number of visits for each gender."""
    return df["patient_gender_description"].value_counts()


def visits_per_department(df: pd.DataFrame) -> pd.Series:
    """Number of visits for each department (visits without referral excluded)."""
    referred = df[df["department_referral"] != "None"]
    return referred["department_referral"].value_counts()


def answer_business_questions(df: pd.DataFrame) -> dict[str, object]:
    """Business Q1 to Q5: return a dictionary {question: answer}."""
    by_gender = visits_per_gender(df)
    top3 = visits_per_department(df).head(3)

    return {
        "How many visits were there at the hospital": len(df),
        "How many visits for women": int(by_gender["Female"]),
        "How many visits for men": int(by_gender["Male"]),
        "How many visits with gender not communicated": int(
            by_gender["Not Communicated"]
        ),
        "What are the top 3 departments with the most visits": ", ".join(
            f"{dept} ({n})" for dept, n in top3.items()
        ),
        "How many visits had no department referral": int(
            (df["department_referral"] == "None").sum()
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


def answer_focus_questions(df: pd.DataFrame) -> dict[str, object]:
    """Focused subset: visits with a long wait, and how reliable the satisfaction score is."""
    long_wait = df["patient_waittime"] > LONG_WAIT_MINUTES
    long_visits = df[long_wait]
    wait_per_department = df.groupby("department_referral")["patient_waittime"].mean()
    visits_per_hour = pd.to_datetime(df["date"], format="%d/%m/%Y %H:%M").dt.hour
    visits_per_hour = visits_per_hour.value_counts()

    return {
        "Share of visits waiting more than 30 min (%)": round(
            (df["patient_waittime"] > 30).mean() * 100, 1
        ),
        f"How many visits waited more than {LONG_WAIT_MINUTES} min": int(
            long_wait.sum()
        ),
        f"Share of visits waiting more than {LONG_WAIT_MINUTES} min (%)": round(
            long_wait.mean() * 100, 1
        ),
        "Share of long waits without department referral (%)": round(
            (long_visits["department_referral"] == "None").mean() * 100, 1
        ),
        "Average satisfaction of long waits (on 20)": round(
            long_visits["patient_sat_score_on_20"].mean(), 2
        ),
        "Average satisfaction of short waits (on 20)": round(
            df.loc[~long_wait, "patient_sat_score_on_20"].mean(), 2
        ),
        "How many long waits gave a satisfaction score": int(
            long_visits["patient_sat_score_on_20"].notna().sum()
        ),
        "Share of visits without a satisfaction score (%)": round(
            df["patient_sat_score_on_20"].isna().mean() * 100, 1
        ),
        "Average waiting time per department (min), lowest to highest": (
            f"{wait_per_department.min():.1f} to {wait_per_department.max():.1f}"
        ),
        "Visits per hour of the day, lowest to highest": (
            f"{visits_per_hour.min()} to {visits_per_hour.max()}"
        ),
    }


# --- Objective 3: graphs -------------------------------------------------------


def save_bar_chart(series: pd.Series, title: str, path: Path, rot: int = 0) -> Path:
    """Save a bar chart of `series` as a PNG file (`rot` = angle of the labels)."""
    fig, ax = plt.subplots()
    series.plot.bar(ax=ax, title=title, rot=rot)
    ax.set_xlabel("")
    ax.set_ylabel("Number of visits")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def make_graphs(df: pd.DataFrame, output_dir: Path) -> list[Path]:
    """Create the 2 graphs of Objective 3 and return their paths."""
    return [
        save_bar_chart(
            visits_per_gender(df),
            "Number of visits per gender",
            output_dir / "visits_per_gender.png",
        ),
        save_bar_chart(
            visits_per_department(df),
            "Number of visits per department",
            output_dir / "visits_per_department.png",
            rot=45,
        ),
    ]


# --- Objective 4: export -------------------------------------------------------


def export_analysis(
    path: Path,
    df_final: pd.DataFrame,
    df_shapes: pd.DataFrame,
    df_analysis: pd.DataFrame,
    graphs: list[Path],
) -> None:
    """Export the tables and the graphs into one Excel file, one sheet each."""
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df_shapes.to_excel(writer, sheet_name="technical_q1_shapes", index=False)
        pd.DataFrame({"column": df_final.columns}).to_excel(
            writer, sheet_name="technical_q2_columns", index=False
        )
        df_final.head(5).to_excel(writer, sheet_name="technical_q3_head", index=False)
        df_final.tail(5).to_excel(writer, sheet_name="technical_q4_tail", index=False)
        df_final.describe(include="all").to_excel(
            writer, sheet_name="technical_q5_describe"
        )
        df_analysis.to_excel(writer, sheet_name="business_questions", index=False)

        sheet = writer.book.create_sheet("graphs")
        for i, graph in enumerate(graphs):
            sheet.add_image(Image(graph), f"A{1 + 25 * i}")


# --- Pipeline ------------------------------------------------------------------


def main() -> None:
    """Run the whole pipeline: load, consolidate, analyse, export."""
    for folder in (CONSOLIDATED_DIR, ANALYSIS_DIR, GRAPHS_DIR):
        folder.mkdir(parents=True, exist_ok=True)

    # Objective 1
    part1, part2, gender_mapping = load_data(DATA_DIR)
    df_final = consolidate(part1, part2, gender_mapping)
    df_final.to_excel(CONSOLIDATED_DIR / "metrocare_final.xlsx", index=False)

    # Objective 2
    df_shapes = compute_shapes(
        {
            "HospitalER-Part1.csv": part1,
            "HospitalER-Part2.csv": part2,
            "Mapping_Table_Hospital.xlsx": gender_mapping,
            "final dataset": df_final,
        }
    )
    dict_analysis = {
        "How many lines are exact duplicates": int(df_final.duplicated().sum()),
        **answer_business_questions(df_final),
        **answer_focus_questions(df_final),
    }
    df_analysis = pd.DataFrame(
        list(dict_analysis.items()), columns=["Question", "Answer"]
    )

    # Objectives 3 and 4
    graphs = make_graphs(df_final, GRAPHS_DIR)
    export_analysis(
        ANALYSIS_DIR / "metrocare_analysis.xlsx",
        df_final,
        df_shapes,
        df_analysis,
        graphs,
    )

    print(df_shapes.to_string(index=False))
    print()
    print(df_analysis.to_string(index=False))
    print(f"\nAnalysis exported to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
