"""Client entry point: ``python ClientLauncher.py server_host server_port RTP_port video_file``."""

import sys
from tkinter import Tk

from Client import Client


def parse_args(argv):
    if len(argv) != 5:
        raise SystemExit(
            "Usage: python ClientLauncher.py server_host server_port RTP_port video_file"
        )
    try:
        server_port, rtp_port = int(argv[2]), int(argv[3])
    except ValueError:
        raise SystemExit("server_port and RTP_port must be integers")
    for port in (server_port, rtp_port):
        if not 1 <= port <= 65535:
            raise SystemExit("ports must be between 1 and 65535")
    return argv[1], server_port, rtp_port, argv[4]


if __name__ == "__main__":
    host, port, rtp_port, video = parse_args(sys.argv)
    root = Tk()
    app = Client(root, host, port, rtp_port, video)
    app.master.title("RTPClient")
    root.mainloop()
