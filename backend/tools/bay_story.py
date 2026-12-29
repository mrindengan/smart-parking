"""Play a story of one bay and see the sign after every line. From backend/:

uv run python -m tools.bay_story "07:00 empty" "08:00 car"

The words are listed in SPEC m1-03, section 4.4. No database and no sensor needed.
"""

import sys

from app.domain.state_machine import Changed, State, decide, effects
from tests.fixtures.stories import StoryError, show, show_effect, tell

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
    before = None
    for moment in moments:
        decision = decide(moment.facts, moment.now)
        colour = COLOURS[decision.state]
        print(f"{moment.line:{width}}   {colour:17}   {show(decision)}")
        for effect in effects(before, decision):
            if effect != Changed():
                print(f"{'':{width}}   -> send now: {show_effect(effect)}")
        before = decision


if __name__ == "__main__":
    if len(sys.argv) == 1:
        raise SystemExit(__doc__)
    try:
        play(sys.argv[1:])
    except StoryError as problem:
        raise SystemExit(str(problem)) from None
