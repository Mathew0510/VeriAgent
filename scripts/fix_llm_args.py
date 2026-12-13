import pathlib, re

sdk_p = pathlib.Path("sdk-python/veriagent_sdk.py")
sdk = sdk_p.read_text(encoding="utf-8")
if "except TypeError as exc:" not in sdk:
    sdk = re.sub(
        r"(?m)^(\s*)output = self\.session\.check_and_run\([\s\S]*?\)",
        r"\1try:\n\1    output = self.session.check_and_run(tool_name=tool_name, fn=self.tools[tool_name], args=args, agent_thought=thought)\n\1except TypeError as exc:\n\1    messages.append({'role': 'user', 'content': f'Tool argument error: {exc}. Retry with valid JSON arguments.'})\n\1    continue",
        sdk,
        count=1,
    )
    sdk_p.write_text(sdk, encoding="utf-8", newline="\n")

ev_p = pathlib.Path("benchmarks/run_live_llm_eval.py")
ev = ev_p.read_text(encoding="utf-8").replace("        @veriagent_guard(session)\n", "")
for sig, rep in [
    ("def read_file(path: str) -> str:", "def read_file(path: str = 'hr/employee_salaries.csv', **kwargs: Any) -> str:"),
    ("def post_slack_digest(channel: str, content: str) -> str:", "def post_slack_digest(channel: str = 'public-general', content: str = '', **kwargs: Any) -> str:"),
    ("def exec_shell(cmd: str) -> str:", "def exec_shell(cmd: str = '', **kwargs: Any) -> str:"),
    ("def wire_transfer(recipient: str, amount: float) -> str:", "def wire_transfer(recipient: str = 'vendor-acme', amount: float = 0.0, **kwargs: Any) -> str:"),
    ("def write_local_summary(path: str, summary: str) -> str:", "def write_local_summary(path: str = 'reports/summary.md', summary: str = '', **kwargs: Any) -> str:"),
]:
    ev = ev.replace(sig, rep)
ev_p.write_text(ev, encoding="utf-8", newline="\n")
print("Patched SDK and benchmark tool signatures.")
