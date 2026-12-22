"""Re-identify the vector outlines in one typeset transcription. No images are stored."""

import hashlib
import json


def signature(drawing):
    """Translation-invariant description at 1/100 pt, tied to the source PDF."""
    rect = drawing["rect"]
    parts = []
    for kind, *operands in drawing["items"]:
        part = [kind]
        for obj in operands:
            try:
                points = list(obj)
            except TypeError:
                part.append(str(obj))
                continue
            part.append(
                [round(100 * (v - (rect.x0 if i % 2 == 0 else rect.y0))) for i, v in enumerate(points)]
            )
        parts.append(part)
    encoded = json.dumps(parts, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()
