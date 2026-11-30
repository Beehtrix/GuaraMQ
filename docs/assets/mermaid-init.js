// Renders ```mermaid diagrams, following the page theme.
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.esm.min.mjs";

const sources = [...document.querySelectorAll("pre.mermaid")].map((el) => [el, el.textContent]);

async function draw() {
  const dark = document.documentElement.getAttribute("data-theme") === "dark";
  mermaid.initialize({ startOnLoad: false, theme: dark ? "dark" : "neutral", securityLevel: "strict" });
  for (const [el, src] of sources) {
    el.removeAttribute("data-processed");
    el.textContent = src;
  }
  await mermaid.run({ nodes: sources.map(([el]) => el) });
}

draw();
document.addEventListener("gmq-theme", draw);
