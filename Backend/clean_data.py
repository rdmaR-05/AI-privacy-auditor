import re
import os
from pathlib import Path

def clean_text(text, doc_type):
    # Common cleanup (extra whitespace)
    text = re.sub(r'\n+', '\n', text)  # Collapse multiple newlines
    text = re.sub(r'\s+', ' ', text)   # Collapse multiple spaces
    
    if doc_type == "gdpr":
        # Remove CELEX/Official Journal headers (e.g., "L 119/1", "4.5.2016 EN Official Journal...")
        # Found in
        text = re.sub(r'Official Journal of the European Union', '', text)
        text = re.sub(r'L 119/\d+', '', text)
        text = re.sub(r'\d{1,2}\.\d{1,2}\.\d{4}\s+EN', '', text)
        text = re.sub(r'\(Legislative acts\)', '', text)
        
    elif doc_type == "ccpa":
        # Remove Page numbers (e.g., "Page 1 of 64")
        # Found in
        text = re.sub(r'Page \d+ of \d+', '', text)
        # Remove Table of Contents dots (e.g., ".......3")
        text = re.sub(r'\.{5,}\s?\d+', '', text)
        
    elif doc_type == "dpdp":
        # Remove Gazette headers
        # Found in
        text = re.sub(r'THE GAZETTE OF INDIA : EXTRAORDINARY', '', text)
        text = re.sub(r'\[PART II—SEC\. 3\(i\)\]', '', text)
        text = re.sub(r'MINISTRY OF ELECTRONICS AND INFORMATION TECHNOLOGY', '', text)
        # Remove Hindi text block headers if present (often scanned artifacts)
        text = re.sub(r'भारत का रािपत्र : असाधारण', '', text)

    return text.strip()

def process_files():
    # Define your file mapping
    files_to_clean = [
        ("data\regulations\gdpr_excerpt.txt", "gdpr"),
        ("data\regulations\ccpa_excerpt.txt", "ccpa"),
        ("data\regulations\dpdp_excerpt.txt", "dpdp")
    ]

    for file_path, doc_type in files_to_clean:
        path = Path(file_path)
        if not path.exists():
            print(f"Skipping {path} (not found)")
            continue
            
        with open(path, 'r', encoding='utf-8') as f:
            raw_content = f.read()
            
        cleaned_content = clean_text(raw_content, doc_type)
        
        # Save as new file
        new_path = path.parent / f"{path.stem}_clean.txt"
        with open(new_path, 'w', encoding='utf-8') as f:
            f.write(cleaned_content)
            
        print(f"Cleaned {path.name} -> {new_path.name}")

if __name__ == "__main__":
    process_files()