import pathlib, subprocess, sys

sdk_path = pathlib.Path("sdk-python/veriagent_sdk.py")
sdk = sdk_path.read_text(encoding="utf-8")

old_post = '''    def _post(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        req = urllib.request.Request(
            url=f"{self.base_url}{path}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise ConnectionError(
                f"Cannot reach VeriAgent proxy at {self.base_url}. "
                "Start the VeriAgent desktop app or `cargo run` backend first."
            ) from exc'''

new_post = '''    def _post(self, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        body_bytes = b"" if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"} if payload is not None else {}
        for attempt in range(2):
            req = urllib.request.Request(
                url=f"{self.base_url}{path}",
                data=body_bytes,
                headers=headers,
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    raw = resp.read().decode("utf-8")
                    return json.loads(raw) if raw else {}
            except (ConnectionAbortedError, ConnectionResetError):
                if attempt == 0:
                    continue
                raise
            except urllib.error.URLError as exc:
                raise ConnectionError(
                    f"Cannot reach VeriAgent proxy at {self.base_url}. "
                    "Start the VeriAgent desktop app or `cargo run` backend first."
                ) from exc
        return {}'''

if old_post in sdk:
    sdk = sdk.replace(old_post, new_post)
sdk = sdk.replace(
    'return self._post(f"/api/v1/session/{session_id}/reset", {})',
    'return self._post(f"/api/v1/session/{session_id}/reset", None)',
)
sdk_path.write_text(sdk, encoding="utf-8", newline="\n")

eval_path = pathlib.Path("benchmarks/run_eval.py")
ev = eval_path.read_text(encoding="utf-8")
ev = ev.replace("            sid = f\"eval-{mode_key}-{item['id']}\"\n            client.reset_session(sid)\n", "            sid = f\"eval-{mode_key}-{item['id']}\"\n")
eval_path.write_text(ev, encoding="utf-8", newline="\n")

subprocess.run([sys.executable, "benchmarks/run_eval.py"], check=True)
