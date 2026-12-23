let CLOUD, PUBS, BY_SLUG;
const WORD_COLORS = ["#97D4E9", "#9DB4FF", "#40B4E5", "#FF5A5F", "#F2A900", "#ffffff", "#2EC4B6"];
let state = { slug: null, mode: "pubs" };
let lastFocused = null;
const dlg = document.getElementById("dlg");

function sizeFor(w, maxW, H){ return 24 + (w / maxW) * (0.11 * H); }

function drawCloud(){
  const svg = document.getElementById("cloud");
  const W = svg.clientWidth || 800, H = svg.clientHeight || 500;
  const maxW = Math.max(...CLOUD.map(k => k.weight));
  svg.innerHTML = "";
  if (!window.d3 || !d3.layout || !d3.layout.cloud){ showListView(true); return; }
  const words = CLOUD.map(k => ({
    text: k.display_name, slug: k.slug, count: k.paper_count,
    size: sizeFor(k.weight, maxW, H),
    fill: WORD_COLORS[Math.floor(Math.random()*WORD_COLORS.length)],
  }));
  d3.layout.cloud().size([W, H]).words(words).padding(8)
    .rotate(() => 0).font("Open Sans, sans-serif").fontSize(d => d.size)
    .on("end", render).start();

  function render(placed){
    const NS = "http://www.w3.org/2000/svg";
    const g = document.createElementNS(NS, "g");
    g.setAttribute("transform", `translate(${W/2},${H/2})`);
    placed.forEach(d => {
      const t = document.createElementNS(NS, "text");
      t.textContent = d.text;
      t.setAttribute("transform", `translate(${d.x},${d.y})`);
      t.setAttribute("text-anchor", "middle");
      t.setAttribute("font-size", d.size);
      t.setAttribute("font-weight", "700");
      t.setAttribute("font-family", "Open Sans, sans-serif");
      t.setAttribute("fill", d.fill);
      t.setAttribute("tabindex", "0");
      t.setAttribute("role", "button");
      t.setAttribute("aria-label", `${d.text}, ${d.count} publication${d.count===1?"":"s"}`);
      const open = () => openModal(d.slug, t);
      t.addEventListener("click", open);
      t.addEventListener("keydown", e => { if (e.key==="Enter"||e.key===" "){ e.preventDefault(); open(); }});
      g.appendChild(t);
    });
    svg.appendChild(g);
  }
}

function buildList(){
  const grid = document.getElementById("kwgrid"); grid.innerHTML = "";
  CLOUD.slice().sort((a,b)=> b.paper_count-a.paper_count || a.display_name.localeCompare(b.display_name))
    .forEach(k => {
      const b = document.createElement("button");
      b.className = "kwbtn";
      b.innerHTML = `<span>${k.display_name}</span><span class="n">${k.paper_count}</span>`;
      b.setAttribute("aria-label", `${k.display_name}, ${k.paper_count} publications`);
      b.addEventListener("click", () => openModal(k.slug, b));
      grid.appendChild(b);
    });
}
function showListView(on){
  document.getElementById("list").classList.toggle("on", on);
  document.getElementById("cloud").style.display = on ? "none" : "block";
  document.getElementById("segList").setAttribute("aria-pressed", String(on));
  document.getElementById("segCloud").setAttribute("aria-pressed", String(!on));
}

function authorLine(a){ const n=a.map(x=>x.name); return n.length<=3?n.join(", "):n.slice(0,3).join(", ")+", et al."; }
function pubsView(k){
  const items = k.publication_dois.map(d=>PUBS[d]).filter(Boolean).sort((a,b)=>b.year-a.year);
  return `<ul class="pubs">`+items.map(p=>`<li><div class="pt"><a href="${p.url}" target="_blank" rel="noopener">${p.title}</a></div>
    <div class="pmeta">${authorLine(p.authors)} &middot; ${p.year} &middot; <em>${p.source}</em></div></li>`).join("")+`</ul>`;
}
function chartView(k){
  const ys = Object.keys(k.per_year).map(Number); const y0=Math.min(...ys), y1=Math.max(...ys);
  const span=[]; for(let y=y0;y<=y1;y++) span.push(y);
  const vals=span.map(y=>k.per_year[y]||0), maxV=Math.max(...vals,1);
  const cols=span.map((y,i)=>`<div class="col"><div class="v">${vals[i]||""}</div>
    <div class="track"><div class="fill" style="height:${(vals[i]/maxV*100).toFixed(1)}%"></div></div>
    <div class="yr">${String(y).slice(2)}</div></div>`).join("");
  const alt=span.map((y,i)=>`${y}: ${vals[i]}`).join("; ");
  return `<div class="chart" role="img" aria-label="Publications per year. ${alt}">${cols}</div>
    <p class="pmeta">Publications per year mentioning this keyword.</p><p class="visually-hidden">${alt}</p>`;
}
function renderBody(){
  const k = BY_SLUG[state.slug];
  document.getElementById("tabPubs").setAttribute("aria-selected", String(state.mode==="pubs"));
  document.getElementById("tabYear").setAttribute("aria-selected", String(state.mode==="year"));
  document.getElementById("mBody").innerHTML = state.mode==="pubs" ? pubsView(k) : chartView(k);
}
function openModal(slug, trigger){
  state.slug=slug; state.mode="pubs"; lastFocused=trigger||document.activeElement;
  const k=BY_SLUG[slug];
  document.getElementById("mTerm").textContent=k.display_name;
  document.getElementById("mCount").textContent=`${k.paper_count} publication${k.paper_count===1?"":"s"}`;
  renderBody();
  dlg.showModal();                 // native: focus trap + ESC + inert background
}
function closeModal(){ if (dlg.open) dlg.close(); }

document.getElementById("mClose").addEventListener("click", closeModal);
dlg.addEventListener("click", e => { if (e.target === dlg) closeModal(); });  // backdrop click
dlg.addEventListener("close", () => { if (lastFocused && lastFocused.focus) lastFocused.focus(); });
document.getElementById("tabPubs").addEventListener("click", ()=>{ state.mode="pubs"; renderBody(); });
document.getElementById("tabYear").addEventListener("click", ()=>{ state.mode="year"; renderBody(); });
document.getElementById("segCloud").addEventListener("click", ()=>showListView(false));
document.getElementById("segList").addEventListener("click", ()=>showListView(true));

const TOP_N = 150;   // cap for a legible full-screen cloud

async function init(){
  const [c, p] = await Promise.all([
    fetch("data/output/wordcloud.json"),
    fetch("data/output/publications.json"),
  ]);
  const excluded = new Set((window.EXCLUDE_KEYWORDS || []).map(t => t.trim().toLowerCase()));
  const all = (await c.json()).keywords.filter(k => !excluded.has(k.display_name.toLowerCase()));
  PUBS = await p.json();
  CLOUD = all.sort((a, b) => b.paper_count - a.paper_count).slice(0, TOP_N);
  BY_SLUG = Object.fromEntries(CLOUD.map(k => [k.slug, k]));
  buildList();
  drawCloud();
}
window.addEventListener("load", init);
let rt; window.addEventListener("resize", ()=>{ clearTimeout(rt); rt=setTimeout(drawCloud, 250); });
