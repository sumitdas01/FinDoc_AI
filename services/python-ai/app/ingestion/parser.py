import io
from typing import List, Tuple
from pypdf import PdfReader
from pypdf.errors import PdfReadError

class ParsedPage:
    def __init__(self, page_number: int, text: str, has_ocr: bool = False, char_count: int = 0):
        self.page_number = page_number
        self.text = text
        self.has_ocr = has_ocr
        self.char_count = char_count

class DocumentParser:
    @staticmethod
    def parse_pdf_bytes(pdf_bytes: bytes) -> Tuple[List[ParsedPage], int]:
        """
        Parses a PDF from bytes, extracts text page by page, preserving page numbering (1-indexed).
        Handles encrypted files and detects scanned pages where text extraction is minimal.
        """
        try:
            reader = PdfReader(io.BytesIO(pdf_bytes))
        except (PdfReadError, Exception) as e:
            raise ValueError(f"Malformed or unreadable PDF: {str(e)}")

        if reader.is_encrypted:
            try:
                decrypted = reader.decrypt("")
                if not decrypted:
                    raise ValueError("Password-protected PDF. Cannot process encrypted document without key.")
            except Exception:
                raise ValueError("Password-protected PDF. Cannot process encrypted document without key.")

        pages: List[ParsedPage] = []
        page_count = len(reader.pages)
        if page_count == 0:
            raise ValueError("PDF contains zero pages.")

        for idx, page in enumerate(reader.pages):
            page_num = idx + 1
            extracted = page.extract_text() or ""
            cleaned_text = extracted.strip()

            # If extracted text is very short (< 30 chars), flag for OCR fallback
            needs_ocr = len(cleaned_text) < 30

            pages.append(ParsedPage(
                page_number=page_num,
                text=cleaned_text if cleaned_text else "[Scanned page or no extractable digital text found]",
                has_ocr=needs_ocr,
                char_count=len(cleaned_text)
            ))

        return pages, page_count

    @staticmethod
    def parse_image_bytes(image_bytes: bytes, filename: str = "image") -> Tuple[List[ParsedPage], int]:
        """
        Validates PNG/JPEG uploaded images via Pillow and attempts optional OCR via pytesseract.
        Falls back cleanly to a structured OCR-pending marker if Tesseract is not installed.
        """
        try:
            from PIL import Image
            img = Image.open(io.BytesIO(image_bytes))
            img.verify()
            # Re-open after verify() to read dimensions safely
            img = Image.open(io.BytesIO(image_bytes))
            width, height = img.size
            img_format = img.format or "IMAGE"
        except Exception as e:
            raise ValueError(f"Malformed or unreadable image file '{filename}': {str(e)}")

        ocr_text = ""
        try:
            import pytesseract  # type: ignore
            ocr_text = (pytesseract.image_to_string(img) or "").strip()
        except Exception:
            ocr_text = ""

        if ocr_text:
            text_content = ocr_text
        else:
            text_content = (
                f"[Scanned {img_format} image ({width}x{height}px) - OCR text unavailable "
                f"in local runtime; install Tesseract OCR for scanned extraction]"
            )

        return [ParsedPage(
            page_number=1,
            text=text_content,
            has_ocr=True,
            char_count=len(ocr_text)
        )], 1

    @staticmethod
    def parse_text_bytes(text_bytes: bytes) -> Tuple[List[ParsedPage], int]:
        """Helper to parse plain text files for lightweight test fixtures."""
        text = text_bytes.decode("utf-8", errors="replace").strip()
        if not text:
            raise ValueError("Uploaded text document contains no readable characters.")
        return [ParsedPage(page_number=1, text=text, has_ocr=False, char_count=len(text))], 1
