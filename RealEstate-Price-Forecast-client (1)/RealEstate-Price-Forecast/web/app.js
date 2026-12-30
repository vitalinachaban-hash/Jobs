const fmt = (x) => Math.round(x).toLocaleString("uk-UA").replace(/ /g, " ") + " $";
let FEATS = [];

async function init() {
  const meta = await (await fetch("/api/meta")).json();
  FEATS = meta.features;
  document.getElementById("form").innerHTML = FEATS.map((f) =>
    `<label>${f.label}<input type="number" step="any" id="f_${f.name}" min="${f.min}" max="${f.max}" value="${f.default}"></label>`
  ).join("");
  document.getElementById("go").onclick = run;
}

function payload() {
  const o = {};
  for (const f of FEATS) o[f.name] = parseFloat(document.getElementById("f_" + f.name).value);
  return o;
}

function bars(items) {
  const m = Math.max(...items.map((i) => Math.abs(i.delta_usd)), 1);
  return items.map((i) => {
    const w = (Math.abs(i.delta_usd) / m) * 50, up = i.delta_usd >= 0;
    const style = up ? `left:50%;width:${w}%;background:var(--up)` : `left:${50 - w}%;width:${w}%;background:var(--down)`;
    return `<div class="bar"><span>${i.label}</span><div class="track"><div class="fill" style="${style}"></div></div>` +
      `<span>${up ? "+" : "−"}${fmt(Math.abs(i.delta_usd))}</span></div>`;
  }).join("");
}

async function run() {
  const btn = document.getElementById("go");
  btn.disabled = true;
  const body = JSON.stringify(payload());
  const opts = { method: "POST", headers: { "Content-Type": "application/json" }, body };
  const r = await fetch("/api/predict", opts);
  if (!r.ok) { alert("Некоректні дані: " + (await r.text())); btn.disabled = false; return; }
  const d = await r.json();
  document.getElementById("result").hidden = false;
  document.getElementById("price").textContent = fmt(d.prediction.price_usd);
  document.getElementById("range").textContent =
    `80 % інтервал: ${fmt(d.prediction.low_usd)} – ${fmt(d.prediction.high_usd)} · типовий квартал: ${fmt(d.typical_usd)}`;
  document.getElementById("bars").innerHTML = bars(d.contributions);
  const box = document.getElementById("explain");
  box.textContent = "";
  const e = await fetch("/api/explain", opts);
  const reader = e.body.getReader(), dec = new TextDecoder();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    const parts = buf.split("\n\n");
    buf = parts.pop();
    for (const p of parts) {
      if (p.startsWith("data: ")) box.textContent += JSON.parse(p.slice(6));
    }
  }
  btn.disabled = false;
  document.body.dataset.done = "1";
}
init().then(() => {
  const q = new URLSearchParams(location.search);       // ?demo=1&поле=значення — для знімків екрана та презентацій
  if (!q.has("demo")) return;
  if (q.get("mode") === "full") { const r = document.querySelector("input[value=full]"); if (r) { r.checked = true; r.onchange(); } }
  q.forEach((v, k) => { const el = document.getElementById("f_" + k); if (el) el.value = v; });
  run();
});
