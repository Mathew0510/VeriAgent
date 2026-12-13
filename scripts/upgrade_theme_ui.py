import pathlib

tsx = """import React, { useEffect, useState } from "react";

type ThemeMode = "light" | "dark";

export const ThemeController: React.FC = () => {
  const [theme, setTheme] = useState<ThemeMode>(() => {
    const saved = localStorage.getItem("veriagent_theme");
    return saved === "dark" ? "dark" : "light";
  });

  useEffect(() => {
    const root = document.documentElement;
    root.setAttribute("data-theme", theme);
    root.classList.toggle("dark", theme === "dark");
    localStorage.setItem("veriagent_theme", theme);
  }, [theme]);

  return (
    <aside className="va-theme-dock" aria-label="Theme and Guardrail Status">
      <span className="va-telemetry-pill">
        <span className="va-pulse-dot" />
        Z3 QF_LIRA • Guard Active
      </span>
      <button
        type="button"
        onClick={() => setTheme("light")}
        className={`va-mode-btn ${theme === "light" ? "active" : ""}`}
      >
        Light
      </button>
      <button
        type="button"
        onClick={() => setTheme("dark")}
        className={`va-mode-btn ${theme === "dark" ? "active" : ""}`}
      >
        Dark
      </button>
    </aside>
  );
};
"""
pathlib.Path("frontend-ui/src/ThemeController.tsx").write_text(tsx, encoding="utf-8", newline="\n")

main_p = pathlib.Path("frontend-ui/src/main.tsx")
main_txt = main_p.read_text(encoding="utf-8")
if "veriagent-theme.css" not in main_txt:
    main_txt = 'import "./veriagent-theme.css";\nimport { ThemeController } from "./ThemeController";\n' + main_txt
    main_txt = main_txt.replace("<App />", "<><ThemeController /><App /></>", 1)
    main_p.write_text(main_txt, encoding="utf-8", newline="\n")
print("Wired ThemeController into frontend-ui/src/main.tsx")
