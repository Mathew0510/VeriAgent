import pathlib, re

svg_logo = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">
  <defs>
    <linearGradient id="vaGrad" x1="6" y1="6" x2="58" y2="58" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#4f46e5"/>
      <stop offset="100%" stop-color="#06b6d4"/>
    </linearGradient>
  </defs>
  <rect x="4" y="4" width="56" height="56" rx="16" fill="url(#vaGrad)"/>
  <path d="M32 13L47 19.5V31.5C47 41.2 40.6 49.4 32 52C23.4 49.4 17 41.2 17 31.5V19.5L32 13Z" fill="#ffffff" fill-opacity="0.96"/>
  <path d="M25.5 32.5L30 37L39.5 26.5" stroke="#4f46e5" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="32" cy="19.5" r="2.2" fill="#06b6d4"/>
</svg>
"""

tsx_logo = """import React from "react";

export const VeriAgentLogo: React.FC<{ className?: string }> = ({ className = "h-8 w-8" }) => (
  <svg className={className} viewBox="0 0 64 64" fill="none" aria-label="VeriAgent Logo">
    <defs>
      <linearGradient id="vaHeaderGrad" x1="6" y1="6" x2="58" y2="58" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stopColor="#4f46e5" />
        <stop offset="100%" stopColor="#06b6d4" />
      </linearGradient>
    </defs>
    <rect x="4" y="4" width="56" height="56" rx="16" fill="url(#vaHeaderGrad)" />
    <path d="M32 13L47 19.5V31.5C47 41.2 40.6 49.4 32 52C23.4 49.4 17 41.2 17 31.5V19.5L32 13Z" fill="#ffffff" fillOpacity="0.96" />
    <path d="M25.5 32.5L30 37L39.5 26.5" stroke="#4f46e5" strokeWidth="3.6" strokeLinecap="round" strokeLinejoin="round" />
    <circle cx="32" cy="19.5" r="2.2" fill="#06b6d4" />
  </svg>
);
"""

pub_dir = pathlib.Path("frontend-ui/public")
pub_dir.mkdir(parents=True, exist_ok=True)
(pub_dir / "veriagent-logo.svg").write_text(svg_logo, encoding="utf-8", newline="\n")

src_dir = pathlib.Path("frontend-ui/src")
(src_dir / "VeriAgentLogo.tsx").write_text(tsx_logo, encoding="utf-8", newline="\n")

# Replace the Globe icon in the header component with VeriAgentLogo
for p in sorted(src_dir.rglob("*.tsx")):
    if p.name in ("VeriAgentLogo.tsx", "ThemeController.tsx"):
        continue
    txt = p.read_text(encoding="utf-8")
    if re.search(r"<Globe\b", txt):
        rel_depth = len(p.relative_to(src_dir).parts) - 1
        imp_path = ("../" * rel_depth if rel_depth > 0 else "./") + "VeriAgentLogo"
        if "VeriAgentLogo" not in txt:
            txt = f'import {{ VeriAgentLogo }} from "{imp_path}";\n' + txt
        txt = re.sub(r"<Globe\b[^>]*/>", '<VeriAgentLogo className="h-8 w-8 shrink-0" />', txt, count=1)
        p.write_text(txt, encoding="utf-8", newline="\n")
        print(f"Replaced header Globe icon with VeriAgentLogo in {p}")

# Update index.html favicon + add instant startup splash pop-up for exe & web
idx_p = pathlib.Path("frontend-ui/index.html")
idx = idx_p.read_text(encoding="utf-8")
idx = re.sub(r'<link rel="icon"[^>]*>', '<link rel="icon" type="image/svg+xml" href="/veriagent-logo.svg" />', idx)
if "va-boot-splash" not in idx:
    splash = """<div id="va-boot-splash" style="position:fixed;inset:0;z-index:99999;display:flex;flex-direction:column;align-items:center;justify-content:center;background:#ffffff;color:#0f172a;font-family:system-ui,-apple-system,sans-serif;transition:opacity 0.35s ease,transform 0.35s ease;">
  <div style="padding:18px;border-radius:26px;background:linear-gradient(135deg,#eef2ff,#ecfeff);box-shadow:0 20px 45px -12px rgba(79,70,229,0.25);margin-bottom:18px;">
    <img src="/veriagent-logo.svg" alt="VeriAgent" style="width:76px;height:76px;display:block;" />
  </div>
  <div style="font-size:24px;font-weight:800;letter-spacing:-0.02em;">VeriAgent <span style="color:#4f46e5;">v2.0.1</span></div>
  <div style="font-size:13px;color:#475569;margin-top:6px;">Initializing Rust Axum Proxy &amp; Z3 QF_LIRA Guardrails...</div>
  <div style="width:220px;height:4px;background:#e2e8f0;border-radius:99px;overflow:hidden;margin-top:18px;">
    <div id="va-boot-bar" style="width:35%;height:100%;background:linear-gradient(90deg,#4f46e5,#06b6d4);border-radius:99px;transition:width 1.3s ease;"></div>
  </div>
</div>
<script>
  requestAnimationFrame(function(){ var b=document.getElementById("va-boot-bar"); if(b) b.style.width="100%"; });
  window.addEventListener("load", function(){
    setTimeout(function(){
      var s=document.getElementById("va-boot-splash");
      if(s){ s.style.opacity="0"; s.style.transform="scale(1.02)"; setTimeout(function(){ s.remove(); }, 380); }
    }, 1450);
  });
</script>
"""
    idx = idx.replace("<body>", "<body>\n" + splash, 1)
idx_p.write_text(idx, encoding="utf-8", newline="\n")
print("Updated index.html with favicon and startup splash pop-up.")
