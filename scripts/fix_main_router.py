import pathlib, re

for rel in ["backend-rust/src/main.rs", "frontend-ui/src-tauri/src/main.rs", "frontend-ui/src-tauri/src/lib.rs"]:
    p = pathlib.Path(rel)
    if not p.exists():
        continue
    txt = p.read_text(encoding="utf-8")
    orig = txt
    # Remove any .merge(...) placed right after Router::new() before .with_state(...)
    txt = txt.replace("Router::new().merge(crate::v3_enterprise::v3_routes())", "Router::new()")
    txt = txt.replace("Router::new().merge(backend_rust::v3_enterprise::v3_routes())", "Router::new()")

    # Place .merge(...) AFTER .with_state(...) where the router state type becomes ()
    if "backend-rust" in rel and "v3_enterprise::v3_routes()" not in txt:
        txt = re.sub(
            r"(\.with_state\([^\)]+\))",
            r"\1.merge(crate::v3_enterprise::v3_routes())",
            txt,
            count=1,
        )
    elif "src-tauri" in rel and "backend_rust" in txt and "v3_routes()" not in txt:
        txt = re.sub(
            r"(\.with_state\([^\)]+\))",
            r"\1.merge(backend_rust::v3_enterprise::v3_routes())",
            txt,
            count=1,
        )

    if txt != orig:
        p.write_text(txt, encoding="utf-8", newline="\n")
        print(f"Fixed router state ordering in {rel}")
