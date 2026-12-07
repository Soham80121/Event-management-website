"""Copy browser assets into the Vercel static output directory."""
from pathlib import Path
from shutil import copy2, copytree

root = Path(__file__).resolve().parent.parent
public = root / "public"
public.mkdir(exist_ok=True)
for page in root.glob("*.html"):
    copy2(page, public / page.name)
for directory in ("css", "js"):
    copytree(root / directory, public / directory, dirs_exist_ok=True)
