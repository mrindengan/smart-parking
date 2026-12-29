"""Play a story of one bay and see the sign after every line. From backend/:

uv run python -m tools.bay_story "07:00 empty" "08:00 car"

The words are listed in SPEC m1-03, section 4.4. No database and no sensor needed.
"""

import sys

from app.domain.state_machine import State, decide
from tests.fixtures.stories import StoryError, show, tell

COLOURS: dict[State, str] = {
    "free": "green",
    "reserved_empty": "amber",
    "occupied_verified": "red",
    "occupied_unverified": 'red, "whose car?"',
    "wrong_bay": "red, wrong bay",
    "unknown": "blue",
}


def play(lines: list[str]) -> None:
    moments = tell(lines)
    width = max(len(moment.line) for moment in moments)
    for moment in moments:
        decision = decide(moment.facts, moment.now)
        colour = COLOURS[decision.state]
        print(f"{moment.line:{width}}   {colour:17}   {show(decision)}")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        raise SystemExit(__doc__)
    try:
        play(sys.argv[1:])
    except StoryError as problem:
        raise SystemExit(str(problem)) from None
