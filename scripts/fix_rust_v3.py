import pathlib, re

# 1. Fix E0502 borrow conflict in backend-rust/src/v3_enterprise.rs
v3_p = pathlib.Path("backend-rust/src/v3_enterprise.rs")
v3_txt = v3_p.read_text(encoding="utf-8")
old_rate = """    // 2. Tool Rate Limit Check
    let count = s.tool_counts.entry(req.tool_name.clone()).or_insert(0);
    *count += 1;
    if *count > s.policy.max_calls_per_tool {"""
new_rate = """    // 2. Tool Rate Limit Check
    let max_calls = s.policy.max_calls_per_tool;
    let current_count = {
        let count = s.tool_counts.entry(req.tool_name.clone()).or_insert(0);
        *count += 1;
        *count
    };
    if current_count > max_calls {"""
v3_txt = v3_txt.replace(old_rate, new_rate).replace("*count, s.policy.max_calls_per_tool", "current_count, max_calls")
v3_p.write_text(v3_txt, encoding="utf-8", newline="\n")

# 2. Fix E0308 Axum router state ordering in backend-rust/src/lib.rs
lib_p = pathlib.Path("backend-rust/src/lib.rs")
lib_txt = lib_p.read_text(encoding="utf-8")
lib_txt = lib_txt.replace("Router::new().merge(crate::v3_enterprise::v3_routes())", "Router::new()")
if "v3_enterprise::v3_routes()" not in lib_txt:
    lib_txt = re.sub(
        r"(\.with_state\([^\)]+\))",
        r"\1.merge(crate::v3_enterprise::v3_routes())",
        lib_txt,
        count=1,
    )
lib_p.write_text(lib_txt, encoding="utf-8", newline="\n")
print("Patched v3_enterprise.rs and lib.rs successfully.")
