"""Phase 4: load documents from data/, chunk, embed, and store in Astra DB.

Run:
    python ingest.py            # add/update documents (safe to run twice, no duplicates)
    python ingest.py --clear    # empty the collection first, then ingest
"""

import argparse
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

from src import config
from src.embeddings import get_embeddings
from src.ingestion import store_documents
from src.loaders import load_folder
from src.vectorstore import get_vectorstore

DATA_DIR = Path(__file__).parent / "data"


def main() -> None:
    parser = argparse.ArgumentParser(description="Store documents in Astra DB")
    parser.add_argument("--clear", action="store_true", help="delete everything in the collection first")
    parser.add_argument(
        "--owner", default=None,
        help='who may read these documents when sign-in is on: "shared" = every signed-in user '
             "(default: no tag, only visible in local mode)",
    )
    args = parser.parse_args()

    print("1) Loading files from data/ ...")
    docs = load_folder(DATA_DIR)
    if not docs:
        print("No PDF/TXT files found in data/. Put some files there and run again.")
        return

    print("2) Loading embedding model (first run downloads it) ...")
    store = get_vectorstore(get_embeddings())

    if args.clear:
        print("   Clearing the collection first ...")
        store.clear()

    print(f"3) Splitting (size {config.CHUNK_SIZE}, overlap {config.CHUNK_OVERLAP}), embedding and saving ...")
    count = store_documents(store, docs, args.owner)

    print(f"\nDone. Stored {count} chunk(s) in collection '{config.ASTRA_DB_COLLECTION}'.")


if __name__ == "__main__":
    main()
