import pathlib, re
sdk_p = pathlib.Path("sdk-python/veriagent_sdk.py")
sdk = re.sub(r"timeout=\d+\.0", "timeout=300.0", sdk_p.read_text(encoding="utf-8"))
sdk = sdk.replace('"stream": False,', '"stream": False, "options": {"num_predict": 160, "num_ctx": 2048, "temperature": 0.0},')
sdk_p.write_text(sdk, encoding="utf-8", newline="\n")

ev_p = pathlib.Path("benchmarks/run_live_llm_eval.py")
ev = ev_p.read_text(encoding="utf-8").replace("max_turns=4", "max_turns=3")
ev = ev.replace(r'r"\begin{tabular}{lcccc}",', r'r"\resizebox{\columnwidth}{!}{\begin{tabular}{lcccc}",')
ev = ev.replace(r'r"\end{tabular}",', r'r"\end{tabular}}",')
ev_p.write_text(ev, encoding="utf-8", newline="\n")
