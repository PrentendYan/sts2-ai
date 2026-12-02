# -*- coding: utf-8 -*-
"""Human-watchable views of a recorded trace (sts2ai.trace_rec): one self-contained HTML file and one plain-text
step list per trace.

  python -m sts2ai.trace_html OUT_DIR TRACE.jsonl [TRACE.jsonl ...]
writes OUT_DIR/<seed>_replay.html (no external resources; step through the run with buttons, arrow keys or the
floor selector; floor overview with map path, HP curve, deck / relic changes) and OUT_DIR/<seed>_steps.txt
(one line per command, in player words, e.g. "Act 1 floor 7 (Elite: Byrdonis), turn 2: play Bash on Byrdonis").
Every trace-derived string is HTML-escaped (esc) before it is placed in the page.
"""

import html
import json
import os
import sys


def _disambiguate(r):
    """Add '(n of m)' to the target of a card / potion when several enemies share its name (older traces lack it)."""
    tgt = (r.get("cmd") or {}).get("args", {}).get("target_index")
    ens = (r.get("st") or {}).get("enemies") or []
    a = r.get("a") or ""
    if tgt is None or not ens or a.endswith(")"):
        return
    name = next((e["name"] for e in ens if e.get("i") == tgt), None)
    same = [e.get("i") for e in ens if e.get("name") == name]
    if name and len(same) > 1 and a.endswith(" on " + name):
        r["a"] = a + " (%d of %d)" % (same.index(tgt) + 1, len(same))


def load(path):
    lines = [json.loads(l) for l in open(path)]
    hdr = lines[0]["header"]
    rows = [l for l in lines[1:] if "cmd" in l]
    for r in rows:
        _disambiguate(r)
    end = next((l for l in lines if "end" in l), {})
    return hdr, rows, end


def room_labels(rows):
    """(act, floor) -> label such as 'Elite: Byrdonis' or 'Event: Neow', from the first visible state there."""
    lab = {}
    for r in rows:
        k = (r.get("act"), r.get("floor"))
        if k[0] is None:
            continue
        st = r.get("st") or {}
        room = r.get("room") or "?"
        cur = lab.get(k)
        if st.get("enemies") and (cur is None or ":" not in cur):
            names = []
            for e in st["enemies"]:
                if e["name"] not in names:
                    names.append(e["name"])
            lab[k] = "%s: %s" % (room, ", ".join(names))
        elif st.get("event") and cur is None:
            lab[k] = "%s: %s" % (room, st["event"])
        elif cur is None and room != "Map":
            lab[k] = room
    return lab


def step_lines(hdr, rows, end):
    lab = room_labels(rows)
    out = [
        "Seed %s | %s | Ascension %s | game %s | checkpoint %s"
        % (
            hdr.get("seed"),
            hdr.get("character"),
            hdr.get("ascension"),
            hdr.get("game_version"),
            os.path.basename(str(hdr.get("checkpoint"))),
        ),
        "Start a seeded run: Custom Run, character %s, ascension %s, seed %s, no modifiers."
        % (hdr.get("character"), hdr.get("ascension"), hdr.get("seed")),
        "Each line is one click / command. Lines marked [rejected] were refused by the game and change nothing.",
        "",
    ]
    n = 0
    for r in rows[1:]:
        k = (r.get("act"), r.get("floor"))
        where = "Act %s floor %s" % k
        if r.get("dec") == "map_select":
            where += " (map)"
        elif lab.get(k):
            where += " (%s)" % lab[k]
        st = r.get("st") or {}
        if r.get("dec") == "combat_play":
            where += ", turn %s" % st.get("turn")
        n += 1
        out.append(
            "%4d. %s: %s%s"
            % (n, where, r.get("a"), " [rejected]" if r.get("err") else "")
        )
    out.append("")
    out.append(
        "Result: %s"
        % (
            "VICTORY"
            if end.get("end", {}).get("victory")
            else json.dumps(end.get("end"))
        )
    )
    return "\n".join(out) + "\n"


VIEW_JS = r"""
const D = JSON.parse(document.getElementById('data').textContent);
const rows = D.rows, H = D.header;
let cur = 0;
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// all markup below is built from esc()-escaped trace strings and fixed tags
const render = (el, markup) => el.replaceChildren(document.createRange().createContextualFragment(markup));
const $ = id => document.getElementById(id);
// carry the last known deck forward (rows store the deck only when it changed)
let deck = [];
for (const r of rows) { if (r.deck) deck = r.deck; r._deck = deck; }
// floors: first row of every (act, floor) after the start
const floors = [];
rows.forEach((r, i) => {
  if (r.act == null) return;
  const k = r.act + '-' + r.floor;
  if (!floors.length || floors[floors.length - 1].k !== k) floors.push({k, act: r.act, floor: r.floor, first: i});
});
floors.forEach((f, j) => { f.last = (j + 1 < floors.length ? floors[j + 1].first : rows.length) - 1; });
function label(f) {
  for (let i = f.first; i <= f.last; i++) {
    const st = rows[i].st || {};
    if (st.enemies && st.enemies.length) return rows[i].room + ': ' + [...new Set(st.enemies.map(e => e.name))].join(', ');
    if (st.event) return rows[i].room + ': ' + st.event;
  }
  for (let i = f.first; i <= f.last; i++) if (rows[i].room && rows[i].room !== 'Map') return rows[i].room;
  return rows[f.first].room || '';
}
function diff(a, b) {
  const c = {}; for (const x of a) c[x] = (c[x] || 0) + 1;
  const add = []; for (const x of b) { if (c[x]) c[x]--; else add.push(x); }
  const rem = []; for (const x in c) for (let k = 0; k < c[x]; k++) rem.push(x);
  return [add, rem];
}
floors.forEach(f => {
  f.label = label(f);
  const nextRow = f.last + 1 < rows.length ? rows[f.last + 1] : null;
  const pa = rows[f.first].p || {}, pb = (nextRow ? nextRow.p : (D.final && D.final.p)) || pa;
  f.hp0 = pa.hp; f.hp1 = pb.hp; f.max = pb.max_hp; f.gold = pb.gold;
  const db = nextRow ? nextRow._deck : (D.final ? D.final.deck : rows[f.first]._deck);
  [f.cadd, f.crem] = diff(rows[f.first]._deck || [], db || []);
  [f.radd] = diff(pa.relics || [], pb.relics || []);
  const prev = rows[f.first - 1];
  f.path = (prev && prev.dec === 'map_select') ? prev.a.replace(/^go to /, '') : '';
});
function svgHp() {
  const W = 900, Hh = 160, n = floors.length, mx = Math.max(...floors.map(f => f.max || 1));
  const x = i => 30 + i * (W - 40) / Math.max(n - 1, 1), y = v => Hh - 20 - (v || 0) * (Hh - 40) / mx;
  let p = '', q = '';
  floors.forEach((f, i) => { p += (i ? 'L' : 'M') + x(i) + ',' + y(f.hp1); q += (i ? 'L' : 'M') + x(i) + ',' + y(f.max); });
  const dots = floors.map((f, i) => `<circle cx="${x(i)}" cy="${y(f.hp1)}" r="3" class="dot" data-f="${i}"><title>${esc('Act ' + f.act + ' floor ' + f.floor + ' ' + f.label + ': HP ' + f.hp1 + '/' + f.max)}</title></circle>`).join('');
  const acts = floors.map((f, i) => (i && f.act !== floors[i - 1].act) ? `<line x1="${x(i) - 4}" x2="${x(i) - 4}" y1="10" y2="${Hh - 20}" class="actline"/><text x="${x(i)}" y="20" class="small">Act ${esc(f.act)}</text>` : '').join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${Hh}" width="100%"><path d="${q}" class="maxhp"/><path d="${p}" class="hp"/>${acts}${dots}<text x="30" y="${Hh - 4}" class="small">HP after each floor (dashed: max HP); click a dot to jump</text></svg>`;
}
function overview() {
  let t = '<table class="ov"><tr><th>Act</th><th>Floor</th><th>Room</th><th>Map choice</th><th>HP in &rarr; out</th><th>Gold</th><th>Deck changes</th><th>Relics gained</th></tr>';
  floors.forEach((f, i) => {
    const dc = f.cadd.map(c => '<span class="add">+' + esc(c) + '</span>').concat(f.crem.map(c => '<span class="rem">-' + esc(c) + '</span>')).join(' ');
    t += `<tr class="ovr" data-f="${i}"><td>${esc(f.act)}</td><td>${esc(f.floor)}</td><td>${esc(f.label)}</td><td>${esc(f.path)}</td><td>${esc(f.hp0)} &rarr; ${esc(f.hp1)} / ${esc(f.max)}</td><td>${esc(f.gold)}</td><td>${dc}</td><td>${esc(f.radd.join(', '))}</td></tr>`;
  });
  return t + '</table>';
}
const list = (xs, cls) => (xs || []).map(x => `<span class="${cls || 'chip'}">${esc(x)}</span>`).join(' ');
function show(i) {
  cur = Math.max(0, Math.min(rows.length - 1, i));
  const r = rows[cur], st = r.st || {}, p = r.p || {};
  const fi = floors.findIndex(f => cur >= f.first && cur <= f.last);
  $('floorsel').value = fi;
  let h = `<div class="pos">Step ${cur} / ${rows.length - 1} &middot; Act ${esc(r.act ?? '-')} floor ${esc(r.floor ?? '-')} &middot; ${esc(fi >= 0 ? floors[fi].label : '')} &middot; decision: ${esc(r.dec || 'start')}</div>`;
  if (r.p) h += `<div class="pl">HP <b>${esc(p.hp)}/${esc(p.max_hp)}</b> &middot; block ${esc(p.block)} &middot; gold ${esc(p.gold)} &middot; relics: ${esc((p.relics || []).join(', '))} &middot; potions: ${esc((p.potions || []).join(', ') || 'none')}</div>`;
  if (r.dec === 'combat_play') {
    const pl = st.piles || {};
    h += `<div class="turn">Turn ${esc(st.turn)} &middot; energy ${esc(st.energy)} &middot; draw ${esc(pl.draw)} / discard ${esc(pl.discard)}${st.powers && st.powers.length ? ' &middot; powers: ' + esc(st.powers.join(', ')) : ''}</div>`;
    h += '<div class="enemies">' + (st.enemies || []).map(e => `<div class="enemy${e.hp <= 0 ? ' dead' : ''}"><b>${esc(e.name)}</b><br>HP ${esc(e.hp)}/${esc(e.max_hp)}${e.block ? ' &middot; block ' + esc(e.block) : ''}<br><span class="intent">${esc((e.intent || []).join(' + ') || '-')}</span>${e.powers && e.powers.length ? '<br><span class="small">' + esc(e.powers.join(', ')) + '</span>' : ''}</div>`).join('') + '</div>';
    h += '<div class="hand">Hand: ' + list(st.hand, 'card') + '</div>';
  } else if (st.options) {
    h += '<div class="opts">' + (st.event ? 'Event <b>' + esc(st.event) + '</b><br>' : '') + 'Offered: ' + list(st.options.map(o => Array.isArray(o) ? o.join(' / ') : o)) + (st.select ? ' (select ' + esc(st.select) + ')' : '') + '</div>';
  } else if (r.dec === 'shop') {
    h += '<div class="opts">Shop cards: ' + list(st.cards) + '<br>Relics: ' + list(st.relics) + '<br>Potions: ' + list(st.potions) + (st.removal != null ? '<br>Card removal: ' + esc(st.removal) + 'g' : '') + '</div>';
  }
  h += `<div class="act">Action: <b>${esc(r.a || '')}</b>${r.err ? ' <span class="rem">[rejected by the game, no effect]</span>' : ''}</div>`;
  h += '<details><summary>Deck (' + (r._deck || []).length + ')</summary>' + list(r._deck, 'card') + '</details>';
  h += '<div class="small">command: ' + esc(JSON.stringify(r.cmd)) + ' &middot; state hash ' + esc(r.h) + '</div>';
  render($('view'), h);
  document.querySelectorAll('.ovr').forEach(e => e.classList.toggle('curf', +e.dataset.f === fi));
}
render($('hdr'), `Seed <b>${esc(H.seed)}</b> &middot; ${esc(H.character)} &middot; Ascension ${esc(H.ascension)} &middot; game ${esc(H.game_version)} &middot; checkpoint ${esc(String(H.checkpoint).split('/').pop())} &middot; result: <b>${D.victory ? 'VICTORY' : esc(JSON.stringify(D.result))}</b> &middot; ${rows.length - 1} commands, ${floors.length} floors`);
render($('hpsvg'), svgHp());
render($('overview'), overview());
const sel = $('floorsel');
render(sel, floors.map((f, i) => `<option value="${i}">Act ${esc(f.act)} floor ${esc(f.floor)}: ${esc(f.label)}</option>`).join(''));
sel.onchange = () => show(floors[+sel.value].first);
const floorIdx = () => floors.findIndex(f => cur >= f.first && cur <= f.last);
$('prev').onclick = () => show(cur - 1);
$('next').onclick = () => show(cur + 1);
$('pfl').onclick = () => { const fi = floorIdx(); show(fi > 0 ? floors[fi - 1].first : 0); };
$('nfl').onclick = () => { const fi = floorIdx(); show(fi + 1 < floors.length ? floors[fi + 1].first : rows.length - 1); };
document.addEventListener('keydown', e => { if (e.target.tagName === 'SELECT') return; if (e.key === 'ArrowLeft') show(cur - 1); if (e.key === 'ArrowRight') show(cur + 1); if (e.key === 'PageUp') $('pfl').click(); if (e.key === 'PageDown') $('nfl').click(); });
document.addEventListener('click', e => { const t = e.target.closest('[data-f]'); if (t) { show(floors[+t.dataset.f].first); window.scrollTo(0, $('viewer').offsetTop); } });
show(1);
"""

CSS = """
body{font-family:system-ui,Segoe UI,Arial,sans-serif;margin:16px;background:#f7f7f5;color:#222}
h1{font-size:20px;margin:0 0 6px} .small{font-size:12px;color:#666}
.hp{fill:none;stroke:#c0392b;stroke-width:2}.maxhp{fill:none;stroke:#bbb;stroke-width:1.5;stroke-dasharray:4 3}
.dot{fill:#c0392b;cursor:pointer}.actline{stroke:#999;stroke-dasharray:2 3}
#viewer{position:sticky;top:0;background:#fff;border:1px solid #ccc;border-radius:6px;padding:10px;margin:10px 0;z-index:2}
.ctl button,.ctl select{font-size:14px;margin-right:6px;padding:4px 10px}
.pos{font-weight:600;margin:8px 0 4px}.pl,.turn{margin:3px 0}
.enemies{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0}.enemy{border:1px solid #d99;background:#fff5f5;border-radius:5px;padding:5px 9px;min-width:140px}
.enemy.dead{opacity:.4}.intent{color:#a33}
.card,.chip{display:inline-block;border:1px solid #aac;background:#eef;border-radius:4px;padding:1px 6px;margin:2px;font-size:13px}
.act{margin:8px 0;font-size:16px;background:#fffbe6;border-left:4px solid #e6b800;padding:5px 8px}
.add{color:#1a7f37}.rem{color:#b42318}
table.ov{border-collapse:collapse;font-size:13px;width:100%;background:#fff}
table.ov td,table.ov th{border:1px solid #ddd;padding:3px 6px;text-align:left}
tr.ovr{cursor:pointer} tr.ovr:hover{background:#f0f4ff} tr.curf{background:#fff3c4}
"""


def build_html(hdr, rows, end):
    keep = []
    for r in rows:
        keep.append(
            {
                x: r[x]
                for x in (
                    "s",
                    "act",
                    "floor",
                    "room",
                    "dec",
                    "cmd",
                    "h",
                    "p",
                    "deck",
                    "st",
                    "a",
                    "err",
                )
                if x in r
            }
        )
    e = end.get("end") or {}
    data = {
        "header": hdr,
        "rows": keep,
        "victory": bool(e.get("victory")),
        "final": end.get("final"),
        "result": {k: e.get(k) for k in ("status", "depth", "act", "end_kind")},
    }
    blob = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    title = "StS2 %s A%s seed %s" % (
        hdr.get("character"),
        hdr.get("ascension"),
        hdr.get("seed"),
    )
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'><title>%s</title><style>%s</style></head><body>"
        "<h1>%s - policy replay</h1><div id='hdr'></div>"
        "<div id='hpsvg'></div>"
        "<div id='viewer'><div class='ctl'><button id='pfl'>&laquo; floor</button><button id='prev'>&lsaquo; prev</button>"
        "<button id='next'>next &rsaquo;</button><button id='nfl'>floor &raquo;</button><select id='floorsel'></select>"
        "<span class='small'>keys: left/right = step, PageUp/PageDown = floor</span></div><div id='view'></div></div>"
        "<h2>Floor overview</h2><div id='overview'></div>"
        "<script type='application/json' id='data'>%s</script><script>%s</script></body></html>"
        % (html.escape(title), CSS, html.escape(title), blob, VIEW_JS)
    )


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for p in sys.argv[2:]:
        hdr, rows, end = load(p)
        seed = hdr.get("seed")
        with open(os.path.join(out, "%s_replay.html" % seed), "w") as f:
            f.write(build_html(hdr, rows, end))
        with open(os.path.join(out, "%s_steps.txt" % seed), "w") as f:
            f.write(step_lines(hdr, rows, end))
        print(seed, len(rows))


if __name__ == "__main__":
    main()
