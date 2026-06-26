import os
from pathlib import Path
from markitdown import MarkItDown


def find_pdfs(statements_dir: Path) -> list[Path]:
    """Find all PDFs that don't yet have a matching .md file."""
    new_pdfs = []
    for pdf in statements_dir.rglob("*.pdf"):
        md_path = pdf.with_suffix(".md")
        if not md_path.exists():
            new_pdfs.append(pdf)
    return new_pdfs


def convert_pdf(pdf_path: Path) -> Path:
    """Convert a single PDF to markdown. Returns the .md path."""
    md_path = pdf_path.with_suffix(".md")
    md = MarkItDown()
    result = md.convert(str(pdf_path))
    md_path.write_text(result.text_content, encoding="utf-8")
    return md_path


def convert_all(statements_dir: Path) -> list[Path]:
    """Convert all new PDFs. Returns list of converted .md paths."""
    pdfs = find_pdfs(statements_dir)
    if not pdfs:
        print("No new PDFs to convert.")
        return []

    converted = []
    for pdf in pdfs:
        print(f"  Converting: {pdf.name} ...", end=" ", flush=True)
        try:
            md_path = convert_pdf(pdf)
            converted.append(md_path)
            print("done")
        except Exception as e:
            print(f"FAILED ({e})")

    return converted