import pathlib, re

targets = [
    pathlib.Path("backend-rust/src/main.rs"),
    pathlib.Path("backend-rust/src/lib.rs"),
    pathlib.Path("frontend-ui/src-tauri/src/main.rs"),
    pathlib.Path("frontend-ui/src-tauri/src/lib.rs"),
]

for p in targets:
    if not p.exists():
        continue
    txt = p.read_text(encoding="utf-8")
    orig = txt
    if p.parent.name == "src" and p.parent.parent.name == "backend-rust":
        if "mod v3_enterprise;" not in txt:
            txt = "pub mod v3_enterprise;\n" + txt
        if "Router::new()" in txt and "v3_enterprise::v3_routes()" not in txt:
            txt = txt.replace("Router::new()", "Router::new().merge(crate::v3_enterprise::v3_routes())", 1)
    elif "backend_rust" in txt and "Router::new()" in txt and "v3_routes()" not in txt:
        txt = txt.replace("Router::new()", "Router::new().merge(backend_rust::v3_enterprise::v3_routes())", 1)

    if txt != orig:
        p.write_text(txt, encoding="utf-8", newline="\n")
        print(f"Hooked v3_enterprise routes into {p}")
