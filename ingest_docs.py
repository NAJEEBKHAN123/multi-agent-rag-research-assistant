"""
ingest_docs.py — Run this script once to load your documents into ChromaDB.

Usage:
    python ingest_docs.py

Steps:
    1. Add your PDF or .txt files to the data/ folder.
    2. Run this script.
    3. Then launch the app: streamlit run app.py
"""

import sys
from pathlib import Path


def main():
    print("=" * 60)
    print("  Multi-Agent RAG Research Assistant — Document Ingestion")
    print("=" * 60)

    data_path = Path("data")
    if not data_path.exists():
        data_path.mkdir()

    pdf_files = list(data_path.glob("**/*.pdf"))
    txt_files = list(data_path.glob("**/*.txt"))

    if not pdf_files and not txt_files:
        print("\n[ERROR] No documents found in the 'data/' folder!")
        print(f"   Path: {data_path.absolute()}")
        print("\n   Please add .pdf or .txt files and run this script again.")
        sys.exit(1)

    print(f"\n[INFO] Found: {len(pdf_files)} PDF(s), {len(txt_files)} TXT(s)")

    from rag.ingest import ingest_documents
    ingest_documents()

    print("\n" + "=" * 60)
    print("  DONE! Now run: streamlit run app.py")
    print("=" * 60)


if __name__ == "__main__":
    main()
