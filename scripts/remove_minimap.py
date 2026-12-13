import pathlib, re

src_dir = pathlib.Path("frontend-ui/src")
changed = 0
for p in list(src_dir.rglob("*.tsx")) + list(src_dir.rglob("*.ts")):
    text = p.read_text(encoding="utf-8")
    orig = text
    # Remove <MiniMap ... /> or <MiniMap>...</MiniMap>
    text = re.sub(r"<MiniMap\b[^>]*/>", "", text)
    text = re.sub(r"<MiniMap\b[^>]*>[\s\S]*?</MiniMap>", "", text)
    # Clean MiniMap from named imports
    text = re.sub(r",\s*MiniMap\b", "", text)
    text = re.sub(r"\bMiniMap\s*,\s*", "", text)
    if text != orig:
        p.write_text(text, encoding="utf-8", newline="\n")
        changed += 1
        print(f"Removed MiniMap from {p}")

print(f"Done. Updated {changed} file(s).")
