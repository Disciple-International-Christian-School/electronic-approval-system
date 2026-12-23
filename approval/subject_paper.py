"""Subject-block paper scanner. Coordinates are points on the distributed A4 masters."""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
import pymupdf as pdf
from PIL import Image

from . import school_form as form
from .db import Issue

FORMS = Path(__file__).parent / "forms"
TABLE_TOP, TABLE_BOTTOM = 204.7, 664.0
# The new header adds 54 points above the original scan coordinates.
PRINT_SHIFT = 54


@dataclass(frozen=True)
class Layout:
    master: Path
    slots: int
    first_bubble_y: float
    choice_spacing: float
    first_divider_y: float

    @property
    def pitch(self):
        return (TABLE_BOTTOM - TABLE_TOP) / self.slots

    def bubble_y(self, subject_index, slot):
        return self.first_bubble_y + slot * self.pitch + (subject_index % 6) * self.choice_spacing


LAYOUTS = {
    "blocks": Layout(FORMS / "subject-blocks.pdf", 3, 253.6, 15, 245.8),
    "blocks-4": Layout(FORMS / "subject-blocks-4.pdf", 4, 234.5, 13.75, 235.2),
}
SIGNATURE = (151, 93, 356, 136)
NUMBER = (100, 142, 150, 173)
NAME = (205, 142, 357, 173)
# All center samples are 4 points wide at two pixels per point.
_center_axis = np.arange(4 * form.SCALE) - (4 * form.SCALE - 1) / 2
CENTER_DISK = _center_axis[:, None]**2 + _center_axis**2 <= (2 * form.SCALE - .5)**2
CORNERS = np.float32([(59.6, TABLE_TOP), (535.8, TABLE_TOP),
                      (535.8, TABLE_BOTTOM), (59.6, TABLE_BOTTOM)]) * form.SCALE


def render(number="", name="", *, layout=LAYOUTS["blocks"]):
    with pdf.open(layout.master) as doc:
        page = doc[0]
        for box, value in ((NUMBER, number), (NAME, name)):
            x0, y0, x1, y1 = box
            form.value_text(page, (x0, y0+PRINT_SHIFT, x1, y1+PRINT_SHIFT), value)
        return doc.tobytes(garbage=4, deflate=True, no_new_id=True)


def lit_gray(image):
    gray = np.asarray(image.convert("L"))
    # Estimate paper brightness locally so shadows or shaded cells do not count as ink.
    background = cv2.dilate(gray, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    return cv2.divide(gray, np.maximum(background, 1), scale=255)


@lru_cache(maxsize=len(LAYOUTS))
def reference(layout):
    with pdf.open(layout.master) as doc:
        gray = lit_gray(form.page_image(doc[0]))
        return np.roll(gray, -PRINT_SHIFT * form.SCALE, axis=0)


def region(image, box):
    x0, y0, x1, y1 = (round(v * form.SCALE) for v in box)
    return image[y0:y1, x0:x1]


def match_score(gray, box, patch):
    x0, y0, x1, y1 = box
    search = region(gray, (x0 - 1.5, y0 - 1.5, x1 + 1.5, y1 + 1.5))
    return cv2.matchTemplate(search, patch, cv2.TM_CCOEFF_NORMED).max()


def name_prefix(layout, subject_index, slot):
    x = (76, 166)[subject_index // 6]
    y = layout.bubble_y(subject_index, slot) - 4.6
    return (x, y, x + 16, y + 10)


def matches_print(gray, layout):
    master = reference(layout)
    # The fixed text is the version identifier. The bubbles themselves can contain pen.
    for box in [(65, 187, 240, 198), (68, 151, 89, 165)]:
        if match_score(gray, box, region(master, box)) < .55:
            return False
    prefixes = [region(master, name_prefix(layout, j, 0)) for j in range(12)]
    for slot in range(layout.slots):
        for j in range(12):
            box = name_prefix(layout, j, slot)
            scores = [match_score(gray, box, patch) for patch in prefixes]
            # Similar names such as 수학 and 과학 can pass an absolute threshold
            # even after being swapped. Also require the expected label to win.
            score = scores.pop(j)
            if score < .55 or score < max(scores) + .04:
                return False
            x, y, _, bottom = box
            # Skip the write-in parentheses after 기타.
            width = {5: 70, 11: 17}.get(j, 36)
            whole = (x, y, x + width, bottom)
            if match_score(gray, whole, region(master, whole)) < .55:
                return False
    return True


def align(image):
    gray = np.asarray(image.convert("L"))
    outline = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                                    cv2.THRESH_BINARY_INV, 41, 12)
    # RETR_LIST also finds the table inside a photographed page border.
    contours, _ = cv2.findContours(outline, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    h, w = gray.shape
    for contour in sorted(contours, key=cv2.contourArea, reverse=True):
        area = cv2.contourArea(contour) / (w * h)
        if area < .20:
            break
        if area > .65:
            continue
        polygon = cv2.approxPolyDP(contour, .008 * cv2.arcLength(contour, True), True)
        if len(polygon) != 4 or not cv2.isContourConvex(polygon):
            continue
        corners = polygon[:, 0].astype(np.float32)
        # Page is scanned upright. Sort the two top and bottom corners by x.
        top, bottom = np.split(corners[np.argsort(corners[:, 1])], 2)
        src = np.concatenate([top[np.argsort(top[:, 0])], bottom[np.argsort(-bottom[:, 0])]])
        matrix = cv2.getPerspectiveTransform(src, CORNERS)
        aligned = cv2.warpPerspective(np.asarray(image), matrix, (w, h),
                                      borderValue=(255, 255, 255))
        # Preserve the taller header in the review preview. Keep the body at
        # the historic registration coordinates used by OCR and saved strikes.
        height = 87*form.SCALE
        scale = 87/(87+PRINT_SHIFT)
        header = np.array([[1,0,0], [0,scale,height*(1-scale)], [0,0,1]])
        aligned[:height] = cv2.warpPerspective(np.asarray(image), header @ matrix, (w,height),
                                               borderValue=(255,255,255))
        aligned = Image.fromarray(aligned)
        normalized_gray = lit_gray(aligned)
        for layout in LAYOUTS.values():
            if matches_print(normalized_gray, layout):
                return aligned, Image.fromarray(normalized_gray), layout
    raise Issue(form.RESCAN)


def writing(gray, master, box, position):
    """Find individual handwritten lines, ignoring the printed labels and borders."""
    crop = region(gray, box)
    printed = (region(master, box) < 226).astype(np.uint8)
    printed = cv2.dilate(printed, np.ones((7, 7), np.uint8))

    def pen_mask(cutoff):
        mask = np.uint8((crop < cutoff) & (printed == 0))
        _, components, stats, _ = cv2.connectedComponentsWithStats(mask)
        keep = stats[:, cv2.CC_STAT_AREA] >= 6
        keep[0] = False
        return keep[components]

    ink = pen_mask(179)
    if np.count_nonzero(ink) < 15:
        if np.count_nonzero(pen_mask(226)) >= 40:
            raise Issue(f"{position}의 글씨가 흐립니다. 선명하게 작성하고 다시 스캔해 주세요.")
        return []
    # Keep sites and separate handwritten lines individually addressable for
    # the downstream coordinator's strikeouts, all bound to the same subject.

    def runs(indices, gap):
        return np.split(indices, np.flatnonzero(np.diff(indices) > gap) + 1)

    lines = []
    for rows in runs(np.flatnonzero(ink.any(axis=1)), 5):
        xs = np.flatnonzero(ink[rows].any(axis=0))
        spans = runs(xs, 4)
        lines.append({
            "x0": box[0] / form.W, "x1": box[2] / form.W,
            "y0": (box[1] + max(0, int(rows[0]) - 3) / form.SCALE) / form.H,
            "y1": (box[1] + min(crop.shape[0], int(rows[-1]) + 4) / form.SCALE) / form.H,
            "ink": [[(box[0] + int(s[0]) / form.SCALE) / form.W,
                     (box[0] + (int(s[-1]) + 1) / form.SCALE) / form.W] for s in spans],
        })
    return lines


def parse(gray, layout, subjects, page_no, review, changes):
    gray = np.asarray(gray)
    master = reference(layout)
    blocks = []
    allowed = [s for s in form.STANDARD_SUBJECTS if s in subjects]
    for slot in range(layout.slots):
        dy = slot * layout.pitch
        marks = []
        unclear = False
        for j, subject in enumerate(form.STANDARD_SUBJECTS):
            x = (69.9, 159.1)[j // 6]
            y = layout.bubble_y(j, slot)
            # Sample the center disk, excluding the printed outline even on JPEGs.
            center = region(gray, (x - 2, y - 2, x + 2, y + 2))[CENTER_DISK]
            if (center < 159).mean() >= .65:
                marks.append(subject)
            elif (center < 229).mean() >= .10:
                unclear = True
        position = f"{page_no + 1}쪽 신청 과목 {slot + 1}번"
        top = TABLE_TOP + dy
        divider = layout.first_divider_y + dy
        site = writing(gray, master, (244, top + 3, 533, divider - 3), position)
        activity = writing(gray, master, (244, divider + 3, 533, top + layout.pitch - 3), position)
        if not (marks or unclear or site or activity):
            continue
        if not activity:
            raise Issue(f"{position}의 활동 내용을 적고 다시 스캔해 주세요.")
        key = f"{page_no}:{slot}"
        correction = (changes or {}).get(key)
        if correction is not None and correction not in allowed:
            raise Issue("양식과 학교 배정표에 있는 과목을 선택해 주세요.")
        if len(marks) == 1 and not unclear and marks[0] not in allowed and correction is None:
            raise Issue(f"{position}의 과목이 학교 배정표에 없습니다. 담당자에게 확인해 주세요.")
        subject = marks[0] if len(marks) == 1 and not unclear else ""
        if not (subject or correction):
            if review is None:
                raise Issue(f"{position}의 과목 표시 한 칸을 확인해 주세요.")
            review.append(key)
        parts = [dict(line, is_site=True) for line in site] + activity
        blocks.append(dict(page=page_no, row=slot, slots=layout.slots, subject=correction or subject, allowed=allowed,
                           x0=parts[0]["x0"], x1=parts[0]["x1"],
                           y0=parts[0]["y0"], y1=parts[-1]["y1"], parts=parts))
    return blocks
