#!/usr/bin/env python3
"""
Local Library Scanner
Reads Zotero SQLite metadata and scans local PDF directories for basic metadata.
Does not require a Zotero API key; works against a local Zotero data directory
or a folder of PDFs.
"""

import argparse
import json
import os
import re
import sqlite3
import sys
from datetime import datetime
from typing import Dict, List, Optional


# Optional PDF metadata extraction
try:
    from PyPDF2 import PdfReader
    HAS_PYPDF2 = True
except Exception:
    HAS_PYPDF2 = False


def find_zotero_database(zotero_dir: Optional[str] = None) -> Optional[str]:
    """Locate zotero.sqlite in common paths."""
    if zotero_dir:
        candidate = os.path.join(zotero_dir, "zotero.sqlite")
        if os.path.isfile(candidate):
            return candidate
        return None

    candidates = []
    home = os.path.expanduser("~")
    candidates.append(os.path.join(home, "Zotero", "zotero.sqlite"))
    # macOS
    candidates.append(os.path.join(home, "Library", "Application Support", "Zotero", "Profiles", "default", "zotero", "zotero.sqlite"))
    # Linux
    candidates.append(os.path.join(home, ".zotero", "zotero", "zotero.sqlite"))
    # Windows
    candidates.append(os.path.join(os.getenv("APPDATA", ""), "Zotero", "Zotero", "Profiles", "default", "zotero", "zotero.sqlite"))

    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return candidate
    return None


def read_zotero_metadata(db_path: str, limit: int = 1000) -> List[Dict]:
    """Read item metadata from a Zotero SQLite database."""
    records = []
    # Use a temporary copy to avoid SQLite locking issues while Zotero is running
    import tempfile
    fd, temp_path = tempfile.mkstemp(suffix=".sqlite")
    os.close(fd)
    try:
        import shutil
        shutil.copy2(db_path, temp_path)

        conn = sqlite3.connect(temp_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Items joined with itemData for title, date, DOI, etc.
        query = """
        SELECT
            i.itemID,
            idv.value AS title,
            idt.typeName AS item_type
        FROM items i
        JOIN itemTypes idt ON i.itemTypeID = idt.itemTypeID
        LEFT JOIN itemData id ON i.itemID = id.itemID
        LEFT JOIN fields f ON id.fieldID = f.fieldID
        LEFT JOIN itemDataValues idv ON id.valueID = idv.valueID
        WHERE f.fieldName = 'title' OR f.fieldName IS NULL
        ORDER BY i.itemID
        LIMIT ?
        """
        cursor.execute(query, (limit,))
        rows = cursor.fetchall()

        for row in rows:
            item_id = row["itemID"]
            # Get additional fields
            cursor.execute("""
                SELECT f.fieldName, idv.value
                FROM itemData id
                JOIN fields f ON id.fieldID = f.fieldID
                JOIN itemDataValues idv ON id.valueID = idv.valueID
                WHERE id.itemID = ?
            """, (item_id,))
            fields = {r["fieldName"]: r["value"] for r in cursor.fetchall()}

            # Get creators
            cursor.execute("""
                SELECT c.firstName, c.lastName, ct.creatorType
                FROM creators c
                JOIN itemCreators ic ON c.creatorID = ic.creatorID
                JOIN creatorTypes ct ON ic.creatorTypeID = ct.creatorTypeID
                WHERE ic.itemID = ?
                ORDER BY ic.orderIndex
            """, (item_id,))
            creators = cursor.fetchall()
            author_names = []
            for c in creators:
                name = f"{c['firstName']} {c['lastName']}".strip()
                if name:
                    author_names.append(name)

            # Get attachments (PDF paths)
            cursor.execute("""
                SELECT ia.path
                FROM itemAttachments ia
                WHERE ia.parentItemID = ? AND ia.path IS NOT NULL
            """, (item_id,))
            attachments = [r["path"] for r in cursor.fetchall()]

            doi = fields.get("DOI", "")
            date = fields.get("date", "")
            year = date[:4] if date and len(date) >= 4 else ""

            records.append({
                "item_id": item_id,
                "title": row["title"] or fields.get("title", "Untitled"),
                "item_type": row["item_type"],
                "authors": ", ".join(author_names),
                "year": year,
                "doi": doi,
                "url": fields.get("url", f"https://doi.org/{doi}" if doi else ""),
                "date": date,
                "publisher": fields.get("publisher", ""),
                "publication_title": fields.get("publicationTitle", ""),
                "attachments": attachments,
                "source": "zotero",
            })

        conn.close()
    except sqlite3.Error as e:
        print(f"SQLite error reading Zotero database: {e}", file=sys.stderr)
    finally:
        try:
            os.remove(temp_path)
        except OSError:
            pass

    return records


def extract_pdf_metadata(pdf_path: str) -> Dict:
    """Extract basic metadata from a single PDF file."""
    metadata = {
        "file": pdf_path,
        "filename": os.path.basename(pdf_path),
        "title": "",
        "authors": "",
        "year": "",
        "doi": "",
        "pages": 0,
        "source": "local_pdf",
    }

    if HAS_PYPDF2:
        try:
            reader = PdfReader(pdf_path)
            info = reader.metadata or {}
            metadata["pages"] = len(reader.pages)
            metadata["title"] = info.get("/Title", "") or ""
            metadata["authors"] = info.get("/Author", "") or ""

            # Try to extract DOI from first page text
            first_page_text = ""
            try:
                first_page_text = reader.pages[0].extract_text() or ""
            except Exception:
                pass
            doi_match = re.search(r"10\.\d{4,}/[^\s\r\n]+", first_page_text)
            if doi_match:
                metadata["doi"] = doi_match.group(0).rstrip(".,;:")

            # Try year from metadata or filename
            year_match = re.search(r"\b(19|20)\d{2}\b", str(info.get("/CreationDate", "")))
            if not year_match and metadata["title"]:
                year_match = re.search(r"\b(19|20)\d{2}\b", metadata["title"])
            if not year_match:
                year_match = re.search(r"\b(19|20)\d{2}\b", metadata["filename"])
            if year_match:
                metadata["year"] = year_match.group(0)
        except Exception as e:
            metadata["error"] = str(e)
    else:
        # Fallback: filename-based heuristics
        year_match = re.search(r"\b(19|20)\d{2}\b", metadata["filename"])
        if year_match:
            metadata["year"] = year_match.group(0)
        metadata["note"] = "PyPDF2 not installed; only filename metadata extracted."

    return metadata


def scan_pdf_directory(directory: str, recursive: bool = True) -> List[Dict]:
    """Scan a directory for PDFs and extract basic metadata."""
    records = []
    if recursive:
        for root, _, files in os.walk(directory):
            for fname in files:
                if fname.lower().endswith(".pdf"):
                    records.append(extract_pdf_metadata(os.path.join(root, fname)))
    else:
        for fname in os.listdir(directory):
            if fname.lower().endswith(".pdf"):
                records.append(extract_pdf_metadata(os.path.join(directory, fname)))
    return records


def build_library_report(zotero_dir: Optional[str] = None,
                         pdf_dir: Optional[str] = None,
                         limit: int = 1000,
                         recursive: bool = True) -> Dict:
    """Build a combined local library report."""
    report = {
        "generated_at": datetime.now().isoformat(),
        "zotero": {
            "database_path": None,
            "record_count": 0,
            "records": []
        },
        "local_pdfs": {
            "directory": pdf_dir,
            "record_count": 0,
            "records": []
        },
        "notes": []
    }

    if zotero_dir:
        db_path = find_zotero_database(zotero_dir)
        if db_path:
            report["zotero"]["database_path"] = db_path
            records = read_zotero_metadata(db_path, limit=limit)
            report["zotero"]["records"] = records
            report["zotero"]["record_count"] = len(records)
        else:
            report["notes"].append(f"Could not locate zotero.sqlite in {zotero_dir or 'common paths'}.")

    if pdf_dir:
        if os.path.isdir(pdf_dir):
            records = scan_pdf_directory(pdf_dir, recursive=recursive)
            report["local_pdfs"]["records"] = records
            report["local_pdfs"]["record_count"] = len(records)
        else:
            report["notes"].append(f"PDF directory not found: {pdf_dir}")

    if not HAS_PYPDF2:
        report["notes"].append(
            "PyPDF2 is not installed; PDF text/DOI extraction is disabled. "
            "Install with: pip install PyPDF2"
        )

    return report


def format_markdown(report: Dict) -> str:
    """Render local library report as a Markdown artifact with frontmatter."""
    md = "---\n"
    md += "title: \"Local Library Report\"\n"
    md += "research_question: \"\"\n"
    md += "target_journal: \"\"\n"
    md += "stage: \"literature\"\n"
    md += "agent_skills_used:\n  - \"scientific-literature-review\"\n"
    md += "generated_by: \"scientific-literature-review\"\n"
    md += f"date: \"{datetime.now().strftime('%Y-%m-%d')}\"\n"
    md += "version: \"1.0\"\n"
    md += "status: \"draft\"\n"
    md += "---\n\n"

    md += "# Local Library Report\n\n"
    md += f"**Generated**: {report['generated_at']}\n\n"

    zotero = report.get("zotero", {})
    if zotero.get("database_path"):
        md += "## Zotero Library\n\n"
        md += f"**Database**: {zotero['database_path']}\n"
        md += f"**Records scanned**: {zotero['record_count']}\n\n"
        md += "| Title | Authors | Year | DOI | Item Type |\n"
        md += "|-------|---------|------|-----|-----------|\n"
        for record in zotero.get("records", []):
            doi_link = f"[{record.get('doi', '')}](https://doi.org/{record.get('doi', '')})" if record.get("doi") else ""
            md += f"| {record.get('title', '')} | {record.get('authors', '')} | {record.get('year', '')} | {doi_link} | {record.get('item_type', '')} |\n"
        md += "\n"

    pdfs = report.get("local_pdfs", {})
    if pdfs.get("directory"):
        md += "## Local PDFs\n\n"
        md += f"**Directory**: {pdfs['directory']}\n"
        md += f"**PDFs scanned**: {pdfs['record_count']}\n\n"
        md += "| Filename | Title | Authors | Year | DOI | Pages |\n"
        md += "|----------|-------|---------|------|-----|-------|\n"
        for record in pdfs.get("records", []):
            doi_link = f"[{record.get('doi', '')}](https://doi.org/{record.get('doi', '')})" if record.get("doi") else ""
            md += f"| {record.get('filename', '')} | {record.get('title', '')} | {record.get('authors', '')} | {record.get('year', '')} | {doi_link} | {record.get('pages', '')} |\n"
        md += "\n"

    if report.get("notes"):
        md += "## Notes\n\n"
        for note in report["notes"]:
            md += f"- {note}\n"

    return md


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description="Scan local Zotero library and/or PDF directory",
        epilog=(
            "Examples:\n"
            "  python local_library.py --zotero-dir ~/Zotero --output zotero_report.md\n"
            "  python local_library.py --pdf-dir ./papers --recursive --output pdf_report.md\n"
            "  python local_library.py --zotero-dir ~/Zotero --pdf-dir ./papers\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--zotero-dir", help="Path to Zotero data directory containing zotero.sqlite")
    parser.add_argument("--pdf-dir", help="Path to directory containing PDF files")
    parser.add_argument("--limit", type=int, default=1000, help="Maximum Zotero records to read")
    parser.add_argument("--no-recursive", action="store_true", help="Do not recurse into subdirectories for PDFs")
    parser.add_argument("--output", "-o", help="Output file (default: stdout)")
    parser.add_argument("--format", choices=["json", "markdown"], default="markdown",
                        help="Output format (default: markdown)")
    args = parser.parse_args()

    if not args.zotero_dir and not args.pdf_dir:
        parser.print_help()
        sys.exit(1)

    report = build_library_report(
        zotero_dir=args.zotero_dir,
        pdf_dir=args.pdf_dir,
        limit=args.limit,
        recursive=not args.no_recursive,
    )

    if args.format == "json":
        output = json.dumps(report, indent=2, ensure_ascii=False)
    else:
        output = format_markdown(report)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Local library report saved to: {args.output}", file=sys.stderr)
        except OSError as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == "__main__":
    main()
