"""Per-connection RTSP request handler and RTP sender."""

import os
import random
import socket
import threading

import rtsp_protocol as rtsp
from RtpPacket import MJPEG_PT, RTP_VERSION, RtpPacket
from VideoStream import VideoStream

FRAME_INTERVAL_S = 0.05
RTSP_RECV_SIZE = 1024
SSRC = 0x1234ABCD
SESSION_ID_RANGE = (100000, 999999)


class ServerWorker:
    """Handles one RTSP client connection."""

    def __init__(self, clientInfo):
        self.clientInfo = clientInfo
        self.state = "INIT"
        self.videoStream = None
        self.sessionId = 0
        self.stopEvent = threading.Event()
        self.rtpThread = None

    def run(self):
        threading.Thread(target=self.recvRtspRequest, daemon=True).start()

    def recvRtspRequest(self):
        """Receive RTSP requests until the client disconnects."""
        connSocket = self.clientInfo["rtspSocket"][0]
        try:
            while True:
                data = connSocket.recv(RTSP_RECV_SIZE)
                if not data:
                    break
                text = data.decode("utf-8", errors="replace")
                print("Data received:\n" + text)
                self.processRtspRequest(text)
        except OSError:
            pass
        finally:
            self.stopEvent.set()
            if self.videoStream is not None:
                self.videoStream.close()

    def processRtspRequest(self, data):
        """Dispatch one request; malformed input gets a 500 reply."""
        try:
            requestType, filename, seq, headers = rtsp.parse_request(data)
        except rtsp.RtspError:
            self.replyRtsp(rtsp.CON_ERR_500, 1)
            return
        handler = {
            rtsp.SETUP: self._setup,
            rtsp.PLAY: self._play,
            rtsp.PAUSE: self._pause,
            rtsp.TEARDOWN: self._teardown,
        }[requestType]
        handler(filename, seq, headers)

    def _setup(self, filename, seq, headers):
        if self.state != "INIT":
            self.replyRtsp(rtsp.CON_ERR_500, seq)
            return
        try:
            port = rtsp.parse_client_port(headers)
        except rtsp.RtspError:
            self.replyRtsp(rtsp.CON_ERR_500, seq)
            return
        if os.path.basename(filename) != filename:
            self.replyRtsp(rtsp.FILE_NOT_FOUND_404, seq)
            return
        try:
            self.videoStream = VideoStream(filename)
        except IOError:
            self.replyRtsp(rtsp.FILE_NOT_FOUND_404, seq)
            return
        self.state = "READY"
        self.sessionId = random.randint(*SESSION_ID_RANGE)
        self.clientInfo["rtpPort"] = port
        self.replyRtsp(rtsp.OK_200, seq)

    def _play(self, filename, seq, headers):
        if self.state == "PLAYING":
            self.replyRtsp(rtsp.OK_200, seq)
            return
        if self.state != "READY" or not self._sessionMatches(headers):
            self.replyRtsp(rtsp.CON_ERR_500, seq)
            return
        self.state = "PLAYING"
        self.clientInfo["rtpSocket"] = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.stopEvent.clear()
        self.replyRtsp(rtsp.OK_200, seq)
        self.rtpThread = threading.Thread(target=self.sendRtp, daemon=True)
        self.rtpThread.start()

    def _pause(self, filename, seq, headers):
        if self.state != "PLAYING" or not self._sessionMatches(headers):
            self.replyRtsp(rtsp.CON_ERR_500, seq)
            return
        self.state = "READY"
        self.stopEvent.set()
        self.replyRtsp(rtsp.OK_200, seq)

    def _teardown(self, filename, seq, headers):
        if self.state == "INIT" or not self._sessionMatches(headers):
            self.replyRtsp(rtsp.CON_ERR_500, seq)
            return
        self.stopEvent.set()
        self.state = "INIT"
        self.replyRtsp(rtsp.OK_200, seq)
        rtpSocket = self.clientInfo.pop("rtpSocket", None)
        if rtpSocket is not None:
            rtpSocket.close()

    def _sessionMatches(self, headers):
        for line in headers:
            if line.startswith("Session:"):
                try:
                    return rtsp.parse_session(line) == self.sessionId
                except rtsp.RtspError:
                    return False
        return False

    def sendRtp(self):
        """Send one frame per FRAME_INTERVAL_S until paused, finished or torn down."""
        rtpSocket = self.clientInfo["rtpSocket"]
        address = self.clientInfo["rtspSocket"][1][0]
        port = self.clientInfo["rtpPort"]
        while not self.stopEvent.wait(FRAME_INTERVAL_S):
            try:
                data = self.videoStream.nextFrame()
            except ValueError:
                break
            if not data:
                break
            try:
                rtpSocket.sendto(
                    self.makeRtp(data, self.videoStream.frameNbr()), (address, port)
                )
            except OSError:
                break

    def makeRtp(self, payload, frameNbr):
        packet = RtpPacket()
        packet.encode(RTP_VERSION, 0, 0, 0, frameNbr, 0, MJPEG_PT, SSRC, payload)
        return packet.getPacket()

    def replyRtsp(self, code, seq):
        session = self.sessionId if code == rtsp.OK_200 else None
        reply = rtsp.build_reply(code, seq, session)
        print("Reply:\n" + reply)
        self.clientInfo["rtspSocket"][0].sendall(reply.encode("utf-8"))
