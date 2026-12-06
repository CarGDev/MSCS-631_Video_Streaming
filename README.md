# Python Video Streaming (RTSP/RTP)

## Project Information
- **Project:** Python Lab 7 - Video Streaming with RTSP and RTP
- **Name:** Carlos Gutierrez
- **Email:** cgutierrez44833@ucumberlands.edu
- **Course:** MSCS-631-B01 Advanced Computer Networks

A streaming video server and client. They talk RTSP over TCP (SETUP, PLAY, PAUSE, TEARDOWN) and the server sends MJPEG frames to the client as RTP packets over UDP. The client has a Tkinter window with Setup / Play / Pause / Teardown buttons and shows each frame as it arrives. The lab supplies no files, so every module here is written from scratch, with the protocol logic kept in small pure modules that are unit tested.

## Usage

Create a virtual environment and install the dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Tkinter is required for the client GUI. On macOS run `brew install python-tk` (use the formula that matches your Python, e.g. `python-tk@3.15`). On Debian/Ubuntu run `sudo apt install python3-tk`.

Run the lab step by step:

1. **Generate the sample video (only if `src/movie.Mjpeg` is missing):**
   ```bash
   python src/make_sample_video.py src/movie.Mjpeg
   ```
2. **Terminal 1 - start the server** (the port must be greater than 1024):
   ```bash
   cd src && python Server.py 8554
   ```
3. **Terminal 2 - start the client:**
   ```bash
   cd src && python ClientLauncher.py 127.0.0.1 8554 25000 movie.Mjpeg
   ```
4. In the client window click **Setup -> Play -> Pause -> Play -> Teardown**.
5. Stop the server with **Ctrl+C**.

Run the unit tests (from the repository root):

```bash
python -m unittest discover -s tests -v
```

Headless end-to-end check (server running in `src/`; it drives RTSP over a plain socket, receives RTP on UDP, and verifies every payload is a valid JPEG):

```bash
python tests/e2e_headless.py 127.0.0.1 8554 25000
```

### Example output

Server console (`python Server.py 8554`) for one full session:

```text
RTSP server listening on port 8554
Data received:
SETUP movie.Mjpeg RTSP/1.0
CSeq: 1
Transport: RTP/UDP; client_port= 25000

Reply:
RTSP/1.0 200 OK
CSeq: 1
Session: 323726

Data received:
PLAY movie.Mjpeg RTSP/1.0
CSeq: 2
Session: 323726

Reply:
RTSP/1.0 200 OK
CSeq: 2
Session: 323726

Data received:
PAUSE movie.Mjpeg RTSP/1.0
CSeq: 3
Session: 323726

Reply:
RTSP/1.0 200 OK
CSeq: 3
Session: 323726

Data received:
PLAY movie.Mjpeg RTSP/1.0
CSeq: 4
Session: 323726
...
Data received:
TEARDOWN movie.Mjpeg RTSP/1.0
CSeq: 5
Session: 323726

Reply:
RTSP/1.0 200 OK
CSeq: 5
Session: 323726
```

Client console (state changes only after each 200 reply):

```text
Data sent:
SETUP movie.Mjpeg RTSP/1.0
CSeq: 1
Transport: RTP/UDP; client_port= 25000

Reply received:
RTSP/1.0 200 OK
CSeq: 1
Session: 323726
  -> state READY
Data sent:
PLAY movie.Mjpeg RTSP/1.0
CSeq: 2
Session: 323726
  -> state PLAYING (frames displayed)
PAUSE (CSeq 3)   -> state READY
PLAY  (CSeq 4)   -> state PLAYING
TEARDOWN (CSeq 5) -> state INIT
```

Headless end-to-end run (`tests/e2e_headless.py`):

```text
RTP seq=1 pt=26 ts=1796528933 payload=2781 bytes (valid JPEG)
RTP seq=2 pt=26 ts=1796528933 payload=2956 bytes (valid JPEG)
RTP seq=3 pt=26 ts=1796528933 payload=2872 bytes (valid JPEG)
RTP seq=4 pt=26 ts=1796528933 payload=2979 bytes (valid JPEG)
RTP seq=5 pt=26 ts=1796528933 payload=2887 bytes (valid JPEG)
(PAUSE, then PLAY again)
RTP seq=6 pt=26 ts=1796528934 payload=2972 bytes (valid JPEG)
RTP seq=7 pt=26 ts=1796528934 payload=2936 bytes (valid JPEG)
RTP seq=8 pt=26 ts=1796528934 payload=2940 bytes (valid JPEG)
E2E OK
```

### Notes
- Choose an RTSP server port **greater than 1024** (the standard RTSP port 554 needs privileges).
- **RTSP runs over TCP** (control: SETUP/PLAY/PAUSE/TEARDOWN); **RTP runs over UDP** (media). The client RTP socket has a 0.5 s timeout so its receive thread can notice pause/teardown.
- The server sends one frame every **50 ms** (20 frames/s) while playing.
- RTP header is 12 bytes (no CSRC): V=2, P=X=CC=M=0, PT=26 (MJPEG), 16-bit sequence number (= frame number), timestamp from the `time` module, fixed SSRC.
- Reply codes: **200** OK, **404** file not found (also returned for filenames containing a path), **500** connection/protocol error (bad request, wrong state, wrong session).
- CSeq starts at 1 and grows by one per request. SETUP carries `Transport: RTP/UDP; client_port= <port>`; PLAY/PAUSE/TEARDOWN carry `Session: <id>` and no Transport header.
- Client state diagram (state changes when the reply arrives):

  ```text
  INIT --SETUP--> READY --PLAY--> PLAYING
  READY <--PAUSE-- PLAYING
  READY --TEARDOWN--> INIT      PLAYING --TEARDOWN--> INIT
  ```
- MJPEG file format: each frame is preceded by a 5-byte ASCII decimal length.
- Project layout:
  - `src/Server.py` - entry point; accepts RTSP TCP connections and starts a `ServerWorker` per client.
  - `src/ServerWorker.py` - handles RTSP requests, replies 200/404/500, streams RTP over UDP in a thread.
  - `src/RtpPacket.py` - RTP packet `encode` / `decode` and header accessors.
  - `src/VideoStream.py` - reads frames from the MJPEG file.
  - `src/Client.py` - Tkinter GUI and RTSP client, RTP receive thread.
  - `src/ClientLauncher.py` - client entry point.
  - `src/rtsp_protocol.py` - pure RTSP request/reply building and parsing.
  - `src/client_state.py` - pure INIT/READY/PLAYING state machine.
  - `src/bitops.py` - pure bit/byte helpers for the RTP header.
  - `src/make_sample_video.py` - generates `src/movie.Mjpeg` with Pillow.
  - `tests/` - unit tests for the pure modules, RTP, and the video reader, plus `e2e_headless.py`.
