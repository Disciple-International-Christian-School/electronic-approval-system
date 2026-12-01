import io
import os
from pathlib import Path
import shutil
import subprocess
import unittest

from PIL import Image, ImageDraw, ImageFont
from approval.scans import scan


class KoreanScan(unittest.TestCase):
    def test_korean_raster_form_and_student_number(self):
        font = Path(
            os.getenv(
                "DICS_TEST_FONT", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
            )
        )
        if not font.exists() or not shutil.which("tesseract"):
            self.skipTest("Korean test font and Tesseract required")
        langs = subprocess.check_output(["tesseract", "--list-langs"], text=True)
        if "kor" not in langs.splitlines():
            self.skipTest("Korean OCR data required")
        im = Image.new("RGB", (1300, 1500), "white")
        draw = ImageDraw.Draw(im)
        face = ImageFont.truetype(str(font), 64, index=1)
        draw.text((90, 130), "컴퓨터실 사용 신청서", font=face, fill="black")
        draw.text((90, 350), "학번: 2601", font=face, fill="black")
        stream = io.BytesIO()
        im.save(stream, "PNG")
        _, _, recognized, numbers = scan(stream.getvalue(), "scan.png")
        self.assertIn("컴퓨터실", recognized)
        self.assertEqual(numbers, ["2601"])
