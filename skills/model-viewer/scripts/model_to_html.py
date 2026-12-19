#!/usr/bin/env python3
"""Turn a semantic model saved as TMDL into one self-contained HTML page.

    python model_to_html.py PATH/TO/Name.SemanticModel [--out Name.model.html]

The page has a draggable diagram (facts in the middle, dimensions around),
a card per table, a searchable measure list grouped by display folder, and a
summary strip of counts. Everything is inline: no scripts, styles or fonts are
loaded from anywhere, so it opens offline.

It shows structure only. A partition's source text is never written to the
page, so rows typed into a table's definition cannot leak; the table is shown
with a note that it is defined inline.

It reads the model files and writes one HTML file. It prints the counts it
found so you can check them against the page. Standard library only
(uses tmdl_reader.py from this folder).
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tmdl_reader import classify_tables, load_model  # noqa: E402

TABLE_REF = re.compile(r"(?:'((?:[^']|'')+)'|\b([A-Za-z_]\w*))\s*\[")
MEASURE_REF = re.compile(r"(?<![\w'\]])\[([^\]]+)\]")


def build_data(model: dict) -> dict:
    kinds = classify_tables(model)
    names = {t["name"] for t in model["tables"]}
    home = {m["name"]: t["name"] for t in model["tables"] for m in t["measures"]}
    exprs = {m["name"]: m["expression"] for t in model["tables"] for m in t["measures"]}

    def tables_used(measure: str, seen: set[str]) -> set[str]:
        if measure in seen or measure not in exprs:
            return set()
        seen.add(measure)
        expr = exprs[measure]
        used = {(a or b).replace("''", "'") for a, b in TABLE_REF.findall(expr)} & names
        for ref in MEASURE_REF.findall(expr):
            used |= tables_used(ref, seen)
        return used

    tables = []
    for t in model["tables"]:
        tables.append({
            "name": t["name"], "kind": kinds[t["name"]], "hidden": t["hidden"], "description": t["description"],
            "storage": sorted({p["mode"] for p in t["partitions"] if p["mode"]}),
            "inline": any(p["has_inline_rows"] for p in t["partitions"]),
            "hierarchies": [h["name"] for h in t["hierarchies"]],
            "columns": [{"name": c["name"], "type": c["data_type"], "hidden": c["hidden"], "key": c["key"],
                         "description": c["description"], "calculated": bool(c["expression"])} for c in t["columns"]],
        })
    measures = [{"name": m["name"], "table": t["name"], "folder": m["folder"] or "(no folder)", "expression": m["expression"],
                 "format": m["format"], "description": m["description"], "hidden": m["hidden"],
                 "uses": sorted(tables_used(m["name"], set()))} for t in model["tables"] for m in t["measures"]]
    rels = [{"from": r["from_table"], "fromCol": r["from_column"], "to": r["to_table"], "toCol": r["to_column"], "active": r["active"],
             "both": r["both_directions"], "manyToMany": r["from_cardinality"] == "many" and r["to_cardinality"] == "many",
             "card": ("*" if r["from_cardinality"] == "many" else "1") + ":" + ("*" if r["to_cardinality"] == "many" else "1")} for r in model["relationships"]]
    roles = [{"name": r["name"], "tables": sorted(r["table_filters"])} for r in model["roles"]]
    summary = {
        "tables": len(tables), "columns": sum(len(t["columns"]) for t in tables), "measures": len(measures), "relationships": len(rels),
        "measuresWithoutDescription": sum(1 for m in measures if not m["description"]),
        "bidirectional": sum(1 for r in rels if r["both"]), "inactive": sum(1 for r in rels if not r["active"]),
        "manyToMany": sum(1 for r in rels if r["manyToMany"]), "roles": len(roles), "inlineTables": sum(1 for t in tables if t["inline"]),
    }
    return {"name": model["name"], "tables": tables, "measures": measures, "relationships": rels, "roles": roles, "summary": summary,
            "files": model["files"], "generated": dt.datetime.now().strftime("%Y-%m-%d %H:%M")}


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__ - model</title>
<style>
:root{--bg:#f7f7f5;--panel:#fff;--ink:#1c1c1a;--mute:#6b6b66;--line:#8a8a84;--edge:#d6d6d0;--fact:#e8f0fb;--dim:#fff;--date:#eef7ea;--hot:#b3261e;--both:#b3261e;--pick:#ffe9a8}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--panel:#222220;--ink:#ecece6;--mute:#a2a29a;--line:#8f8f88;--edge:#3a3a36;--fact:#1f2c40;--dim:#262624;--date:#22301f;--hot:#ff8a80;--both:#ff8a80;--pick:#5a4a12}}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,Segoe UI,Arial,sans-serif;background:var(--bg);color:var(--ink)}
header{padding:12px 16px;border-bottom:1px solid var(--edge)}h1{font-size:18px;margin:0 0 8px}
.strip{display:flex;flex-wrap:wrap;gap:6px 18px;color:var(--mute)}.strip b{color:var(--ink)}
.tools{display:flex;gap:8px;align-items:center;margin-top:10px}input,select{font:inherit;padding:5px 8px;border:1px solid var(--edge);border-radius:6px;background:var(--panel);color:var(--ink)}
main{display:grid;grid-template-columns:minmax(0,1fr) 340px;height:calc(100vh - 132px);min-height:420px}
#canvas{position:relative;overflow:auto;border-right:1px solid var(--edge)}svg{position:absolute;left:0;top:0;pointer-events:none}
.t{position:absolute;width:172px;border:1px solid var(--line);border-radius:8px;background:var(--dim);cursor:grab;user-select:none;box-shadow:0 1px 2px rgba(0,0,0,.08)}
.t.fact{background:var(--fact)}.t.date{background:var(--date)}.t.picked{outline:3px solid var(--pick)}.t.dimmed{opacity:.28}
.t h3{margin:0;padding:6px 8px;font-size:13px;display:flex;justify-content:space-between;gap:6px}.t h3 small{font-weight:400;color:var(--mute)}
.t ul{margin:0;padding:0 8px 6px;list-style:none;font-size:12px;max-height:150px;overflow:hidden}.t li.h{color:var(--mute)}.t.collapsed ul{display:none}
aside{overflow:auto;padding:12px 14px;background:var(--panel)}aside h2{font-size:14px;margin:14px 0 6px}aside h2:first-child{margin-top:0}
.m{padding:3px 0;cursor:pointer}.m:hover{text-decoration:underline}.folder{color:var(--mute);font-size:12px;margin-top:8px;text-transform:uppercase;letter-spacing:.04em}
pre{white-space:pre-wrap;background:var(--bg);padding:8px;border-radius:6px;font:12px/1.4 ui-monospace,Consolas,monospace}
table.c{width:100%;border-collapse:collapse;font-size:12px}table.c td{padding:3px 4px;border-bottom:1px solid var(--edge);vertical-align:top}.hid{color:var(--mute)}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--mute);margin-top:8px}.legend svg{position:static;vertical-align:middle}
footer{padding:8px 16px;font-size:12px;color:var(--mute);border-top:1px solid var(--edge)}
@media (max-width:820px){main{grid-template-columns:1fr;height:auto}#canvas{height:60vh;border-right:0;border-bottom:1px solid var(--edge)}}
</style></head><body>
<header><h1>__TITLE__</h1><div class="strip" id="strip"></div>
<div class="tools"><input id="q" type="search" placeholder="Search tables, columns, measures" size="34"><select id="focus"><option value="">All tables</option></select></div>
<div class="legend">
<span><svg width="44" height="10"><line x1="2" y1="5" x2="42" y2="5" stroke="currentColor" stroke-width="1.5"/></svg> active</span>
<span><svg width="44" height="10"><line x1="2" y1="5" x2="42" y2="5" stroke="currentColor" stroke-width="1.5" stroke-dasharray="6 5"/></svg> inactive</span>
<span><svg width="44" height="10"><line x1="2" y1="5" x2="42" y2="5" stroke="var(--both)" stroke-width="3.5"/></svg> filters both ways</span>
<span><svg width="44" height="10"><line x1="2" y1="5" x2="42" y2="5" stroke="var(--both)" stroke-width="3.5" stroke-dasharray="2 4"/></svg> many-to-many</span>
</div></header>
<main><div id="canvas"><svg id="lines"></svg></div><aside id="side"></aside></main>
<footer id="foot"></footer>
<script id="model" type="application/json">__DATA__</script>
<script>
const M=JSON.parse(document.getElementById('model').textContent),S=M.summary,$=s=>document.querySelector(s);
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
$('#strip').innerHTML=[['Tables',S.tables],['Columns',S.columns],['Measures',S.measures],['Relationships',S.relationships],['Measures without a description',S.measuresWithoutDescription],['Filter both ways',S.bidirectional],['Inactive',S.inactive],['Many-to-many',S.manyToMany],['Security roles',S.roles],['Tables defined inline',S.inlineTables]].map(([k,v])=>`<span>${k}: <b>${v}</b></span>`).join('');
$('#foot').textContent=`Generated ${M.generated} from ${M.files.length} files: ${M.files.join(', ')}. Structure only; no data rows are included.`;
const canvas=$('#canvas'),svg=$('#lines'),pos={},big=M.tables.length>40;
const facts=M.tables.filter(t=>t.kind==='fact'),others=M.tables.filter(t=>t.kind!=='fact');
const W=Math.max(900,220*Math.ceil(Math.sqrt(M.tables.length))+300),H=Math.max(640,W*0.72),cx=W/2-86,cy=H/2-60;
function ring(list,rx,ry){list.forEach((t,i)=>{const a=2*Math.PI*i/Math.max(list.length,1)-Math.PI/2;pos[t.name]={x:list.length===1&&rx<200?cx:cx+rx*Math.cos(a),y:list.length===1&&rx<200?cy:cy+ry*Math.sin(a)}})}
ring(facts,facts.length>1?Math.min(170,60*facts.length):0,facts.length>1?Math.min(120,45*facts.length):0);ring(others,W/2-130,H/2-100);
svg.setAttribute('width',W);svg.setAttribute('height',H);
const els={};
M.tables.forEach(t=>{const d=document.createElement('div');d.className='t '+(t.kind==='fact'?'fact':t.kind==='date'?'date':'')+(big?' collapsed':'');d.style.left=pos[t.name].x+'px';d.style.top=pos[t.name].y+'px';
 d.innerHTML=`<h3><span>${esc(t.name)}</span><small>${esc(t.kind)}${t.inline?' · inline':''}</small></h3><ul>${t.columns.slice(0,8).map(c=>`<li class="${c.hidden?'h':''}">${c.key?'🔑 ':''}${esc(c.name)}</li>`).join('')}${t.columns.length>8?`<li class="h">+${t.columns.length-8} more</li>`:''}</ul>`;
 let drag=null;d.addEventListener('pointerdown',e=>{drag={x:e.clientX-pos[t.name].x,y:e.clientY-pos[t.name].y,moved:false};d.setPointerCapture(e.pointerId)});
 d.addEventListener('pointermove',e=>{if(!drag)return;drag.moved=true;pos[t.name]={x:Math.max(0,e.clientX-drag.x),y:Math.max(0,e.clientY-drag.y)};d.style.left=pos[t.name].x+'px';d.style.top=pos[t.name].y+'px';draw()});
 d.addEventListener('pointerup',()=>{if(drag&&!drag.moved)showTable(t.name);drag=null});canvas.appendChild(d);els[t.name]=d});
function draw(){let out='<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="context-stroke"/></marker></defs>';
 const seen={};M.relationships.forEach(r=>{const a=els[r.from],b=els[r.to];if(!a||!b)return;const key=[r.from,r.to].sort().join('|');const n=seen[key]=(seen[key]||0)+1;
  const x1=pos[r.from].x+86,y1=pos[r.from].y+a.offsetHeight/2,x2=pos[r.to].x+86,y2=pos[r.to].y+b.offsetHeight/2,off=(n-1)*26,mx=(x1+x2)/2+off,my=(y1+y2)/2+off;
  const hot=r.both||r.manyToMany,dash=r.manyToMany?'2 4':(!r.active?'6 5':'');
  out+=`<path d="M${x1} ${y1} Q${mx} ${my} ${x2} ${y2}" fill="none" stroke="${hot?'var(--both)':'var(--line)'}" stroke-width="${hot?3.5:1.5}" ${dash?`stroke-dasharray="${dash}"`:''} marker-end="url(#a)" ${r.both?'marker-start="url(#a)"':''} data-rel="${r.active?'active':'inactive'}${r.both?' both':''}${r.manyToMany?' many-to-many':''}"/>`;
  out+=`<text x="${(x1+2*mx+x2)/4}" y="${(y1+2*my+y2)/4-4}" font-size="11" fill="${hot?'var(--both)':'var(--mute)'}" text-anchor="middle">${r.card}${r.active?'':' inactive'}${r.both?' both ways':''}</text>`});
 svg.innerHTML=out}
function pick(names){Object.entries(els).forEach(([n,e])=>{e.classList.toggle('picked',names.includes(n))})}
function showTable(name){const t=M.tables.find(x=>x.name===name);pick([name]);const rs=M.relationships.filter(r=>r.from===name||r.to===name);
 $('#side').innerHTML=`<h2>${esc(t.name)} <small class="hid">${esc(t.kind)}${t.hidden?' · hidden':''}</small></h2>${t.description?`<p>${esc(t.description)}</p>`:''}
 <p class="hid">Storage: ${esc(t.storage.join(', ')||'not stated')}${t.inline?'. Defined inline in the model; its rows are not shown here.':''}</p>
 <table class="c">${t.columns.map(c=>`<tr class="${c.hidden?'hid':''}"><td>${c.key?'🔑 ':''}${esc(c.name)}${c.calculated?' <i>(calculated)</i>':''}${c.hidden?' <i>(hidden)</i>':''}</td><td>${esc(c.type)}</td><td>${esc(c.description)}</td></tr>`).join('')}</table>
 <h2>Relationships</h2>${rs.map(r=>`<div>${esc(r.from)}[${esc(r.fromCol)}] → ${esc(r.to)}[${esc(r.toCol)}] <span class="hid">${r.card}${r.active?'':', inactive'}${r.both?', filters both ways':''}</span></div>`).join('')||'<p class="hid">None</p>'}
 <p><a href="#" id="back">← measures</a></p>`;$('#back').onclick=e=>{e.preventDefault();listMeasures()}}
function showMeasure(name){const m=M.measures.find(x=>x.name===name);pick(m.uses);
 $('#side').innerHTML=`<h2>${esc(m.name)}</h2><p class="hid">In ${esc(m.table)} · folder ${esc(m.folder)} · format ${esc(m.format||'none')}</p><p>${esc(m.description)||'<span class="hid">No description</span>'}</p><pre>${esc(m.expression)}</pre><p class="hid">Reads: ${esc(m.uses.join(', ')||'no tables directly')}</p><p><a href="#" id="back">← measures</a></p>`;$('#back').onclick=e=>{e.preventDefault();listMeasures()}}
function listMeasures(){pick([]);const q=$('#q').value.trim().toLowerCase(),by={};M.measures.filter(m=>!q||m.name.toLowerCase().includes(q)||m.expression.toLowerCase().includes(q)).forEach(m=>(by[m.folder]=by[m.folder]||[]).push(m));
 const roles=M.roles.length?`<h2>Security roles</h2>${M.roles.map(r=>`<div>${esc(r.name)} <span class="hid">${r.tables.length?'filters '+esc(r.tables.join(', ')):'no row filter'}</span></div>`).join('')}`:'';
 $('#side').innerHTML=`<h2>Measures (${M.measures.length})</h2>`+(Object.keys(by).sort().map(f=>`<div class="folder">${esc(f)}</div>`+by[f].map(m=>`<div class="m" data-m="${esc(m.name)}">${esc(m.name)}${m.description?'':' <span class="hid">· no description</span>'}</div>`).join('')).join('')||'<p class="hid">No measures match.</p>')+roles;
 document.querySelectorAll('.m').forEach(e=>e.onclick=()=>showMeasure(e.dataset.m))}
function applyFilter(){const q=$('#q').value.trim().toLowerCase(),f=$('#focus').value;let keep=null;
 if(f){keep=new Set([f]);M.relationships.forEach(r=>{if(r.from===f)keep.add(r.to);if(r.to===f)keep.add(r.from)})}
 M.tables.forEach(t=>{const hit=!q||t.name.toLowerCase().includes(q)||t.columns.some(c=>c.name.toLowerCase().includes(q));els[t.name].classList.toggle('dimmed',!(hit&&(!keep||keep.has(t.name))))});listMeasures()}
facts.forEach(t=>{const o=document.createElement('option');o.value=t.name;o.textContent=t.name+' and its dimensions';$('#focus').appendChild(o)});
$('#q').oninput=applyFilter;$('#focus').onchange=applyFilter;draw();listMeasures();window.addEventListener('resize',draw);
</script></body></html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("model", type=Path, help="the .SemanticModel folder or its definition folder")
    parser.add_argument("--out", type=Path, help="HTML file to write (default: <model name>.model.html beside the model)")
    args = parser.parse_args()
    model = load_model(args.model)
    data = build_data(model)
    out = args.out or (Path.cwd() / f"{model['name']}.model.html")
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    out.write_text(PAGE.replace("__TITLE__", html.escape(model["name"])).replace("__DATA__", payload), encoding="utf-8")
    s = data["summary"]
    print(f"Wrote {out}")
    print(f"From the files: {s['tables']} tables, {s['columns']} columns, {s['measures']} measures, {s['relationships']} relationships "
          f"({s['inactive']} inactive, {s['bidirectional']} filter both ways, {s['manyToMany']} many-to-many), {s['roles']} security roles")
    inline = [t["name"] for t in data["tables"] if t["inline"]]
    if inline:
        print(f"Defined inline, rows left out of the page: {', '.join(inline)}")
    print("Open the page and check these counts against its summary strip before sharing it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
