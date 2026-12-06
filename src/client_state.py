"""Pure client state machine from the lab's diagram.

INIT --SETUP--> READY --PLAY--> PLAYING --PAUSE--> READY
READY/PLAYING --TEARDOWN--> INIT. State changes only on a 200 reply.
"""

from typing import Optional

from rtsp_protocol import OK_200, PAUSE, PLAY, SETUP, TEARDOWN

INIT = "INIT"
READY = "READY"
PLAYING = "PLAYING"

_TRANSITIONS = {
    (INIT, SETUP): READY,
    (READY, PLAY): PLAYING,
    (PLAYING, PAUSE): READY,
    (READY, TEARDOWN): INIT,
    (PLAYING, TEARDOWN): INIT,
}


def is_allowed(state: str, request_type: str) -> bool:
    """True if ``request_type`` may be sent from ``state``."""
    return (state, request_type) in _TRANSITIONS


def next_state(state: str, request_type: str, reply_code: int) -> str:
    """Return the state after a reply; unchanged unless the reply is 200 and legal."""
    if reply_code != OK_200:
        return state
    return _TRANSITIONS.get((state, request_type), state)


def expected_request(state: str, request_type: str) -> Optional[str]:
    """Return the target state of a legal request, else None."""
    return _TRANSITIONS.get((state, request_type))
