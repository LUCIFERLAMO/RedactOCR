# RedactOCR

Find Aadhaar and PAN patterns on a single image and cover each match with a solid black rectangle. Processing stays local. The original image is unchanged.

## Run

Use Python 3.10+ with Tesseract 5 and English language data on your PATH. On Debian or Ubuntu install the system dependencies with `sudo apt install python3-venv tesseract-ocr tesseract-ocr-eng fonts-dejavu-core`.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python redact.py scan.jpg masked.png > boxes.json
```

Replace scan.jpg with your image path and choose an unused output filename. On Windows activate with `.venv\Scripts\activate` and add the Tesseract installation directory to PATH. Tests use DejaVu Sans.

The JSON array lists the type and pixel coordinates of each padded mask in the output image. The origin is the top left and y increases downwards. No recognized text is included.

```json
[{"type":"PAN","x":42,"y":108,"width":304,"height":52}]
```

Exit 0 means at least one match was masked. No matches returns 2 without creating a PNG. Read, OCR and write errors return a nonzero status. Existing PNG files are never overwritten.

**Inspect every output before sharing.** OCR can miss digits, especially in rotated, noisy or multi-column scans. The patterns match 12 digits (including grouped or hyphenated forms) or five letters, four digits and a letter on one line. They do not validate identities or cover names, addresses, photos or QR codes. A mask can include adjacent text in the same OCR word.
