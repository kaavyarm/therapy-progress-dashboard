// A small dependency-free line chart with hover, arrow keys and a data table.
const NS = "http://www.w3.org/2000/svg";
const svgEl = (tag, attrs, parent) => {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (parent) parent.append(n);
  return n;
};
export const el = (tag, text, parent, cls) => {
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

export function table(root, head, rows) {
  const details = el("details", null, root);
  el("summary", "Show the numbers", details);
  const t = el("table", null, el("div", null, details, "scroll"));
  const hr = el("tr", null, el("thead", null, t));
  head.forEach((h) => el("th", h, hr));
  const body = el("tbody", null, t);
  rows.forEach((r) => {
    const tr = el("tr", null, body);
    r.forEach((c) => el("td", c, tr));
  });
}

// A null value leaves a gap. "marks" are point labels: { series, index, text, below }.
export function lineChart(root, { labels, series, marks = [], format = (v) => v.toLocaleString("en-US"), max, title, height = 300 }) {
  root.replaceChildren();
  const color = (i) => `var(--s${i + 1})`;
  if (series.length > 1) {
    const legend = el("div", null, root, "legend");
    series.forEach((s, i) => {
      const item = el("span", null, legend);
      el("i", null, item).style.background = color(i);
      item.append(s.name);
    });
  }
  const plot = el("div", null, root, "plot");
  const W = Math.max(300, plot.clientWidth), H = height, L = 50, R = 16, T = 26, B = 30;
  const top = max ?? niceMax(Math.max(...series.flatMap((s) => s.values.map((v) => v ?? 0))));
  const band = (W - L - R) / labels.length;
  const x = (j) => L + band * (j + 0.5);
  const y = (v) => T + (H - T - B) * (1 - v / top);
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", tabindex: 0, "aria-label": `${title}. Use the arrow keys to read values, or open the table below.` }, plot);
  for (let i = 0; i <= 4; i++) {
    const v = (top * i) / 4;
    svgEl("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), class: i ? "grid" : "base" }, svg);
    svgEl("text", { x: L - 10, y: y(v) + 4, "text-anchor": "end" }, svg).textContent = format(v);
  }
  const step = Math.ceil(labels.length / Math.max(3, Math.floor((W - L) / 95)));
  labels.forEach((label, j) => {
    if (j % step === 0) svgEl("text", { x: x(j), y: H - 8, "text-anchor": "middle" }, svg).textContent = label;
  });
  const cross = svgEl("line", { y1: T, y2: H - B, class: "cross", visibility: "hidden" }, svg);
  // First series is the subject, so draw it last, on top
  [...series.keys()].reverse().forEach((i) => {
    let d = "", pen = false, last = -1;
    series[i].values.forEach((v, j) => {
      if (v == null) { pen = false; return; }
      d += `${pen ? "L" : "M"}${x(j).toFixed(1)},${y(v).toFixed(1)}`;
      pen = true; last = j;
    });
    svgEl("path", { d, class: `line line${i + 1}`, stroke: color(i) }, svg);
    if (last >= 0 && i === 0) svgEl("circle", { cx: x(last), cy: y(series[i].values[last]), r: 5, fill: color(i), class: "dot" }, svg);
  });
  for (const m of marks) {
    const v = series[m.series].values[m.index];
    if (v == null) continue;
    const anchor = x(m.index) > W - 70 ? "end" : x(m.index) < L + 40 ? "start" : "middle";
    svgEl("text", { x: x(m.index), y: y(v) + (m.below ? 28 : -12), "text-anchor": anchor, class: "mark" }, svg).textContent = m.text;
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
    cross.setAttribute("x1", x(at)); cross.setAttribute("x2", x(at)); cross.setAttribute("visibility", "visible");
    const px = (x(at) / W) * plot.clientWidth;
    tip.style.left = `${Math.max(0, px > plot.clientWidth / 2 ? px - tip.offsetWidth - 12 : px + 12)}px`;
  };
  const hide = () => { tip.hidden = true; cross.setAttribute("visibility", "hidden"); };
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
  table(root, ["Period", ...series.map((s) => s.name)], labels.map((l, j) => [l, ...series.map((s) => (s.values[j] == null ? "No data" : format(s.values[j])))]));
}
