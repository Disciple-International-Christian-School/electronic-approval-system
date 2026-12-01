import base64
import binascii
import hashlib
import io
import math
import os
import re
import subprocess
import unicodedata
import warnings
from pathlib import Path

import pymupdf as pdf
from PIL import Image, ImageOps

from .db import Issue, required

MAX_BYTES = 12 * 1024 * 1024
MAX_PAGES = 12
MAX_PX = 24_000_000
LABEL = re.compile(
    r"(?:학\s*번|student\s*(?:id|no\.?))\s*[:：#-]?\s*([0-9]{4})(?![0-9])", re.I
)


def upload(data):
    raw = data.get("file")
    if not isinstance(raw, str) or len(raw) > (MAX_BYTES + 2) // 3 * 4:
        raise Issue("12MB 이하의 PDF, JPG 또는 PNG 파일을 선택해 주세요.")
    try:
        content = base64.b64decode(raw, validate=True)
    except (ValueError, binascii.Error):
        raise Issue("파일을 읽을 수 없습니다.")
    if not content or len(content) > MAX_BYTES:
        raise Issue("파일 용량을 확인해 주세요.")
    return content


def recognize(image):
    try:
        run = subprocess.run(
            [
                "tesseract",
                "stdin",
                "stdout",
                "-l",
                os.getenv("DICS_OCR_LANG", "kor+eng"),
                "--psm",
                "6",
            ],
            input=image,
            capture_output=True,
            timeout=12,
            check=True,
        )
        return run.stdout.decode(errors="replace")[:6000]
    except (OSError, subprocess.SubprocessError):
        return ""


def scan(content, filename, read=True):
    filename = required(filename, "파일명", 200)
    name = Path(filename.replace("\\", "/")).stem[:160]
    extracted = ""
    try:
        with pdf.open() as result:
            if content.startswith(b"%PDF"):
                with pdf.open(stream=content, filetype="pdf") as source:
                    if source.needs_pass or not 1 <= len(source) <= MAX_PAGES:
                        raise Issue("암호가 없는 1~12쪽 PDF를 사용해 주세요.")
                    for i, page in enumerate(source):
                        rect = page.rect
                        if (
                            not 12 <= min(rect.width, rect.height)
                            or max(rect.width, rect.height) > 3000
                        ):
                            raise Issue("지원하는 문서 크기를 초과했습니다.")
                        if i == 0 and read:
                            extracted = page.get_text()[:6000]
                        scale = min(2.0, 2000 / max(rect.width, rect.height))
                        pix = page.get_pixmap(
                            matrix=pdf.Matrix(scale, scale),
                            colorspace=pdf.csRGB,
                            alpha=False,
                        )
                        jpeg = pix.tobytes("jpeg", jpg_quality=84)
                        if i == 0 and read and not LABEL.search(extracted):
                            extracted += "\n" + recognize(jpeg)
                        result.new_page(
                            width=rect.width, height=rect.height
                        ).insert_image(rect, stream=jpeg)
            else:
                with warnings.catch_warnings(), Image.open(io.BytesIO(content)) as src:
                    warnings.simplefilter("error", Image.DecompressionBombWarning)
                    if (
                        src.format not in ("PNG", "JPEG")
                        or src.width * src.height > MAX_PX
                    ):
                        raise Issue("지원하는 이미지 크기 또는 형식을 확인해 주세요.")
                    img = ImageOps.exif_transpose(src).convert("RGB")
                    img.thumbnail((2200, 2200))
                    output = io.BytesIO()
                    img.save(output, "JPEG", quality=86)
                    image = output.getvalue()
                    if read:
                        extracted = recognize(image)
                    w, h = img.size
                    scale = 800 / max(w, h)
                    page = result.new_page(width=w * scale, height=h * scale)
                    page.insert_image(page.rect, stream=image)
            body = result.tobytes(garbage=4, deflate=True, no_new_id=True)
            if len(body) > MAX_BYTES * 2:
                raise Issue("변환한 문서가 큽니다. 해상도를 줄여 주세요.")
    except Issue:
        raise
    except (
        ValueError,
        RuntimeError,
        OSError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ):
        raise Issue("손상되었거나 지원하지 않는 스캔입니다.")
    extracted = unicodedata.normalize("NFKC", extracted)
    numbers = list(dict.fromkeys(LABEL.findall(extracted)))
    return body, name, extracted, numbers


def page_image(body, index):
    with pdf.open(stream=body, filetype="pdf") as doc:
        if not 0 <= index < len(doc):
            raise Issue("페이지가 없습니다.", 404)
        page = doc[index]
        scale = 1250 / max(page.rect.width, page.rect.height)
        return page.get_pixmap(matrix=pdf.Matrix(scale, scale), alpha=False).tobytes(
            "png"
        )


def annotate(body, marks):
    if not isinstance(marks, list) or not 1 <= len(marks) <= 100:
        raise Issue("수정 표시를 1~100개 입력해 주세요.")
    with pdf.open(stream=body, filetype="pdf") as doc:
        for m in marks:
            if (
                not isinstance(m, dict)
                or type(m.get("page")) is not int
                or not 0 <= m["page"] < len(doc)
            ):
                raise Issue("수정할 페이지를 확인해 주세요.")
            page = doc[m["page"]]
            w, h = page.rect.width, page.rect.height

            def coord(key, length):
                v = m.get(key)
                if (
                    type(v) not in (float, int)
                    or not math.isfinite(v)
                    or not 0 <= v <= 1
                ):
                    raise Issue("수정 위치가 페이지 밖입니다.")
                return v * length

            x, y = coord("x", w), coord("y", h)
            if m.get("kind") == "strike":
                end = coord("end", w)
                if abs(end - x) < w * 0.003:
                    raise Issue("취소선의 시작과 끝을 선택해 주세요.")
                page.draw_line(
                    (x, y), (end, y), color=(0.7, 0.1, 0.1), width=w * 0.0025
                )
            elif m.get("kind") == "text":
                value = required(m.get("text"), "삽입 문구", 80)
                size = w * 0.021
                if (
                    "\n" in value
                    or pdf.get_text_length(value, fontname="korea", fontsize=size)
                    > w - x
                    or y < size
                    or y > h - size * 0.2
                ):
                    raise Issue(
                        "문구가 페이지 밖으로 나갑니다. 위치를 옮기거나 줄여 주세요."
                    )
                page.insert_text(
                    (x, y),
                    value,
                    fontname="korea",
                    fontsize=size,
                    color=(0.55, 0.07, 0.07),
                )
            else:
                raise Issue("지원하지 않는 수정 표시입니다.")
        return doc.tobytes(garbage=4, deflate=True, no_new_id=True)


def fingerprint(body):
    return hashlib.sha256(body).hexdigest()
