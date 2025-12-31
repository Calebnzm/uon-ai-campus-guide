import os, json
import pdfplumber
from pdf2image import convert_from_path
import pytesseract
from tqdm import tqdm

RAW_DIR = "raw_documents"
OUTPUT_DIR = "processed/jsonl_raw"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def extract_text_from_pdf(path):
    """
    Extract text from a PDF file using pdfplumber and OCR as a fallback.
    
    :param path: Path to the PDF file.
    """

    if not os.path.isfile(path):
        raise FileNotFoundError(f"The file {path} does not exist.")

    pages = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text()
            if text and text.strip():
                pages.append({"page": i, "text": text})
            else:
                # OCR fallback
                images = convert_from_path(path, first_page=i, last_page=i, dpi=200)
                text_ocr = pytesseract.image_to_string(images[0])
                pages.append({"page": i, "text": text_ocr})
    return pages