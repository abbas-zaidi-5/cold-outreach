from pathlib import Path


def parse_resume(path: str) -> str:
    p = Path(path).expanduser().resolve()
    if not p.exists():
        raise FileNotFoundError(
            f"Resume not found: {p}\n"
            f"Place your resume at {path} or pass --resume <path>"
        )
    if p.suffix.lower() == ".pdf":
        return _parse_pdf(p)
    return p.read_text(encoding="utf-8", errors="ignore")


def _parse_pdf(path: Path) -> str:
    try:
        from pdfminer.high_level import extract_text
        text = extract_text(str(path))
        if text and text.strip():
            return text
    except Exception:
        pass

    # Fallback: pypdf
    try:
        import pypdf
        reader = pypdf.PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception as e:
        raise RuntimeError(f"Could not parse PDF {path}: {e}")
