"""Reader for the lab's MJPEG format: 5-byte ASCII length + JPEG data, repeated."""

LENGTH_HEADER_SIZE = 5


class VideoStream:
    """Sequentially reads JPEG frames from a file."""

    def __init__(self, filename):
        self.filename = filename
        self.frameNum = 0
        try:
            self.file = open(filename, "rb")
        except OSError as exc:
            raise IOError("cannot open video file") from exc

    def nextFrame(self):
        """Return the next frame's bytes, or b'' at end of file."""
        header = self.file.read(LENGTH_HEADER_SIZE)
        if len(header) < LENGTH_HEADER_SIZE:
            return b""
        try:
            length = int(header.decode("ascii"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise ValueError("corrupt frame length header") from exc
        data = self.file.read(length)
        if len(data) < length:
            raise ValueError("truncated frame")
        self.frameNum += 1
        return data

    def frameNbr(self):
        """Number of the last frame returned (starts at 0 before the first)."""
        return self.frameNum

    def close(self):
        self.file.close()
