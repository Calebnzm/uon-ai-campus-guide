import json, os, re, sys
# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from extraction_and_chunking.utils import find_repeated_lines, clean_page_text, split_lines_keep_order
from extraction_and_chunking.extract_text import extract_text_from_pdf
from tqdm import tqdm
import datetime
import csv
import math
import logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

RAW_DIR = "raw_documents"
OUT_JSONL = "processed/jsonl/uon_chunks.jsonl"
OUT_CSV = "processed/csv/uon_index.csv"
os.makedirs(os.path.dirname(OUT_JSONL), exist_ok=True)
os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)

CHUNK_CHAR_TARGET = 2000
CHUNK_CHAR_OVERLAP = 400

def infer_doc_type(filename):
    fn = filename.lower()
    if "regulat" in fn or "act" in fn or "law" in fn:
        return "regulation"
    if "join" in fn or "joining" in fn:
        return "joining_instruction"
    if "constitution" in fn or "draft" in fn:
        return "constitution"
    if "brochure" in fn:
        return "brochure"
    if "university" in fn or "uon" in fn or "website" in fn:
        return "website_printout"
    if "student" in fn:
        return "student_guide"
    if "staff" in fn or "employee" in fn:
        return "staff_handbook"
    if "policy" in fn or "policies" in fn:
        return "policy_document"
    return "unknown"

def guess_section_title(text):
    # look for first heading-style line
    m = re.search(r"(?m)^(?:[A-Z][A-Za-z0-9 ,\-\(\)]+|SECTION\s+\w+|ARTICLE\s+\w+)\s*$", text)
    return m.group(0).strip() if m else ""


def detect_headings(page_text):
    """
    Detects potential headings in the given page text.
    
    :param page_text: Text of the page to analyze
    :return: A list of detected headings
    """

    lines = split_lines_keep_order(page_text)
    headings = []
    for ln in lines:
        if len(ln) < 100 and (ln.isupper() or re.match(r"^(Section|SECTION|CHAPTER|Article|ARTICLE|ANNEX|Appendix)\b", ln, re.I) or re.match(r"^[0-9]+(\.[0-9]+)*\b", ln)):
            headings.append(ln)
    return headings

def chunk_text_from_pages(pages, filename):
    """
    Chunks text from pages into manageable pieces based on headings and character limits.
    
    :param pages: List of pages with text
    :param filename: Source filename for reference
    :return: A list of chunked text pieces with metadata
    """

    joined = []
    for p in pages:
        joined.append(f"\n\n[PAGE {p['page']}]\n\n")
        joined.append(p['text'])
    whole = "".join(joined).strip()
   
    pieces = re.split(r"\n{2,}", whole)
    chunks = []
    current = ""
    for piece in pieces:
        if len(current) + len(piece) <= CHUNK_CHAR_TARGET:
            current += "\n\n" + piece
        else:
            if current.strip():
                chunks.append(current.strip())
            current = piece
    if current.strip():
        chunks.append(current.strip())

    final_chunks = []
    for c in chunks:
        if len(c) <= CHUNK_CHAR_TARGET:
            final_chunks.append(c)
        else:
            start = 0
            while start < len(c):
                end = start + CHUNK_CHAR_TARGET
                final_chunks.append(c[start:end].strip())
                start = end - CHUNK_CHAR_OVERLAP

    outputs = []
    for i, txt in enumerate(final_chunks):
        page_nums = re.findall(r"\[PAGE\s+(\d+)\]", txt)
        if page_nums:
            page_range = f"{page_nums[0]}-{page_nums[-1]}"
        else:
            page_range = ""
        outputs.append({"chunk_id": f"{filename}::chunk{i+1}",
                        "text": txt,
                        "source": filename,
                        "page_range": page_range})
    return outputs

def process_single_pdf(pdf_path, filename):
    """
    Process a single PDF file through the complete pipeline.
    
    :param pdf_path: Full path to the PDF
    :param filename: Filename for reference
    :return: List of chunks or None if processing fails
    """
    try:
        pages = extract_text_from_pdf(pdf_path)
        
        if not pages:
            logger.warning(f"No pages extracted from {filename}")
            return None
        
        # Find and remove repeated lines (headers/footers)
        repeated_lines = find_repeated_lines(pages)
        logger.info(f"Found {len(repeated_lines)} repeated lines in {filename}")
        
        # Clean each page
        for page in pages:
            page['text'] = clean_page_text(page['text'], repeated_lines)
        
        # Chunk the text
        chunks = chunk_text_from_pages(pages, filename)
        logger.info(f"Created {len(chunks)} chunks from {filename}")
        
        return chunks
        
    except Exception as e:
        logger.error(f"Failed to process {filename}: {e}")
        return None

def create_chunks():
    """
    Main function to process all PDFs in the raw directory.
    
    :return: List of all chunks created, or empty list if processing fails
    """
    if not os.path.exists(RAW_DIR):
        logger.error(f"Raw directory {RAW_DIR} does not exist!")
        return []
    
    pdf_files = [f for f in os.listdir(RAW_DIR) if f.lower().endswith('.pdf')]
    
    if not pdf_files:
        logger.warning(f"No PDF files found in {RAW_DIR}")
        return []
    
    logger.info(f"Found {len(pdf_files)} PDF files to process")
    
    all_chunks = []
    failed_files = []
    
    for pdf_file in tqdm(pdf_files, desc="Processing PDFs"):
        pdf_path = os.path.join(RAW_DIR, pdf_file)
        chunks = process_single_pdf(pdf_path, pdf_file)
        
        if chunks:
            all_chunks.extend(chunks)
        else:
            failed_files.append(pdf_file)
    
    if all_chunks:
        logger.info(f"Writing {len(all_chunks)} chunks to {OUT_JSONL}")
        with open(OUT_JSONL, 'w', encoding='utf-8') as f:
            for chunk in all_chunks:
                f.write(json.dumps(chunk, ensure_ascii=False) + '\n')
        
        logger.info(f"Writing index to {OUT_CSV}")
        with open(OUT_CSV, 'w', newline='', encoding='utf-8') as f:
            fieldnames = ['chunk_id', 'source', 'doc_type', 'page_range', 
                         'chunk_index', 'total_chunks', 'char_count']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for chunk in all_chunks:
                row = {
                    'chunk_id': chunk.get('chunk_id', ''),
                    'source': chunk.get('source', ''),
                    'doc_type': chunk.get('doc_type', 'unknown'),
                    'page_range': chunk.get('page_range', ''),
                    'chunk_index': chunk.get('chunk_index', 0),
                    'total_chunks': chunk.get('total_chunks', 0),
                    'char_count': chunk.get('char_count', 0)
                }
                writer.writerow(row)
        
        logger.info(f"Successfully processed {len(pdf_files) - len(failed_files)} files")
        logger.info(f"Total chunks created: {len(all_chunks)}")
    else:
        logger.error("No chunks were created!")
    
    if failed_files:
        logger.warning(f"Failed to process {len(failed_files)} files: {failed_files}")
    
    if all_chunks:
        doc_types = {}
        for chunk in all_chunks:
            dt = chunk.get('doc_type', 'unknown')  
            doc_types[dt] = doc_types.get(dt, 0) + 1
        
        logger.info("Document type distribution:")
        for dt, count in sorted(doc_types.items()):
            logger.info(f"  {dt}: {count} chunks")
    
    return all_chunks

if __name__ == "__main__":
    logger.info("="*80)
    logger.info("Starting UoN Document Processing Pipeline")
    logger.info("="*80)
    
    try:
        create_chunks()
        logger.info("Processing complete!")
    except Exception as e:
        logger.error(f"Pipeline failed: {e}")
        raise
    
    logger.info("="*80)