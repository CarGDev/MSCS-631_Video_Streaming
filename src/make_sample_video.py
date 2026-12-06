"""Generate a small MJPEG file in the lab format (5-byte ASCII length + JPEG)."""

import io
import sys

from PIL import Image, ImageDraw

FRAME_COUNT = 60
WIDTH, HEIGHT = 320, 240
LENGTH_HEADER_FORMAT = "%05d"


def make_frame(index: int, total: int) -> bytes:
    """Render one frame: a moving square and the frame number."""
    image = Image.new("RGB", (WIDTH, HEIGHT), (20 + index * 3 % 200, 40, 90))
    draw = ImageDraw.Draw(image)
    x = (index * (WIDTH - 60)) // max(total - 1, 1)
    draw.rectangle([x, 90, x + 60, 150], fill=(250, 200, 40))
    draw.text((10, 10), "Frame %d/%d" % (index + 1, total), fill=(255, 255, 255))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=70)
    return buffer.getvalue()


def write_mjpeg(path: str, frames: int = FRAME_COUNT) -> int:
    """Write ``frames`` frames to ``path``; return the file size in bytes."""
    size = 0
    with open(path, "wb") as out:
        for index in range(frames):
            data = make_frame(index, frames)
            header = (LENGTH_HEADER_FORMAT % len(data)).encode("ascii")
            out.write(header)
            out.write(data)
            size += len(header) + len(data)
    return size


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "movie.Mjpeg"
    write_mjpeg(target)
    print("wrote %s" % target)
