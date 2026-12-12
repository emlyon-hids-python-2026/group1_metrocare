"""Unit tests of the analysis pipeline, on a small hand-made dataset.

Run them from the project root:

    uv run pytest
"""

import Metrocare_functions as mf
import pandas as pd
import pytest


def make_part(ids: list[str], genders: list[str], waits: list[int]) -> pd.DataFrame:
    """A small ER part with the columns the pipeline uses."""
    n = len(ids)
    return pd.DataFrame(
        {
            "date": ["01/01/2020 10:00"] * n,
            "patient_id": ids,
            "patient_gender": genders,
            "patient_sat_score_on_20": [10.0, *[None] * (n - 1)][:n],
            "patient_waittime": waits,
            "department_referral": ["Cardiology", *[None] * (n - 1)][:n],
        }
    )


@pytest.fixture
def mapping() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "patient_gender": ["F", "M", "NC"],
            "patient_gender_description": ["Female", "Male", "Not Communicated"],
        }
    )


def test_consolidate_keeps_every_line(mapping):
    part1 = make_part(["a", "b"], ["F", "M"], [10, 50])
    part2 = make_part(["c"], ["NC"], [30])
    df = mf.consolidate(part1, part2, mapping)
    assert len(df) == 3
    assert df["patient_gender_description"].tolist() == [
        "Female",
        "Male",
        "Not Communicated",
    ]


def test_consolidate_fills_missing_department_with_none(mapping):
    df = mf.consolidate(
        make_part(["a", "b"], ["F", "M"], [10, 50]), make_part([], [], []), mapping
    )
    assert df["department_referral"].tolist() == ["Cardiology", "None"]


def test_consolidate_fails_on_unknown_gender(mapping):
    part1 = make_part(["a"], ["X"], [10])
    with pytest.raises(AssertionError):
        mf.consolidate(part1, make_part([], [], []), mapping)


def test_business_answers(mapping):
    df = mf.consolidate(
        make_part(["a", "b", "c"], ["F", "M", "NC"], [10, 20, 60]),
        make_part([], [], []),
        mapping,
    )
    answers = mf.answer_business_questions(df)
    assert answers["How many visits were there at the hospital"] == 3
    assert answers["How many visits for women"] == 1
    assert answers["How many visits had no department referral"] == 2
    assert answers["What is the average waiting time of the patients (min)"] == 30
