"""Create a source-only local ZIP from the project root."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import argparse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    paths = [*root.glob("*.py"), *root.glob("*.md"), *[root / "console_ui" / n for n in ("index.html", "console.js", "console.css")], root / "requirements.txt",
             root / ".streamlit/config.toml", *root.glob("examples/*.csv"), *root.glob("examples/*.json")]
    with ZipFile(args.destination, "x", compression=ZIP_DEFLATED) as archive:
        for path in sorted(paths):
            archive.write(path, path.relative_to(root))


if __name__ == "__main__":
    main()
