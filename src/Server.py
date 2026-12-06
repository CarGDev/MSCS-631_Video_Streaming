"""RTSP/RTP streaming server entry point: ``python Server.py server_port``."""

import socket
import sys

from ServerWorker import ServerWorker

MIN_PORT = 1025
MAX_PORT = 65535


def parse_port(argv):
    """Validate the port argument (must be > 1024)."""
    if len(argv) != 2:
        raise SystemExit("Usage: python Server.py server_port")
    try:
        port = int(argv[1])
    except ValueError:
        raise SystemExit("server_port must be an integer")
    if not MIN_PORT <= port <= MAX_PORT:
        raise SystemExit("server_port must be between 1025 and 65535")
    return port


def main():
    port = parse_port(sys.argv)
    rtspSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    rtspSocket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    rtspSocket.bind(("", port))
    rtspSocket.listen(5)
    print("RTSP server listening on port %d" % port, flush=True)
    try:
        while True:
            clientInfo = {"rtspSocket": rtspSocket.accept()}
            ServerWorker(clientInfo).run()
    except KeyboardInterrupt:
        print("\nServer stopped")
    finally:
        rtspSocket.close()


if __name__ == "__main__":
    main()
