import re
from typing import Dict, List, Tuple
from PIL import Image
import base64
import io

try:
    import pytesseract
except Exception:
    pytesseract = None

_easyocr_reader = None


def _init_easyocr():
    global _easyocr_reader
    if _easyocr_reader is None:
        try:
            import easyocr

            _easyocr_reader = easyocr.Reader(["ch_sim", "en"], gpu=False)
        except Exception:
            _easyocr_reader = None
    return _easyocr_reader


def ocr_image(path: str, detail: bool = False) -> any:
    """Return OCR text from image path. Try pytesseract first, then easyocr fallback.
    
    If detail=False, return plain text string.
    If detail=True, return list of (text, confidence) tuples.
    """
    text = ""
    detailed = []
    
    if pytesseract:
        try:
            text = pytesseract.image_to_string(Image.open(path), lang="chi_sim+eng")
            if text and text.strip():
                if detail:
                    # pytesseract doesn't return confidence easily, return placeholder
                    return [(line, 0.9) for line in text.split('\n') if line.strip()]
                return text
        except Exception:
            pass

    reader = _init_easyocr()
    if reader:
        try:
            res = reader.readtext(path, detail=1)  # detail=1 returns (bbox, text, confidence)
            if detail:
                return [(item[1], item[2]) for item in res]  # return (text, confidence)
            return "\n".join([item[1] for item in res])  # just text
        except Exception:
            pass

    # final fallback: return empty
    return detailed if detail else text


def _clean_text(text: str) -> str:
    """Clean OCR artifacts and normalize spacing."""
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove common OCR artifacts
    text = text.replace('|', 'I').replace('O', '0')
    return text.strip()


def extract_key_fields(text: str) -> Dict[str, str]:
    """Extract 故障类型, 影响范围, 处理时长 using multi-stage NER-like heuristics."""
    res = {"fault_type": "", "impact": "", "duration": ""}
    if not text:
        return res

    # Don't over-clean; preserve structure for better matching
    text_lines = text.strip()

    # Stage 1: 故障类型 (Fault Type) - multiple patterns
    patterns_fault = [
        r"故障类型[:：]?\s*([^\n,，;；]+?)(?:\n|[,，;；]|$)",
        r"类型[:：]?\s*([^\n,，;；]+?)(?:\n|[,，;；]|$)",
        r"FAULT\s+TYPE[:：\s]+([^\n,，;；]+?)(?:\n|[,，;；]|$)",
        r"故障[:：]?\s*([^\n,，;；]+?)(?:\n|[,，;；]|$)",
    ]
    for pat in patterns_fault:
        m = re.search(pat, text_lines, re.IGNORECASE)
        if m:
            val = m.group(1).strip()
            if len(val) > 1 and len(val) < 50:  # reasonable length
                res["fault_type"] = val
                break

    # Stage 2: 影响范围 (Impact Scope) - multiple patterns
    patterns_impact = [
        r"影响范围[:：]?\s*([^\n,，;；]+?)(?:\n|[,，;；]|$)",
        r"影响[:：]?\s*([^\n,，;；]+?)(?:\n|[,，;；]|$)",
        r"IMPACT[:：\s]+([^\n,，;；]+?)(?:\n|[,，;；]|$)",
        r"受影响[系统|模块|服务]?[:：]?\s*([^\n,，;；]+?)(?:\n|[,，;；]|$)",
    ]
    for pat in patterns_impact:
        m = re.search(pat, text_lines, re.IGNORECASE)
        if m:
            val = m.group(1).strip()
            if len(val) > 1 and len(val) < 100:
                res["impact"] = val
                break

    # Stage 3: 处理时长 (Duration) - extract time values
    patterns_duration = [
        r"处理时长[:：]?\s*([0-9]{1,3})\s*(小时|h|分钟|min|分)",
        r"耗时[:：]?\s*([0-9]{1,3})\s*(小时|h|分钟|min|分)",
        r"DURATION[:：\s]*([0-9]{1,3})\s*(?:hours|h|minutes|mins|min)",
        r"时间[:：]?\s*([0-9]{1,3})\s*(小时|h|分钟|分)",
    ]
    for pat in patterns_duration:
        m = re.search(pat, text_lines, re.IGNORECASE)
        if m:
            val = m.group(1) + m.group(2)
            res["duration"] = val.strip()
            break

    return res


def image_to_base64(path: str) -> str:
    with open(path, "rb") as f:
        data = f.read()
    return base64.b64encode(data).decode("utf-8")
