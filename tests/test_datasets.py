"""Checks on the eval data itself. These run from day one: a typo in a gold label would
silently make every score wrong, so the dataset gets tests like any other code."""

from typing import get_args

from forge.agents.triage import Difficulty, IssueType
from forge.evals.datasets import load_repo_files, load_triage_examples


def test_triage_dataset_is_well_formed():
    examples = load_triage_examples()
    repo_files = set(load_repo_files())

    assert len(examples) == 20
    assert len({issue.id for issue, _ in examples}) == 20, "ids must be unique"
    for issue, gold in examples:
        assert issue.title and issue.body, issue.id
        assert gold.type in get_args(IssueType), issue.id
        assert gold.difficulty in get_args(Difficulty), issue.id
        assert gold.files, f"{issue.id}: every issue changes at least one file"
        unknown = set(gold.files) - repo_files
        assert not unknown, f"{issue.id}: gold files not in repo_files.txt: {unknown}"


def test_dataset_covers_every_label():
    golds = [gold for _, gold in load_triage_examples()]
    assert {g.type for g in golds} == set(get_args(IssueType))
    assert {g.difficulty for g in golds} == set(get_args(Difficulty))
