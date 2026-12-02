"""Load the files in profile/ into the "Ask about me" collection.

Put ONLY information you are happy for everybody to read in profile/ (CV, project notes, skills).
Never put phone numbers, home address, ID numbers or passwords there.

Run:
    python ingest_profile.py            # add / update
    python ingest_profile.py --clear    # empty the profile collection first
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

PROFILE_DIR = Path(__file__).parent / "profile"


def main() -> None:
    parser = argparse.ArgumentParser(description="Store your public profile for the Ask-about-me bot")
    parser.add_argument("--clear", action="store_true", help="delete everything in the profile collection first")
    args = parser.parse_args()

    print(f"1) Loading files from profile/ ...")
    docs = load_folder(PROFILE_DIR)
    if not docs:
        print("No PDF/TXT files found in profile/. Put your CV or notes there and run again.")
        return

    print("2) Loading embedding model ...")
    store = get_vectorstore(get_embeddings(), collection_name=config.PROFILE_COLLECTION)
    if args.clear:
        print("   Clearing the profile collection first ...")
        store.clear()

    print("3) Splitting, embedding and saving ...")
    count = store_documents(store, docs)
    print(f"\nDone. Stored {count} chunk(s) in collection '{config.PROFILE_COLLECTION}'.")


if __name__ == "__main__":
    main()
