import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import cv2
from PIL import Image, ImageDraw, ImageFont

from redact import regions


class RedactionTests(unittest.TestCase):
    def test_split_repeated_and_incomplete(self):
        words = "1234 5678 9012 1234 ABCDE 1234 F 1234 5678 9012".split()
        data = dict(text=words, left=list(range(0, 500, 50)), top=[0]*10,
                    width=[35]*10, height=[18]*10, block_num=[1]*10,
                    par_num=[1]*10, line_num=[1]*9+[2])
        boxes = list(regions(data, 500, 40))
        self.assertEqual([b["type"] for b in boxes], ["Aadhaar", "PAN"])
        self.assertEqual((boxes[0]["x"], boxes[0]["width"]), (0, 138))
        self.assertEqual(boxes[1]["x"], 197)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "sample.png"
            output = Path(folder) / "masked.png"
            cmd = [sys.executable, "redact.py", source, output]
            image = Image.new("RGB", (900, 300), "white")
            draw = ImageDraw.Draw(image)
            font = ImageFont.truetype("DejaVuSans.ttf", 46)
            draw.text((40, 10), "Sample", font=font, fill="black")
            image.save(source)
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
            self.assertFalse(output.exists())
            draw.text((40, 100), "1234 5678 9012", font=font, fill="black")
            draw.text((40, 190), "ABCDE1234F", font=font, fill="black")
            image.save(source)
            result = subprocess.run(cmd, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(b"1234", result.stdout)
            boxes = json.loads(result.stdout)
            self.assertEqual([b["type"] for b in boxes], ["Aadhaar", "PAN"])
            masked = cv2.imread(str(output))
            original = cv2.imread(str(source))
            self.assertTrue((masked[:80] == original[:80]).all())
            for b in boxes:
                x, y = b["x"], b["y"]
                self.assertFalse(masked[y:y+b["height"], x:x+b["width"]].any())
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
