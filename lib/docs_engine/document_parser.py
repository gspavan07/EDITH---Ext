import fitz  # PyMuPDF
import requests
import io
import os
from docx import Document
from PIL import Image
import pytesseract
from pptx import Presentation
import pandas as pd

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,image/*,application/vnd.openxmlformats-officedocument.presentationml.presentation,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*",
}


def parse_pdf(path_or_url: str) -> list[str]:
    """Parse a PDF from a local path or URL, returning a list of per-page text strings."""
    try:
        if path_or_url.startswith("http"):
            response = requests.get(path_or_url, headers=DEFAULT_HEADERS, timeout=60)
            if response.status_code != 200:
                raise Exception(f"Failed to download PDF: {response.status_code}")
            file_bytes = io.BytesIO(response.content)
            doc = fitz.open(stream=file_bytes, filetype="pdf")
        else:
            doc = fitz.open(path_or_url)

        pages = []
        for page in doc:
            text = page.get_text().strip()

            # Extract embedded hyperlinks
            links = page.get_links()
            extracted_links = [link["uri"] for link in links if "uri" in link]
            if extracted_links:
                link_block = "\n\n[LINKS ON THIS PAGE]:\n" + "\n".join(
                    f"  {i+1}. {url}" for i, url in enumerate(extracted_links)
                )
                text += link_block

            if text:
                pages.append(text)

        doc.close()
        return pages

    except Exception as e:
        raise Exception(f"Error parsing PDF: {e}")


def parse_docx(path: str) -> list[str]:
    """Parse a DOCX file, returning ~2000-char chunks."""
    try:
        doc = Document(path)
        full_text = "\n".join(p.text.strip() for p in doc.paragraphs if p.text.strip())
        chunk_size = 2000
        chunks = [
            full_text[i : i + chunk_size].strip()
            for i in range(0, len(full_text), chunk_size)
        ]
        return [c for c in chunks if c] or [""]
    except Exception as e:
        raise Exception(f"Error parsing DOCX: {e}")


def parse_image(path: str) -> list[str]:
    """Extract text from an image using OCR (Tesseract)."""
    try:
        image = Image.open(path)
        text = pytesseract.image_to_string(image).strip()
        return [text] if text else []
    except Exception as e:
        raise Exception(f"Error parsing image: {e}")


def parse_pptx(path: str) -> list[str]:
    """Extract text from a PowerPoint file, one entry per slide. Includes OCR on images inside slides."""
    try:
        prs = Presentation(path)
        slides_text = []

        for slide_num, slide in enumerate(prs.slides, 1):
            slide_parts = []

            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_parts.append(shape.text.strip())
                elif shape.shape_type == 19:  # Table
                    try:
                        for row in shape.table.rows:
                            cells = [c.text.strip() for c in row.cells if c.text.strip()]
                            if cells:
                                slide_parts.append(" | ".join(cells))
                    except Exception:
                        pass
                elif shape.shape_type == 13:  # Image -> OCR
                    try:
                        import tempfile
                        blob = shape.image.blob
                        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
                            f.write(blob)
                            tmp = f.name
                        try:
                            ocr_text = pytesseract.image_to_string(Image.open(tmp)).strip()
                            if ocr_text:
                                slide_parts.append(f"[Image OCR]: {ocr_text}")
                        finally:
                            os.unlink(tmp)
                    except Exception:
                        pass

            if slide_parts:
                slides_text.append(f"--- Slide {slide_num} ---\n" + "\n".join(slide_parts))

        return slides_text or []
    except Exception as e:
        raise Exception(f"Error parsing PPTX: {e}")


def parse_excel(path: str) -> list[str]:
    """Parse an Excel file, returning one entry per sheet as stringified table."""
    try:
        sheets = pd.read_excel(path, sheet_name=None)
        content = []
        for sheet_name, df in sheets.items():
            if not df.empty:
                content.append(f"Sheet: {sheet_name}\n{df.to_string(index=False)}")
        return content or []
    except Exception as e:
        raise Exception(f"Error parsing Excel: {e}")


def download_and_parse(doc_url: str) -> list[str]:
    """Detect file type from URL or response headers, download and parse accordingly."""
    # Detect extension from URL
    url_path = doc_url.split("?")[0].split("/")[-1]
    file_ext = url_path.split(".")[-1].lower() if "." in url_path else None

    if file_ext in ("zip", "bin", None):
        # Try to detect from Content-Type
        try:
            head = requests.head(doc_url, headers=DEFAULT_HEADERS, allow_redirects=True, timeout=30)
            ct = head.headers.get("Content-Type", "").lower()
            cd = head.headers.get("Content-Disposition", "").lower()
            if "pdf" in ct:
                file_ext = "pdf"
            elif "word" in ct or "docx" in ct:
                file_ext = "docx"
            elif "presentation" in ct or "pptx" in ct:
                file_ext = "pptx"
            elif "excel" in ct or "xlsx" in ct:
                file_ext = "xlsx"
            elif "image/jpeg" in ct:
                file_ext = "jpg"
            elif "image/png" in ct:
                file_ext = "png"
            elif "filename=" in cd:
                import re
                m = re.search(r"filename[^;=\n]*=([\"']?)([^\"'\n;]+)\1", cd)
                if m:
                    file_ext = m.group(2).split(".")[-1].lower()
        except Exception:
            pass

    if file_ext == "pdf":
        return parse_pdf(doc_url)

    if not file_ext or file_ext in ("zip", "bin"):
        raise ValueError("Unsupported or undetectable document type.")

    # Download for non-PDF types
    import tempfile
    response = requests.get(doc_url, headers=DEFAULT_HEADERS, timeout=60)
    response.raise_for_status()
    with tempfile.NamedTemporaryFile(suffix=f".{file_ext}", delete=False) as f:
        f.write(response.content)
        tmp_path = f.name

    try:
        if file_ext in ("jpg", "jpeg", "png", "gif", "bmp", "tiff"):
            return parse_image(tmp_path)
        elif file_ext == "pptx":
            return parse_pptx(tmp_path)
        elif file_ext in ("xlsx", "xls"):
            return parse_excel(tmp_path)
        elif file_ext == "docx":
            return parse_docx(tmp_path)
        else:
            raise ValueError(f"Unsupported file type: .{file_ext}")
    finally:
        os.unlink(tmp_path)
