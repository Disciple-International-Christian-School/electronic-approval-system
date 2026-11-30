import io
import math
import subprocess

import pymupdf as pdf
from PIL import Image, ImageOps, UnidentifiedImageError

from .store import Problem, require

MAX_BYTES = 12 * 1024 * 1024
MAX_PAGES = 8
MAX_PIXELS = 24_000_000


def render(page, width):
    longest = max(page.rect.width, page.rect.height)
    require(
        longest > 0 and min(page.rect.width, page.rect.height) > 0,
        "페이지 크기를 확인하세요.",
    )
    return page.get_pixmap(
        matrix=pdf.Matrix(width / longest, width / longest),
        colorspace=pdf.csRGB,
        alpha=False,
    )


def recognize(pix, languages):
    if not languages:
        return ""
    try:
        run = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", languages, "--psm", "6"],
            input=pix.tobytes("png"),
            capture_output=True,
            timeout=12,
            check=False,
        )
        return run.stdout.decode(errors="replace") if run.returncode == 0 else ""
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""


def ingest(raw, languages):
    require(0 < len(raw) <= MAX_BYTES, "파일은 12MB 이하로 선택하세요.")
    try:
        if raw.startswith(b"%PDF-"):
            source = pdf.open(stream=raw, filetype="pdf")
        else:
            with Image.open(io.BytesIO(raw)) as im:
                require(
                    im.format in ("JPEG", "PNG")
                    and im.width * im.height <= MAX_PIXELS
                    and getattr(im, "n_frames", 1) == 1,
                    "단일 PNG/JPEG 또는 PDF를 선택하세요.",
                )
                img = ImageOps.exif_transpose(im).convert("RGB")
                img.thumbnail((2200, 2200))
                out = io.BytesIO()
                img.save(out, format="JPEG", quality=92)
            with pdf.open(stream=out.getvalue(), filetype="jpeg") as picture:
                source = pdf.open(stream=picture.convert_to_pdf(), filetype="pdf")
        with source, pdf.open() as clean:
            require(
                not source.needs_pass and 0 < len(source) <= MAX_PAGES,
                "암호 없는 1~8쪽 문서를 선택하세요.",
            )
            recognized = ""
            for i, page in enumerate(source):
                pix = render(page, 1800)
                if i == 0:
                    # Match only visible pixels; hidden PDF text must not auto-route a scan.
                    recognized = recognize(pix, languages)
                scale = 720 / max(pix.width, pix.height)
                dst = clean.new_page(width=pix.width * scale, height=pix.height * scale)
                dst.insert_image(dst.rect, stream=pix.tobytes("jpeg", jpg_quality=90))
            result = clean.tobytes(garbage=4, deflate=True)
            require(len(result) <= MAX_BYTES, "문서를 더 작은 파일로 스캔하세요.")
            return result, recognized
    except (
        ValueError,
        RuntimeError,
        OSError,
        UnidentifiedImageError,
        Image.DecompressionBombError,
    ) as e:
        raise Problem("파일을 읽을 수 없습니다.") from e


def page_image(data, index):
    with pdf.open(stream=data, filetype="pdf") as doc:
        require(0 <= index < len(doc), "페이지를 확인하세요.")
        return render(doc[index], 1200).tobytes("png"), len(doc)


def annotate(data, marks):
    require(
        isinstance(marks, list) and 0 < len(marks) <= 80,
        "취소선이나 삽입할 글씨를 지정하세요.",
    )
    with pdf.open(stream=data, filetype="pdf") as doc:
        for mark in marks:
            require(isinstance(mark, dict), "수정 위치를 확인하세요.")
            index = mark.get("page")
            require(
                type(index) is int and 0 <= index < len(doc), "페이지를 확인하세요."
            )
            page = doc[index]
            w, h = page.rect.width, page.rect.height

            def coord(key, values=mark):
                val = values.get(key)
                require(
                    type(val) in (float, int) and math.isfinite(val) and 0 <= val <= 1,
                    "수정 위치를 확인하세요.",
                )
                return val

            x, y = coord("x") * w, coord("y") * h
            if mark.get("kind") == "strike":
                end = coord("end") * w
                require(abs(end - x) >= 1, "취소선 길이를 확인하세요.")
                page.draw_line((x, y), (end, y), color=(0.65, 0.10, 0.08), width=1.5)
            else:
                value = mark.get("text")
                require(
                    mark.get("kind") == "text"
                    and isinstance(value, str)
                    and 0 < len(value.strip()) <= 100
                    and value.isprintable(),
                    "삽입할 글씨를 한 줄로 입력하세요.",
                )
                # Match the PDF glyph width using the same built-in Korean font.
                font = pdf.Font(fontname="korea")
                require(
                    x + font.text_length(value, fontsize=12) <= w and 14 <= y <= h - 4,
                    "글씨가 페이지 안에 들어오도록 위치를 조정하세요.",
                )
                page.insert_text(
                    (x, y),
                    value,
                    fontname="korea",
                    fontsize=12,
                    color=(0.08, 0.20, 0.52),
                )
        result = doc.tobytes(garbage=4, deflate=True)
        require(len(result) <= MAX_BYTES, "문서 크기가 제한을 초과했습니다.")
        return result
