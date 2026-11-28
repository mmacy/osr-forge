"""The CI workflow's path filters agree with each other and with the site's own exclusions.

The workflow carries the unpublished-docs list twice: as `paths-ignore`, which skips the whole workflow
when a change touches nothing else, and inside the `changes` job, which must not count those files as
code. A file in one list and not the other would either run CI it should skip or skip a test job it
should run, so these tests pin the two copies together and pin the design-document entries to the
`exclude_docs` list in `mkdocs.yml`.
"""

import re
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
CI = REPO / ".github" / "workflows" / "ci.yml"


def _workflow() -> dict:
    return yaml.safe_load(CI.read_text(encoding="utf-8"))


def _triggers() -> dict:
    workflow = _workflow()
    # PyYAML reads the bare key `on` as the boolean True.
    return workflow["on"] if "on" in workflow else workflow[True]


def _classify_script() -> str:
    steps = _workflow()["jobs"]["changes"]["steps"]
    return next(step["run"] for step in steps if step.get("id") == "classify")


def _script_list(name: str) -> list[str]:
    match = re.search(rf"^{name}=\((.*?)^\)", _classify_script(), re.MULTILINE | re.DOTALL)
    assert match, f"the classify step defines no {name} list"
    return re.findall(r"'([^']*)'", match.group(1))


def test_push_and_pull_request_ignore_the_same_paths():
    triggers = _triggers()
    assert triggers["push"]["paths-ignore"] == triggers["pull_request"]["paths-ignore"]


def test_the_changes_job_repeats_the_ignored_paths():
    assert _script_list("UNPUBLISHED") == _triggers()["pull_request"]["paths-ignore"]


def test_the_ignored_design_documents_are_the_ones_the_site_excludes():
    excluded = yaml.safe_load((REPO / "mkdocs.yml").read_text(encoding="utf-8"))["exclude_docs"].split()
    ignored = [pattern for pattern in _triggers()["pull_request"]["paths-ignore"] if pattern.startswith("docs/")]
    assert ignored == [f"docs/**/{pattern}" for pattern in excluded]


def test_every_job_but_the_docs_build_waits_for_the_classification():
    jobs = _workflow()["jobs"]
    for name, job in jobs.items():
        if name in {"changes", "docs", "deploy-docs"}:
            continue
        assert job["needs"] == "changes", name
        assert job["if"] == "${{ !cancelled() && needs.changes.outputs.code != 'false' }}", name
