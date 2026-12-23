"""Only the signer can register ink. Never return a reusable signature file."""

import base64
import binascii
import io

from PIL import Image, ImageOps

from .db import Issue, database, now, record


def clean_png(value):
    if not isinstance(value, str) or not 0 < len(value) <= 350000:
        raise Issue("서명을 그리거나 서명 이미지를 선택해 주세요.")
    try:
        raw = base64.b64decode(value, validate=True)
        with Image.open(io.BytesIO(raw), formats=["PNG"]) as source:
            if source.width > 1200 or source.height > 600 or source.is_animated:
                raise Issue("서명 이미지 크기를 확인해 주세요.")
            rgba = source.convert("RGBA")
            image = Image.new("L", source.size, 255)
            image.paste(rgba.convert("L"), mask=rgba.getchannel("A"))
    except (ValueError, OSError, binascii.Error, Image.DecompressionBombError) as exc:
        raise Issue("서명 이미지를 읽을 수 없습니다.") from exc
    mask = image.point(lambda v: 255 if v < 160 else 0)
    box = mask.getbbox()
    if not box or box[2]-box[0] < 20 or box[3]-box[1] < 7 or mask.histogram()[255] < 50:
        raise Issue("서명을 조금 더 크고 선명하게 작성해 주세요.")
    if mask.histogram()[255] > .6 * image.width * image.height:
        raise Issue("흰 바탕에 진한 색으로 서명해 주세요.")
    ink = ImageOps.invert(mask.crop(box))
    ink.thumbnail((480, 150), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    ink.save(out, "PNG")
    return out.getvalue()


def account(user, data=None):
    if user["role"] != "staff":
        raise Issue("선생님 본인 계정으로 로그인해 주세요.", 403)
    uid = user["id"]
    if data is None:
        with database() as con:
            row = con.execute("SELECT updated,all_stages FROM teacher_signatures WHERE uid=?", (uid,)).fetchone()
        return {"registered": bool(row), "updated": row[0] if row else None, "all_stages": bool(row and row[1])}
    if data.get("confirmed") is not True or data.get("op") not in ("save", "remove"):
        raise Issue("본인 서명의 사용 범위를 확인해 주세요.")
    ink = clean_png(data.get("ink")) if data["op"] == "save" else None
    with database(True) as con:
        if ink:
            con.execute("""INSERT INTO teacher_signatures(uid,ink,updated,all_stages) VALUES(?,?,?,?)
                        ON CONFLICT(uid) DO UPDATE SET ink=excluded.ink,updated=excluded.updated,
                        all_stages=excluded.all_stages""", (uid, ink, now(), data.get("all_stages") is True))
        else:
            con.execute("DELETE FROM teacher_signatures WHERE uid=?", (uid,))
        record(con, uid, "signature_" + data["op"], {"all_stages": bool(ink and data.get("all_stages") is True)})
    return {"registered": bool(ink)}
