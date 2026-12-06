"""Pure RTSP message building/parsing (no sockets, no GUI).

The lab's peers use simple parsing and expect headers in a fixed order, so the
builders always emit them in the order shown in the assignment.
"""

from typing import List, Optional, Tuple

RTSP_VERSION = "RTSP/1.0"
CRLF = "\r\n"

SETUP = "SETUP"
PLAY = "PLAY"
PAUSE = "PAUSE"
TEARDOWN = "TEARDOWN"
REQUEST_TYPES = (SETUP, PLAY, PAUSE, TEARDOWN)

OK_200 = 200
FILE_NOT_FOUND_404 = 404
CON_ERR_500 = 500
REASONS = {
    OK_200: "OK",
    FILE_NOT_FOUND_404: "NOT FOUND",
    CON_ERR_500: "CONNECTION ERROR",
}


class RtspError(ValueError):
    """Raised when an RTSP message is malformed."""


def build_request(
    request_type: str,
    filename: str,
    cseq: int,
    rtp_port: Optional[int] = None,
    session: Optional[int] = None,
) -> str:
    """Build a client request.

    SETUP carries the Transport header (needs ``rtp_port``); every other
    request carries the Session header and must not carry Transport.
    """
    if request_type not in REQUEST_TYPES:
        raise RtspError("unknown request type: %r" % (request_type,))
    if cseq < 1:
        raise RtspError("CSeq starts at 1")
    lines = ["%s %s %s" % (request_type, filename, RTSP_VERSION), "CSeq: %d" % cseq]
    if request_type == SETUP:
        if rtp_port is None:
            raise RtspError("SETUP requires an RTP port")
        lines.append("Transport: RTP/UDP; client_port= %d" % rtp_port)
    else:
        if session is None:
            raise RtspError("%s requires a session id" % request_type)
        lines.append("Session: %d" % session)
    return CRLF.join(lines) + CRLF


def parse_request(text: str) -> Tuple[str, str, int, List[str]]:
    """Parse a request into (type, filename, cseq, remaining header lines)."""
    lines = [line.rstrip("\r") for line in text.split("\n")]
    first = lines[0].split(" ")
    if len(first) != 3 or first[0] not in REQUEST_TYPES or first[2] != RTSP_VERSION:
        raise RtspError("bad request line")
    if len(lines) < 2 or not lines[1].startswith("CSeq:"):
        raise RtspError("missing CSeq")
    try:
        cseq = int(lines[1].split(":", 1)[1].strip())
    except ValueError as exc:
        raise RtspError("bad CSeq") from exc
    return first[0], first[1], cseq, lines[2:]


def parse_client_port(header_lines: List[str]) -> int:
    """Extract client_port from the Transport header line(s)."""
    for line in header_lines:
        if line.startswith("Transport:") and "client_port=" in line:
            value = line.split("client_port=", 1)[1].split(";")[0].strip()
            try:
                port = int(value)
            except ValueError as exc:
                raise RtspError("bad client_port") from exc
            if not 1 <= port <= 65535:
                raise RtspError("client_port out of range")
            return port
    raise RtspError("missing client_port")


def build_reply(code: int, cseq: int, session: Optional[int] = None) -> str:
    """Build a server reply. 404/500 replies carry no Session header."""
    if code not in REASONS:
        raise RtspError("unsupported reply code")
    lines = ["%s %d %s" % (RTSP_VERSION, code, REASONS[code]), "CSeq: %d" % cseq]
    if session is not None:
        lines.append("Session: %d" % session)
    return CRLF.join(lines) + CRLF


def parse_reply(text: str) -> Tuple[int, int, Optional[int]]:
    """Parse a reply into (status code, cseq, session or None)."""
    lines = [line.rstrip("\r") for line in text.split("\n")]
    status = lines[0].split(" ")
    if len(status) < 2 or status[0] != RTSP_VERSION:
        raise RtspError("bad status line")
    try:
        code = int(status[1])
        cseq = int(lines[1].split(":", 1)[1].strip())
    except (ValueError, IndexError) as exc:
        raise RtspError("bad reply") from exc
    session = (
        parse_session(lines[2])
        if len(lines) > 2 and lines[2].startswith("Session:")
        else None
    )
    return code, cseq, session


def parse_session(line: str) -> int:
    """Parse a ``Session: <id>`` header line into the integer id."""
    if not line.startswith("Session:"):
        raise RtspError("not a Session header")
    try:
        return int(line.split(":", 1)[1].strip())
    except ValueError as exc:
        raise RtspError("bad session id") from exc
