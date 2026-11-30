"""The specification for triage scoring. Remove the `pytestmark` line when you start."""

import pytest

from forge.agents.triage import TaskSpec
from forge.evals.datasets import Gold
from forge.evals.triage_score import score

pytestmark = pytest.mark.skip(reason="Day 2: remove this line when you start on scoring")


def spec(type="bug", difficulty="easy", files=("a.py",)) -> TaskSpec:
    return TaskSpec(
        reasoning="r",
        summary="s",
        type=type,
        difficulty=difficulty,
        likely_files=list(files),
        acceptance_criteria=["c"],
    )


def gold(type="bug", difficulty="easy", files=("a.py",)) -> Gold:
    return Gold(type=type, difficulty=difficulty, files=list(files))


def test_perfect_prediction():
    s = score(spec(), gold())
    assert s.type_correct and s.difficulty_correct and s.difficulty_within_one
    assert (s.files_precision, s.files_recall, s.files_f1) == (1.0, 1.0, 1.0)


def test_wrong_type():
    assert score(spec(type="feature"), gold(type="bug")).type_correct is False


@pytest.mark.parametrize(
    ("pred", "true", "within_one"),
    [("easy", "medium", True), ("hard", "medium", True), ("easy", "hard", False)],
)
def test_difficulty_within_one(pred, true, within_one):
    s = score(spec(difficulty=pred), gold(difficulty=true))
    assert s.difficulty_correct is False
    assert s.difficulty_within_one is within_one


def test_file_overlap():
    s = score(spec(files=["a.py", "b.py", "c.py"]), gold(files=["a.py", "d.py"]))
    assert s.files_precision == pytest.approx(1 / 3)
    assert s.files_recall == pytest.approx(1 / 2)
    assert s.files_f1 == pytest.approx(0.4)


def test_paths_are_normalised_before_comparing():
    s = score(spec(files=["./a.py", " a.py", "b.py "]), gold(files=["a.py", "b.py"]))
    assert (s.files_precision, s.files_recall) == (1.0, 1.0)


def test_no_predicted_files_scores_zero():
    s = score(spec(files=[]), gold(files=["a.py"]))
    assert (s.files_precision, s.files_recall, s.files_f1) == (0.0, 0.0, 0.0)


def test_both_empty_is_perfect():
    s = score(spec(files=[]), gold(files=[]))
    assert (s.files_precision, s.files_recall, s.files_f1) == (1.0, 1.0, 1.0)
