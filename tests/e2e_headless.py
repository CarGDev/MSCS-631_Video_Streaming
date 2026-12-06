"""Headless end-to-end check: drive RTSP over a plain socket, receive RTP, validate JPEGs.

Usage (server must be running in src/): python tests/e2e_headless.py [host] [port] [rtp_port]
"""

import io
import socket
import sys

import conftest  # noqa: F401
import rtsp_protocol as rtsp
from PIL import Image
from RtpPacket import RtpPacket


def exchange(sock, request):
    print("C:\n" + request)
    sock.sendall(request.encode())
    reply = sock.recv(1024).decode()
    print("S:\n" + reply)
    return rtsp.parse_reply(reply)


def collect(udp, count):
    frames = []
    while len(frames) < count:
        packet = RtpPacket()
        packet.decode(udp.recv(65536))
        Image.open(io.BytesIO(packet.getPayload())).verify()
        print(
            "RTP seq=%d pt=%d ts=%d payload=%d bytes (valid JPEG)"
            % (
                packet.seqNum(),
                packet.payloadType(),
                packet.timestamp(),
                len(packet.getPayload()),
            )
        )
        frames.append(packet.seqNum())
    return frames


def main():
    host = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8554
    rtp_port = int(sys.argv[3]) if len(sys.argv) > 3 else 25000
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.bind(("", rtp_port))
    udp.settimeout(2)
    tcp = socket.create_connection((host, port))
    code, _, session = exchange(
        tcp, rtsp.build_request(rtsp.SETUP, "movie.Mjpeg", 1, rtp_port=rtp_port)
    )
    assert code == 200 and session
    assert (
        exchange(tcp, rtsp.build_request(rtsp.PLAY, "movie.Mjpeg", 2, session=session))[
            0
        ]
        == 200
    )
    first = collect(udp, 5)
    assert (
        exchange(
            tcp, rtsp.build_request(rtsp.PAUSE, "movie.Mjpeg", 3, session=session)
        )[0]
        == 200
    )
    assert (
        exchange(tcp, rtsp.build_request(rtsp.PLAY, "movie.Mjpeg", 4, session=session))[
            0
        ]
        == 200
    )
    second = collect(udp, 3)
    assert second[-1] > first[0]
    assert (
        exchange(
            tcp, rtsp.build_request(rtsp.TEARDOWN, "movie.Mjpeg", 5, session=session)
        )[0]
        == 200
    )
    tcp.close()
    udp.close()
    print("E2E OK")


if __name__ == "__main__":
    main()
