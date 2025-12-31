import re
from collections import Counter

def split_lines_keep_order(text):
    """
    Splits text into lines, removing empty lines and trailing spaces, but preserves order
    
    :param text: A block of text
    :return: A list of cleaned lines
    """
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def find_repeated_lines(pages, min_freq=3):
    """
    Finds lines that are repeated across multiple pages, e.g., headers/footers, website menus: lines that
    are not meaningful conentent.
    
    :param pages: List of pages with the text in them
    :param min_freq: Number of times a line has to appear to be considered repeated
    :return: A list of repeated lines
    """
    c = Counter()
    for p in pages:
        for ln in split_lines_keep_order(p["text"]):
            if len(ln) < 200:
                c[ln] += 1
    return {line for line, cnt in c.items() if cnt >= min_freq}


def clean_page_text(text, repeated_lines):
    """
    Cleans page text by removing repeated lines, fixing hyphenation, and normalizing newlines.
    
    :param text: The text to be cleaned
    :param repeated_lines: A set of lines to be removed from the text
    :return: The cleaned text
    """
    lines = text.splitlines()
    cleaned = []
    for ln in lines:
        s = ln.strip()
        if s in repeated_lines:
            continue
        cleaned.append(s)
    text = "\n".join(cleaned)
    text = re.sub(r"-\n(\w)", r"\1", text)
    text = re.sub(r"\n{2,}", "\n\n", text)
    text = text.strip()
    return text