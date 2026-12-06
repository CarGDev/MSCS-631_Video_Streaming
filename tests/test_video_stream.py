import os
import tempfile
import unittest

import conftest  # noqa: F401
from VideoStream import VideoStream
from make_sample_video import write_mjpeg


class VideoStreamTest(unittest.TestCase):
    def test_reads_frames_in_order_then_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "v.Mjpeg")
            write_mjpeg(path, frames=3)
            stream = VideoStream(path)
            self.assertEqual(stream.frameNbr(), 0)
            for expected in (1, 2, 3):
                frame = stream.nextFrame()
                self.assertTrue(frame.startswith(b"\xff\xd8"))
                self.assertEqual(stream.frameNbr(), expected)
            self.assertEqual(stream.nextFrame(), b"")
            stream.close()

    def test_missing_file(self):
        with self.assertRaises(IOError):
            VideoStream("/nonexistent/none.Mjpeg")

    def test_corrupt_header_and_truncated_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "bad")
            with open(bad, "wb") as f:
                f.write(b"abcde123")
            stream = VideoStream(bad)
            self.addCleanup(stream.close)
            with self.assertRaises(ValueError):
                stream.nextFrame()
            short = os.path.join(tmp, "short")
            with open(short, "wb") as f:
                f.write(b"00010abc")
            stream = VideoStream(short)
            self.addCleanup(stream.close)
            with self.assertRaises(ValueError):
                stream.nextFrame()


if __name__ == "__main__":
    unittest.main()
