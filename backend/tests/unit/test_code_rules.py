"""Rule C: bad code turns the check red (examples C1 to C7).

C1 to C5 give ruff a small piece of bad code through stdin, so the real pyproject.toml is tested
and no bad file is ever written. C6 and C7 are our own rule, because ruff has no rule that asks
for a reason: every suppression needs "# why: <text>" on the same line.
"""

import io
import json
import re
import subprocess
import sys
import tokenize
from dataclasses import dataclass
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2]

DOMAIN_FILE = "app/domain/x.py"
OTHER_FILE = "app/api/x.py"


@dataclass(frozen=True)
class Finding:
    code: str
    message: str


def run_ruff(source: str, filename: str) -> list[Finding]:
    """Check `source` as if it lived in `filename`, with backend/ as the working folder."""
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--output-format",
            "json",
            "--stdin-filename",
            filename,
            "-",
        ],
        input=source,
        capture_output=True,
        text=True,
        cwd=BACKEND,
        check=False,
    )
    # Exit code 0 = clean, 1 = findings. Anything else means ruff itself failed.
    assert result.returncode in (0, 1), result.stderr
    return [
        Finding(item["code"], item["message"]) for item in json.loads(result.stdout)
    ]


def codes(findings: list[Finding]) -> set[str]:
    return {finding.code for finding in findings}


# --- C1 and C2: the domain folder is pure -------------------------------------------------------

WEB = "Web code belongs in app/api/"
DATABASE = "Database code belongs in app/db/"
MQTT = "MQTT code belongs in app/mqtt/"
CLOCK = "pass `now` in as an argument"

ONLY_TID251 = {"TID251"}
# utcnow() is also flagged by one of ruff's own default rules, DTZ003.
TID251_AND_DTZ003 = {"TID251", "DTZ003"}

BANNED_IN_DOMAIN = [
    pytest.param(
        "import fastapi\n\nAPP = fastapi.FastAPI\n", WEB, ONLY_TID251, id="fastapi"
    ),
    pytest.param(
        "from starlette.requests import Request\n\nR = Request\n",
        WEB,
        ONLY_TID251,
        id="starlette",
    ),
    pytest.param(
        "import sqlalchemy\n\nE = sqlalchemy.create_engine\n",
        DATABASE,
        ONLY_TID251,
        id="sqlalchemy",
    ),
    pytest.param(
        "import paho.mqtt.client as mqtt\n\nC = mqtt.Client\n",
        MQTT,
        ONLY_TID251,
        id="paho",
    ),
    pytest.param(
        "import time\n\nNOW = time.time()\n", CLOCK, ONLY_TID251, id="time.time"
    ),
    pytest.param(
        "import time\n\nNOW = time.monotonic()\n",
        CLOCK,
        ONLY_TID251,
        id="time.monotonic",
    ),
    pytest.param(
        "from datetime import datetime\n\nNOW = datetime.now()\n",
        CLOCK,
        ONLY_TID251,
        id="datetime.now",
    ),
    pytest.param(
        "import datetime\n\nNOW = datetime.datetime.now()\n",
        CLOCK,
        ONLY_TID251,
        id="datetime.datetime.now",
    ),
    pytest.param(
        "from datetime import datetime\n\nNOW = datetime.utcnow()\n",
        CLOCK,
        TID251_AND_DTZ003,
        id="datetime.utcnow",
    ),
    pytest.param(
        "from datetime import date\n\nTODAY = date.today()\n",
        CLOCK,
        ONLY_TID251,
        id="date.today",
    ),
]


@pytest.mark.parametrize(("source", "message", "expected"), BANNED_IN_DOMAIN)
def test_c1_domain_may_not_import_web_db_mqtt_or_read_the_clock(
    source: str, message: str, expected: set[str]
) -> None:
    findings = run_ruff(source, DOMAIN_FILE)

    assert codes(findings) == expected
    banned = [finding for finding in findings if finding.code == "TID251"]
    assert all(message in finding.message for finding in banned)


@pytest.mark.parametrize(("source", "message", "expected"), BANNED_IN_DOMAIN)
def test_c2_the_same_code_in_another_folder_is_not_banned(
    source: str, message: str, expected: set[str]
) -> None:
    assert "TID251" not in codes(run_ruff(source, OTHER_FILE))


# --- C3 to C5: no workarounds -------------------------------------------------------------------

BARE_EXCEPT = """\
def f() -> int:
    try:
        return int("x")
    except:
        return 0
"""

HIDING_EXCEPT = """\
def f() -> int:
    try:
        return int("x")
    except Exception:
        return 0
"""

PASSING_EXCEPT = """\
def f() -> None:
    try:
        int("x")
    except ValueError:
        pass
"""

BARE_TYPE_IGNORE = 'X: int = "a"  # type: ignore\n'

BARE_NOQA = "import os  # noqa\n"

ANY_TYPE = """\
from typing import Any


def f(x: Any) -> Any:
    return x
"""

WORKAROUNDS = [
    pytest.param(BARE_EXCEPT, "E722", id="C3 bare except"),
    pytest.param(HIDING_EXCEPT, "BLE001", id="C3 except Exception hides the error"),
    pytest.param(PASSING_EXCEPT, "S110", id="C3 except ValueError: pass"),
    pytest.param(BARE_TYPE_IGNORE, "PGH003", id="C4 type ignore without a rule code"),
    pytest.param(BARE_NOQA, "PGH004", id="C4 noqa without a rule code"),
    pytest.param(ANY_TYPE, "ANN401", id="C5 Any in an argument or return value"),
]


@pytest.mark.parametrize(("source", "expected"), WORKAROUNDS)
def test_c3_to_c5_workarounds_are_caught(source: str, expected: str) -> None:
    assert codes(run_ruff(source, OTHER_FILE)) == {expected}


# --- C6 and C7: a suppression needs a reason on the same line -----------------------------------

# Capitals and spacing do not matter: ruff and Pyright accept several spellings of these comments.
SUPPRESSION = re.compile(r"noqa|type:\s*ignore|pyright:|ruff:", re.IGNORECASE)
REASON = "# why: "


def suppressions_without_reason(source: str) -> list[int]:
    """Line numbers of comments that suppress a check but give no "# why: <text>"."""
    lines: list[int] = []
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type != tokenize.COMMENT:
            continue
        if not SUPPRESSION.search(token.string):
            continue
        _, _, reason = token.string.partition(REASON)
        if not reason.strip():
            lines.append(token.start[0])
    return lines


def test_c6_suppression_without_reason_is_found_with_its_line() -> None:
    source = "a = 1\nb = 2  # noqa: F841\nc = 3  # type: ignore[assignment]\nd = 4  # noqa: F841  # why:\n"

    assert suppressions_without_reason(source) == [2, 3, 4]


def test_c6_other_spellings_that_ruff_and_pyright_accept_are_found_too() -> None:
    source = (
        "a = 1  # NOQA: F841\n"
        "b = 2  # type:ignore[assignment]\n"
        "c = 3  # Type: Ignore\n"
        "d = 4  # PYRIGHT: ignore\n"
        "e = 5  # Ruff: noqa\n"
    )

    assert suppressions_without_reason(source) == [1, 2, 3, 4, 5]


def test_c6_words_inside_strings_do_not_count() -> None:
    assert suppressions_without_reason('TEXT = "# noqa and # type: ignore"\n') == []


def test_c7_suppression_with_a_reason_is_accepted_by_our_test_and_by_ruff() -> None:
    source = """\
def f() -> int:
    try:
        return int("x")
    except Exception:  # noqa: BLE001  # why: the last guard before the thread ends
        return 0
"""

    assert suppressions_without_reason(source) == []
    assert codes(run_ruff(source, OTHER_FILE)) == set()


def test_c6_every_python_file_in_backend_has_a_reason_for_each_suppression() -> None:
    problems: list[str] = []
    for path in sorted(BACKEND.rglob("*.py")):
        if ".venv" in path.relative_to(BACKEND).parts:
            continue
        for line in suppressions_without_reason(path.read_text(encoding="utf-8")):
            problems.append(f"{path.relative_to(BACKEND).as_posix()}:{line}")

    assert problems == [], "suppression without '# why: <reason>' at: " + ", ".join(
        problems
    )


# --- U3: only app/db/session.py commits ---------------------------------------------------------

THE_ONE_THAT_COMMITS = "app/db/session.py"


def commit_calls(source: str, names: tuple[str, ...] = ("commit",)) -> list[int]:
    """Line numbers of `.commit(` calls; the words inside a string or comment do not count."""
    words = [
        token
        for token in tokenize.generate_tokens(io.StringIO(source).readline)
        if token.type in (tokenize.NAME, tokenize.OP)
    ]
    return [
        name.start[0]
        for dot, name, bracket in zip(words, words[1:], words[2:], strict=False)
        if dot.string == "." and name.string in names and bracket.string == "("
    ]


def test_u3_a_commit_call_is_found_with_its_line() -> None:
    source = 'db.commit()\nTEXT = "db.commit()"  # db.commit()\n(db\n .commit())\n'

    assert commit_calls(source) == [1, 4]


def test_u3_begin_is_found_too_because_it_commits_at_the_end() -> None:
    source = "with engine.begin() as db:\n    db.beginning()\nx.begin_transaction()\n"

    assert commit_calls(source, ("commit", "begin")) == [1]


def test_u3_no_python_file_but_session_py_commits() -> None:
    problems: list[str] = []
    for path in sorted(BACKEND.rglob("*.py")):
        name = path.relative_to(BACKEND).as_posix()
        if name.startswith(".venv/") or name == THE_ONE_THAT_COMMITS:
            continue
        # The tests prepare rows with .begin(); the program and the tools may not.
        names = ("commit",) if name.startswith("tests/") else ("commit", "begin")
        for line in commit_calls(path.read_text(encoding="utf-8"), names):
            problems.append(f"{name}:{line}")

    assert problems == [], "write through unit_of_work, not .commit(): " + ", ".join(
        problems
    )


# --- The 100 % of app/domain/ cannot be switched off (SPEC m1-03, section 4.5) ------------------


def lines_hidden_from_coverage(source: str) -> list[int]:
    """Line numbers with a comment that tells coverage to look away."""
    pattern = re.compile(r"#\s*pragma\b.*\bno\s*(cover|branch)", re.IGNORECASE)
    lines = enumerate(source.splitlines(), start=1)
    return [number for number, line in lines if pattern.search(line)]


def test_a_line_hidden_from_coverage_is_found() -> None:
    source = "a = 1  # pragma: no cover\nb = 2\nif a:  #PRAGMA NO BRANCH\n    b = 3\n"

    assert lines_hidden_from_coverage(source) == [1, 3]


def test_no_line_of_the_domain_is_hidden_from_coverage() -> None:
    files = sorted((BACKEND / "app" / "domain").rglob("*.py"))
    problems = [
        f"{path.name}:{line}"
        for path in files
        for line in lines_hidden_from_coverage(path.read_text(encoding="utf-8"))
    ]

    assert files
    assert problems == [], "write a story that runs this line: " + ", ".join(problems)
