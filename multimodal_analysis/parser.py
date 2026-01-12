import os
import mimetypes
import pandas as pd
from typing import Dict, Any

from .ocr import ocr_image, extract_key_fields


def parse_csv_xlsx(path: str):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        df = pd.read_csv(path)
    else:
        df = pd.read_excel(path)
    records = df.fillna("").to_dict(orient="records")
    return records


def parse_pdf(path: str) -> Dict[str, Any]:
    try:
        import pdfplumber
    except Exception:
        # if pdfplumber isn't available the caller should add it
        raise
    text = ""
    tables = []
    with pdfplumber.open(path) as pdf:
        for p in pdf.pages:
            text += p.extract_text() or "\n"
            try:
                tbls = p.extract_tables()
                for t in tbls:
                    tables.append(t)
            except Exception:
                pass

    # Attempt to extract key fields from textual PDF
    keys = extract_key_fields(text)
    return {"text": text, "tables": tables, "keys": keys}


def parse_image(path: str) -> Dict[str, Any]:
    # run OCR and return detected text and extracted fields
    text = ocr_image(path)
    keys = extract_key_fields(text)
    return {"text": text, "keys": keys}


def parse_file(path: str) -> Dict[str, Any]:
    """Parse a file and return standardized dictionary.

    Returns:
      {
        "source": path,
        "type": one of [csv,xlsx,pdf,jpg,png,other],
        "records": [...],  # for csv/xlsx
        "text": "...",   # for image/pdf
        "keys": {"fault_type":..., "impact":..., "duration":...}
      }
    """
    ext = os.path.splitext(path)[1].lower()
    result = {"source": path, "type": ext.lstrip('.'), "records": None, "text": None, "keys": {}}
    if ext in [".csv", ".xlsx", ".xls"]:
        result["records"] = parse_csv_xlsx(path)
    elif ext in [".pdf"]:
        pdf_res = parse_pdf(path)
        result.update({"text": pdf_res.get("text"), "records": pdf_res.get("tables"), "keys": pdf_res.get("keys")})
    elif ext in [".jpg", ".jpeg", ".png", ".bmp", ".tiff"]:
        img_res = parse_image(path)
        result.update({"text": img_res.get("text"), "keys": img_res.get("keys")})
    else:
        # unknown: try read as text
        try:
            with open(path, "r", encoding="utf-8") as f:
                txt = f.read()
                result.update({"text": txt, "keys": extract_key_fields(txt)})
        except Exception:
            pass
    return result
