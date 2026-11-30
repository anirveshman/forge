# Triage labelling guidelines

The gold labels in `issues.jsonl` follow these rules. Your prompt should teach the model the same
rules: a model cannot match labels whose rules it was never told. If you disagree with a rule,
change the rule, relabel every affected issue, and only then run the sweep.

Review every label before your first sweep and change any you disagree with. Do it before you see
model output: once you have seen what a model answered, you are biased toward its answer (this is
a form of leakage, lesson section 6).

## type (exactly one)

| Label | Use when | Not when |
| --- | --- | --- |
| bug | Existing behaviour is wrong: a crash, a wrong result, a leak | The behaviour was never promised: that is a feature |
| feature | New behaviour or a new option | Only the structure of the code changes |
| refactor | Same behaviour, better code | Any behaviour change is involved |
| docs | Only documentation or ADRs change | Code changes too: label the code change |
| tests | Only tests change (missing coverage, a flaky test) | The tests expose a bug that needs fixing: bug |
| chore | Build, CI, tooling, editor or repo configuration | It changes how Forge itself behaves |

## difficulty

- **easy**: one file, a small local change, the fix is obvious from the issue.
- **medium**: a few files, or new logic that needs its own tests, or a little investigation.
- **hard**: a design change across several modules, or the right approach is unclear.

## files

The files that must change to close the issue, chosen from `repo_files.txt` (the repo as it was
when these issues were written). Source files only: do not list test files, unless the issue
type is `tests`. Do not list files that would only be read for context. New files that do not
exist yet are not listed.
