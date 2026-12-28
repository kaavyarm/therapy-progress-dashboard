// Small dependency-free charts: hover, arrow keys and a data table for each.
const NS = "http://www.w3.org/2000/svg";
const svgEl = (tag, attrs, parent) => {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (parent) parent.append(n);
  return n;
};
const el = (tag, text, parent, cls) => {
  const n = document.createElement(tag);
  if (text != null) n.textContent = text;
  if (cls) n.className = cls;
  if (parent) parent.append(n);
  return n;
};
// Tops that split into four whole, easy-to-read steps
const niceMax = (v) => {
  if (v <= 4) return 4;
  const p = 10 ** Math.floor(Math.log10(v));
  return [1.2, 1.6, 2, 2.4, 3.2, 4, 6, 8, 12].map((m) => Math.round(m * p)).find((m) => m >= v && m % 4 === 0);
};

// type "line" or "stack". A null value leaves a gap in a line.
export function draw(root, { type, labels, series, format = (v) => v.toLocaleString("en-US"), max, title, tickEvery }) {
  root.replaceChildren();
  const color = (i) => `var(--s${i + 1})`;
  if (series.length > 1) {
    const legend = el("div", null, root, "legend");
    series.forEach((s, i) => {
      const item = el("span", null, legend);
      const key = el("i", null, item, type === "line" ? "line" : "");
      key.style.background = color(i);
      item.append(s.name);
    });
  }
  const plot = el("div", null, root, "plot");
  const W = Math.max(320, plot.clientWidth || 880), H = 260, L = 48, R = 14, T = 10, B = 28;
  const totals = labels.map((_, j) => series.reduce((sum, s) => sum + (s.values[j] ?? 0), 0));
  const top = max ?? niceMax(type === "stack" ? Math.max(...totals) : Math.max(...series.flatMap((s) => s.values.map((v) => v ?? 0))));
  const band = (W - L - R) / labels.length;
  const x = (j) => L + band * (j + 0.5);
  const y = (v) => T + (H - T - B) * (1 - v / top);
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", tabindex: 0, "aria-label": `${title}. Use the arrow keys to read values, or open the table below.` }, plot);

  for (let i = 0; i <= 4; i++) {
    const v = (top * i) / 4;
    svgEl("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: "var(--grid)" }, svg);
    svgEl("text", { x: L - 8, y: y(v) + 4, "text-anchor": "end" }, svg).textContent = format(v);
  }
  const step = tickEvery ?? Math.ceil(labels.length / Math.max(3, Math.floor((W - L) / 85)));
  labels.forEach((label, j) => {
    if (j % step === 0) svgEl("text", { x: x(j), y: H - 8, "text-anchor": "middle" }, svg).textContent = label;
  });
  const cross = svgEl("line", { y1: T, y2: H - B, stroke: "var(--muted)", visibility: "hidden" }, svg);

  const bars = [];
  if (type === "line") {
    series.forEach((s, i) => {
      let d = "", pen = false, last = -1;
      s.values.forEach((v, j) => {
        if (v == null) { pen = false; return; }
        d += `${pen ? "L" : "M"}${x(j).toFixed(1)},${y(v).toFixed(1)}`;
        pen = true; last = j;
      });
      svgEl("path", { d, fill: "none", stroke: color(i), "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }, svg);
      if (last >= 0) svgEl("circle", { cx: x(last), cy: y(s.values[last]), r: 4, fill: color(i), stroke: "var(--surface)", "stroke-width": 2 }, svg);
    });
  } else {
    const w = Math.min(24, band - 4);
    labels.forEach((_, j) => {
      const g = svgEl("g", {}, svg);
      bars.push(g);
      let base = 0;
      const drawn = series.map((s, i) => [s.values[j] ?? 0, i]).filter(([v]) => v > 0);
      drawn.forEach(([v, i], k) => {
        const y0 = y(base) - (k ? 2 : 0), y1 = y(base + v), h = Math.max(1, y0 - y1);
        const r = k === drawn.length - 1 ? Math.min(4, h) : 0, l = x(j) - w / 2;
        svgEl("path", { fill: color(i), d: `M${l},${y1 + h}V${y1 + r}Q${l},${y1} ${l + r},${y1}H${l + w - r}Q${l + w},${y1} ${l + w},${y1 + r}V${y1 + h}Z` }, g);
        base += v;
      });
    });
  }

  const tip = el("div", null, plot, "tip");
  tip.hidden = true;
  let at = labels.length - 1;
  const show = (j) => {
    at = Math.max(0, Math.min(labels.length - 1, j));
    tip.replaceChildren();
    el("div", labels[at], tip);
    series.forEach((s, i) => {
      const row = el("div", null, tip);
      el("i", null, row).style.background = color(i);
      el("b", s.values[at] == null ? "No data" : format(s.values[at]), row);
      row.append(s.name);
    });
    tip.hidden = false;
    if (type === "line") {
      cross.setAttribute("x1", x(at)); cross.setAttribute("x2", x(at)); cross.setAttribute("visibility", "visible");
    }
    bars.forEach((g, k) => g.setAttribute("opacity", k === at ? 1 : 0.55));
    const px = (x(at) / W) * plot.clientWidth;
    tip.style.left = `${Math.max(0, px > plot.clientWidth / 2 ? px - tip.offsetWidth - 12 : px + 12)}px`;
  };
  const hide = () => { tip.hidden = true; cross.setAttribute("visibility", "hidden"); bars.forEach((g) => g.removeAttribute("opacity")); };
  svg.addEventListener("pointermove", (e) => {
    const box = svg.getBoundingClientRect();
    show(Math.floor((((e.clientX - box.left) / box.width) * W - L) / band));
  });
  svg.addEventListener("pointerleave", hide);
  svg.addEventListener("focus", () => show(at));
  svg.addEventListener("blur", hide);
  svg.addEventListener("keydown", (e) => {
    const move = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (move) { e.preventDefault(); show(at + move); }
  });

  const details = el("details", null, root);
  el("summary", "Show the numbers", details);
  const table = el("table", null, el("div", null, details, "scroll"));
  const head = el("tr", null, el("thead", null, table));
  el("th", "Period", head);
  series.forEach((s) => el("th", s.name, head));
  const body = el("tbody", null, table);
  labels.forEach((label, j) => {
    const row = el("tr", null, body);
    el("td", label, row);
    series.forEach((s) => el("td", s.values[j] == null ? "No data" : format(s.values[j]), row));
  });
}
