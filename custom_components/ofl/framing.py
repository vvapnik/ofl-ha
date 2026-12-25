"""Which part of a camera frame shows the plant.

The Light Module PRO sees the same scene from the same place every time, so a
fixed box per kind of pot is enough. Boxes are fractions of the frame (left,
top, right, bottom), so they don't depend on the resolution.
"""

from __future__ import annotations

from io import BytesIO

from PIL import Image

DEFAULT_FRAMING = "pro"

# None: the whole frame.
FRAMINGS: dict[str, tuple[float, float, float, float] | None] = {
    # The pot of the PRO rack. Bounds not measured yet.
    "pro": None,
    # The standard Plant Container: from its left to its right edge and down to
    # the front rim, 4:3. Measured on photos from a rack, 2026-12-25.
    "standard": (0.1656, 0.0, 0.8656, 0.7),
}


def crop(jpeg: bytes, framing: str) -> bytes:
    """Blocking: decodes and encodes a JPEG. Run it in an executor."""
    box = FRAMINGS.get(framing)
    if box is None:
        return jpeg
    with Image.open(BytesIO(jpeg)) as image:
        width, height = image.size
        part = image.crop((round(box[0] * width), round(box[1] * height), round(box[2] * width), round(box[3] * height)))
        out = BytesIO()
        part.save(out, "JPEG", quality=90)
    return out.getvalue()
