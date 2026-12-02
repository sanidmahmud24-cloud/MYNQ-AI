"""One-time helper for switching on sign-in.

Documents uploaded BEFORE sign-in existed have no owner, so signed-in users cannot see them.
This script gives them an owner (only chunks without an owner are touched, so running it twice is harmless):

    python migrate_legacy.py --user myusername
        every old document becomes MINE (private to the account "myusername")

    python migrate_legacy.py --user myusername --shared sample_company_policy.txt
        ... but this file becomes visible to EVERY signed-in user

    python migrate_legacy.py --google-email you@gmail.com
        same thing for Google sign-in (only if you use Google instead of usernames)
"""

import argparse
import warnings

warnings.filterwarnings("ignore")

from astrapy import DataAPIClient

from src import config
from src.accounts import user_key as account_key
from src.auth import user_key as google_key


def main() -> None:
    parser = argparse.ArgumentParser(description="Give old documents an owner")
    who = parser.add_mutually_exclusive_group(required=True)
    who.add_argument("--user", help="the username (of an account you created in the app) that should own the old documents")
    who.add_argument("--google-email", help="the Gmail address that should own them (Google sign-in)")
    parser.add_argument("--shared", nargs="*", default=[], help="file names that should be visible to everybody")
    args = parser.parse_args()

    owner = account_key(args.user) if args.user else google_key(args.google_email)
    label = args.user or args.google_email

    db = DataAPIClient().get_database_by_api_endpoint(
        config.ASTRA_DB_API_ENDPOINT, token=config.ASTRA_DB_APPLICATION_TOKEN
    )
    col = db.get_collection(config.ASTRA_DB_COLLECTION)
    no_owner = {"metadata.owner": {"$exists": False}}

    for name in args.shared:
        res = col.update_many({**no_owner, "metadata.source": name}, {"$set": {"metadata.owner": "shared"}})
        print(f"shared   : {name}  ({res.update_info.get('nModified', '?')} chunk(s))")

    res = col.update_many(no_owner, {"$set": {"metadata.owner": owner}})
    print(f"owned by {label}: {res.update_info.get('nModified', '?')} chunk(s)")


if __name__ == "__main__":
    main()
