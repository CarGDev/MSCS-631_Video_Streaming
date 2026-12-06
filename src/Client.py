"""Tkinter RTSP/RTP client."""

import io
import queue
import socket
import threading
from tkinter import Button, Label, W, E, N, S, messagebox

from PIL import Image, ImageTk

import client_state as fsm
import rtsp_protocol as rtsp
from RtpPacket import RtpPacket

RTP_TIMEOUT_S = 0.5
RTP_RECV_SIZE = 65536
RTSP_RECV_SIZE = 1024
GUI_POLL_MS = 20


class Client:
    """GUI plus RTSP client; RTP frames are decoded and displayed."""

    def __init__(self, master, serveraddr, serverport, rtpport, filename):
        self.master = master
        self.master.protocol("WM_DELETE_WINDOW", self.handler)
        self.serverAddr = serveraddr
        self.serverPort = int(serverport)
        self.rtpPort = int(rtpport)
        self.fileName = filename
        self.rtspSeq = 0
        self.sessionId = 0
        self.state = fsm.INIT
        self.requestSent = None
        self.teardownAcked = False
        self.frameNbr = 0
        self.rtpSocket = None
        self.playEvent = threading.Event()
        self.frames = queue.Queue()
        self.createWidgets()
        self.connectToServer()
        self.master.after(GUI_POLL_MS, self.pollFrames)

    def createWidgets(self):
        self.setup = self._button("Setup", self.setupMovie, 1, 0)
        self.start = self._button("Play", self.playMovie, 1, 1)
        self.pause = self._button("Pause", self.pauseMovie, 1, 2)
        self.teardown = self._button("Teardown", self.exitClient, 1, 3)
        self.label = Label(self.master, height=19)
        self.label.grid(
            row=0, column=0, columnspan=4, sticky=W + E + N + S, padx=5, pady=5
        )

    def _button(self, text, command, row, column):
        button = Button(
            self.master, width=20, padx=3, pady=3, text=text, command=command
        )
        button.grid(row=row, column=column, padx=2, pady=2)
        return button

    def setupMovie(self):
        if self.state == fsm.INIT:
            self.sendRtspRequest(rtsp.SETUP)

    def exitClient(self):
        self.sendRtspRequest(rtsp.TEARDOWN)

    def pauseMovie(self):
        if self.state == fsm.PLAYING:
            self.sendRtspRequest(rtsp.PAUSE)

    def playMovie(self):
        if self.state == fsm.READY:
            threading.Thread(target=self.listenRtp, daemon=True).start()
            self.playEvent.clear()
            self.sendRtspRequest(rtsp.PLAY)

    def listenRtp(self):
        """Receive RTP packets until paused or torn down."""
        while True:
            try:
                data = self.rtpSocket.recv(RTP_RECV_SIZE)
            except socket.timeout:
                if self.playEvent.is_set() or self.teardownAcked:
                    break
                continue
            except OSError:
                break
            packet = RtpPacket()
            try:
                packet.decode(data)
            except ValueError:
                continue
            if packet.seqNum() > self.frameNbr:
                self.frameNbr = packet.seqNum()
                self.frames.put(packet.getPayload())
            if self.playEvent.is_set() or self.teardownAcked:
                break

    def pollFrames(self):
        """Show the newest queued frame; runs on the Tk thread (Tk is not thread-safe)."""
        latest = None
        while True:
            try:
                latest = self.frames.get_nowait()
            except queue.Empty:
                break
        if latest is not None:
            self.updateMovie(latest)
        self.master.after(GUI_POLL_MS, self.pollFrames)

    def updateMovie(self, imageData):
        """Display one JPEG frame."""
        try:
            photo = ImageTk.PhotoImage(Image.open(io.BytesIO(imageData)))
        except OSError:
            return
        self.label.configure(image=photo, height=288)
        self.label.image = photo

    def connectToServer(self):
        self.rtspSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.rtspSocket.connect((self.serverAddr, self.serverPort))
        except OSError:
            messagebox.showwarning(
                "Connection Failed", "Connection to '%s' failed." % self.serverAddr
            )

    def sendRtspRequest(self, requestCode):
        """Send a request; the state changes only when the reply arrives."""
        if not fsm.is_allowed(self.state, requestCode):
            return
        self.rtspSeq += 1
        request = rtsp.build_request(
            requestCode,
            self.fileName,
            self.rtspSeq,
            rtp_port=self.rtpPort if requestCode == rtsp.SETUP else None,
            session=self.sessionId if requestCode != rtsp.SETUP else None,
        )
        self.requestSent = requestCode
        self.rtspSocket.sendall(request.encode("utf-8"))
        print("\nData sent:\n" + request)
        threading.Thread(target=self.recvRtspReply, daemon=True).start()

    def recvRtspReply(self):
        try:
            data = self.rtspSocket.recv(RTSP_RECV_SIZE)
        except OSError:
            return
        if data:
            self.parseRtspReply(data.decode("utf-8", errors="replace"))

    def parseRtspReply(self, data):
        """Apply a reply: update session and state per the diagram."""
        print("Reply received:\n" + data)
        try:
            code, cseq, session = rtsp.parse_reply(data)
        except rtsp.RtspError:
            return
        if cseq != self.rtspSeq:
            return
        if (
            self.requestSent == rtsp.SETUP
            and code == rtsp.OK_200
            and session is not None
        ):
            self.sessionId = session
        elif session is not None and session != self.sessionId:
            return
        previous = self.state
        self.state = fsm.next_state(self.state, self.requestSent, code)
        if code != rtsp.OK_200 or self.state == previous:
            return
        self._onTransition(self.requestSent)

    def _onTransition(self, requestType):
        if requestType == rtsp.SETUP:
            self.openRtpPort()
        elif requestType == rtsp.PAUSE:
            self.playEvent.set()
        elif requestType == rtsp.TEARDOWN:
            self.teardownAcked = True
            self.playEvent.set()
            if self.rtpSocket is not None:
                self.rtpSocket.close()
                self.rtpSocket = None

    def openRtpPort(self):
        self.rtpSocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.rtpSocket.settimeout(RTP_TIMEOUT_S)
        try:
            self.rtpSocket.bind(("", self.rtpPort))
        except OSError:
            messagebox.showwarning(
                "Unable to Bind", "Unable to bind PORT=%d" % self.rtpPort
            )

    def handler(self):
        """Window close: pause playback and ask to quit."""
        self.pauseMovie()
        if messagebox.askokcancel("Quit?", "Are you sure you want to quit?"):
            self.exitClient()
            self.master.destroy()
        else:
            self.playMovie()
