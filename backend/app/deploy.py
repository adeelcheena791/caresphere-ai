"""Prepares the live database while a new version is being built on Vercel:
upgrades the tables and loads the books (only what is new).

A problem stops the build, so the version that is already live stays online.
Run: python -m app.deploy"""
import os
import sys

from .config import ON_VERCEL, settings


def main() -> None:
    if ON_VERCEL and os.environ.get("VERCEL_ENV") != "production":
        print("Test version: the live database is left as it is.")
        return
    missing = [name for name in ("DATABASE_URL", "SECRET_KEY") if ON_VERCEL and not os.environ.get(name, "").strip()]
    if missing:
        sys.exit(f"Please add {' and '.join(missing)} in the project's Environment Variables, then deploy again.")
    settings.signing_key  # stops here, with a clear message, when SECRET_KEY is too weak
    from .seed_books import PACKS, ROOT, seed_books
    from .seed_medlineplus import seed_medlineplus
    if not all((ROOT / pack).is_dir() for pack in PACKS):
        sys.exit("The library folder with the WHO books was not found next to the backend folder.")
    seed_books()
    print(f"MedlinePlus library: {seed_medlineplus()} topics added or refreshed.")


if __name__ == "__main__":
    main()
