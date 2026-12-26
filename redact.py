"""Local, single-image Aadhaar and PAN masking."""
import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import cv2
import pytesseract

PATTERN = re.compile(
    r"(?<!\w)(?:(?P<Aadhaar>\d{4}(?:[ -]*\d{4}){2})|"
    r"(?P<PAN>[A-Z]{5} *\d{4} *[A-Z]))(?!\w)", re.I | re.ASCII
)


def regions(data, width, height):
    """Map regex spans to OCR boxes on the same line, including split tokens."""
    lines = defaultdict(list)
    for i, word in enumerate(data["text"]):
        if word.strip():
            key = tuple(data[k][i] for k in ("block_num", "par_num", "line_num"))
            lines[key].append(i)

    for indices in lines.values():
        text = ""
        spans = []
        for i in indices:
            word = data["text"][i].strip()
            spans.append((len(text), len(text) + len(word), i))
            text += word + " "

        for match in PATTERN.finditer(text):
            hits = [i for start, end, i in spans
                    if start < match.end() and end > match.start()]
            left, top = data["left"], data["top"]
            pad = max(3, max(data["height"][i] for i in hits) // 6)
            x = max(0, min(left[i] for i in hits) - pad)
            y = max(0, min(top[i] for i in hits) - pad)
            right = min(width, max(left[i] + data["width"][i] for i in hits) + pad)
            bottom = min(height, max(top[i] + data["height"][i] for i in hits) + pad)
            yield dict(type=match.lastgroup, x=x, y=y, width=right-x, height=bottom-y)


def redact(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    data = pytesseract.image_to_data(binary, config="--psm 6", timeout=60,
                                    output_type=pytesseract.Output.DICT)
    boxes = list(regions(data, image.shape[1], image.shape[0]))
    for box in boxes:
        x, y = box["x"], box["y"]
        image[y:y+box["height"], x:x+box["width"]] = 0
    return boxes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, help="New PNG file")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".png":
        parser.error("Choose a .png output")
    try:
        image = cv2.imread(str(args.source), cv2.IMREAD_COLOR)
        if image is None:
            parser.error("Cannot read input image")
        boxes = redact(image)
        if not boxes:
            print("No matches. Nothing saved. Review the original manually.", file=sys.stderr)
            return 2
        ok, encoded = cv2.imencode(".png", image)
        if not ok:
            raise RuntimeError("PNG encoding failed")
        with args.output.open("xb") as out:
            out.write(encoded.tobytes())
    except (OSError, RuntimeError, cv2.error) as error:
        print(f"Redaction failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(boxes, indent=2))
    print("Review the image before sharing. OCR can miss identifiers.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
