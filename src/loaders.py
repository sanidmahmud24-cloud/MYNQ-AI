"""Load PDF / TXT files and split them into small chunks."""

from io import BytesIO
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from src import config

SUPPORTED = {".pdf", ".txt"}


def load_file(path: Path) -> list[Document]:
    """Read one file and return a list of Documents (one per PDF page, or one for a TXT)."""
    suffix = path.suffix.lower()
    docs: list[Document] = []

    if suffix == ".pdf":
        reader = PdfReader(str(path))
        for page_number, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:  # skip empty pages (e.g. scanned images)
                docs.append(
                    Document(page_content=text, metadata={"source": path.name, "page": page_number})
                )
    elif suffix == ".txt":
        text = path.read_text(encoding="utf-8", errors="ignore").strip()
        if text:
            docs.append(Document(page_content=text, metadata={"source": path.name}))
    else:
        raise ValueError(f"Unsupported file type: {suffix}")

    return docs


def load_upload(filename: str, data: bytes) -> list[Document]:
    """Same as load_file, but for a file uploaded in the UI (name + raw bytes)."""
    suffix = Path(filename).suffix.lower()
    docs: list[Document] = []

    if suffix == ".pdf":
        reader = PdfReader(BytesIO(data))
        for page_number, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                docs.append(Document(page_content=text, metadata={"source": filename, "page": page_number}))
    elif suffix == ".txt":
        text = data.decode("utf-8", errors="ignore").strip()
        if text:
            docs.append(Document(page_content=text, metadata={"source": filename}))
    else:
        raise ValueError(f"Unsupported file type: {suffix}")

    return docs


def load_folder(folder: Path) -> list[Document]:
    """Load every supported file in a folder. Bad files are skipped with a warning."""
    docs: list[Document] = []
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() not in SUPPORTED:
            continue
        try:
            file_docs = load_file(path)
            print(f"  loaded {path.name}: {len(file_docs)} page(s)/part(s)")
            docs.extend(file_docs)
        except Exception as err:
            print(f"  [skip] {path.name}: {type(err).__name__}: {err}")
    return docs


def split_documents(docs: list[Document]) -> list[Document]:
    """Cut documents into chunks (size/overlap come from config.py)."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
    )
    return splitter.split_documents(docs)
