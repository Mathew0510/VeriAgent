import pathlib, re
for rel in ["benchmarks/results/ablation_table.tex", "benchmarks/results/live_llm_table.tex"]:
    p = pathlib.Path(rel)
    t = p.read_text(encoding="utf-8")
    if r"\resizebox" not in t:
        t = t.replace(r"\begin{tabular}", r"\resizebox{\columnwidth}{!}{\begin{tabular}").replace(r"\end{tabular}", r"\end{tabular}}")
        p.write_text(t, encoding="utf-8", newline="\n")

tex_p = pathlib.Path("paper/veriagent_ieee_manuscript.tex")
tex = re.sub(r"\\resizebox\{\\columnwidth\}\{!\}\{\\input\{([^}]+)\}\}", r"\\input{\1}", tex_p.read_text(encoding="utf-8"))
tex_p.write_text(tex, encoding="utf-8", newline="\n")
