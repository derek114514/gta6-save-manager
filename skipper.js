// skipper.js - GTA VI Save Manager's bridge to 0x000NULL/gta6-save-editor (MIT): runs the editor's own save core
// (savecore.js + wbsign.js) and story skip (storyskip.js + storyflow.json) on ONE story container and prints JSON.
// It is started by the manager inside Node's permission sandbox with read access only, so it never writes a file:
// the manager writes the bytes this prints (base64) after the user confirms.
//
//   node --permission --allow-fs-read=... skipper.js info  <lib dir> <version dir>
//   node --permission --allow-fs-read=... skipper.js plan  <lib dir> <version dir> <action json>
//   node --permission --allow-fs-read=... skipper.js build <lib dir> <version dir> <action json>
//
// action = { kind: 'chapter', n: 1..5 } | { kind: 'end', ending: 'A'|'B' } | { kind: 'mission', node: 'A03CE927' }
//          plus passTarget: true to also deliver the target's result (a mission that starts by itself), labelPrefix.
// The choice of skip / rewind / complete follows the editor page's Missions tab.
'use strict';
const fs = require('fs'), path = require('path');
const [cmd, lib, vdir, actionJson] = process.argv.slice(2);
const out = o => process.stdout.write(JSON.stringify(o));
try {
  global.WBSIGN = require(path.join(lib, 'wbsign.js'));
  const C = require(path.join(lib, 'savecore.js')), K = require(path.join(lib, 'storyskip.js'));
  const G = K.load(JSON.parse(fs.readFileSync(path.join(lib, 'storyflow.json'), 'utf8')));
  const hex = h => (h >>> 0).toString(16).padStart(8, '0');
  const open = () => C.openContainer(new Uint8Array(fs.readFileSync(path.join(vdir, '0'))), new Uint8Array(fs.readFileSync(path.join(vdir, '1'))));
  const c = open();
  if (c.kind !== 'story' || !c.jsav) throw new Error('not a story save');
  const texts = Object.fromEntries(c.jsav.entries.map(e => [hex(e.hash), e.text]));
  const untitled = t => !t || /^[0-9a-f]{8}$/i.test(t);
  const nodeOf = x => G.byNode.get(typeof x === 'number' ? x : parseInt(x, 16));
  const selfStarter = ids => { const m = ids.map(nodeOf).find(m => m && m.selfStart); return m ? { node: m.node, title: m.title } : null; };

  // where the story is: the editor's storyWhere (the FlowChapterN holder in progress, else the last chapter completed + 1)
  const where = (S, rows) => {
    const Ch = G.chapters, has = h => S.tokens.has(parseInt(h, 16)), on = Ch.filter(x => S.active.has(parseInt(x.holder, 16))).pop();
    const next = rows.filter(r => r.step !== null && r.state === 'on offer').sort((a, b) => a.order - b.order)[0];
    if (has(Ch[4].completeToken)) return { ch: 6, next: next ? next.title : null };
    return { ch: on ? on.n : Math.min(5, 1 + Math.max(0, ...Ch.filter(x => has(x.completeToken)).map(x => x.n))), next: next ? next.title : null };
  };
  const rowsOf = t => K.missions(G, t).map(m => ({ ...m, step: m.inChain ? m.order : null }));

  if (cmd === 'info') {
    const rows = rowsOf(texts), S = K.read(G, texts), w = where(S, rows);
    const startDone = new Set((G.start ? G.start.completions : []).map(([c]) => c));
    out({
      ok: true, label: c.label, slot: c.slot, where: w,
      chapters: G.chapters.map(x => ({ n: x.n, title: x.title, self: selfStarter(G.chain[x.firstStep].ids) })),
      missions: rows.filter(m => !untitled(m.title)).map(m => ({
        node: m.node, title: m.title, chapter: m.chapter, state: m.state, story: m.inChain || m.kind === 'storymission',
        kind: m.kind, self: !!(nodeOf(m.node) || {}).selfStart,
        canBack: m.state === 'done' && (m.inChain || m.kind === 'storymission') && !!G.start && !startDone.has((nodeOf(m.node) || {}).name),
      })),
    });
  } else {
    const a = JSON.parse(actionJson), o = { ending: a.ending === 'B' ? 'B' : 'A', dropAhead: true };
    const rows = rowsOf(texts), w = where(K.read(G, texts), rows);
    let r, how, self = null;
    if (a.kind === 'end') { r = K.skip(G, texts, 'end', o); how = 'skip'; }
    else if (a.kind === 'chapter') {
      const n = +a.n, target = 'chapter ' + n, first = selfStarter(G.chain[G.chapters[n - 1].firstStep].ids);
      if (n > w.ch || (n === 1 && w.ch === 1)) {
        how = 'skip';
        // the chapter's first mission starts by itself: "skip past it" also delivers its result, as the page offers
        if (a.passTarget && first) r = K.skip(G, texts, first.node, { ...o, passTarget: true });
        else { r = K.skip(G, texts, target, o); self = first; }
      } else { r = K.rewind(G, texts, target, o); how = 'rewind'; }
    } else if (a.kind === 'mission') {
      const m = rows.find(x => x.node === a.node);
      if (!m) throw new Error('unknown mission ' + a.node);
      if (m.state === 'done') { r = K.rewind(G, texts, m.node, o); how = 'rewind'; }
      else if (m.state === 'on offer') {
        r = K.complete(G, texts, m.node, parseInt(m.node, 16) === G.finalMission && o.ending === 'B' ? 1 : 0, o); how = 'complete';
      } else if (m.state === 'cut off') throw new Error(`${m.title} can no longer happen in this save`);
      else { r = K.skip(G, texts, m.node, { ...o, passTarget: !!a.passTarget }); how = 'skip'; self = a.passTarget ? null : selfStarter([m.node]); }
    } else throw new Error('unknown action');

    const R = r.report, after = { ...texts, ...r.texts };
    const problems = K.verify(G, after, texts);
    if (problems.length) throw new Error('the skipped story does not pass the checks: ' + problems.slice(0, 4).join('; '));
    const rowsAfter = rowsOf(after), wAfter = where(K.read(G, after), rowsAfter);
    let label = R.label;
    if (a.labelPrefix) label = label.replace(/^\(Autosave\)/, '(' + a.labelPrefix + ')');
    const res = {
      ok: true, how, self, changed: Object.keys(r.texts).length, label,
      passes: R.passes.map(p => p.title || p.node), storyPct: R.storyPct, totalPct: R.totalPct, cash: R.cash || 0,
      whereBefore: w, whereAfter: wAfter, onOffer: rowsAfter.filter(m => m.state === 'on offer' && !untitled(m.title)).map(m => m.title),
      completionsAdded: R.completionsAdded.length, completionsRemoved: R.completionsRemoved.length,
    };
    if (cmd === 'build' && res.changed) {
      const b = open();
      for (const e of b.jsav.entries) { const t = r.texts[hex(e.hash)]; if (t !== undefined) e.text = t; }
      b.newLabel = label; b.newCompletion = R.headerPct; b.newTime = Math.floor(Date.now() / 1000);
      b.newMenuWord = K.menuWord(G, new DataView(b.b0.buffer, b.b0.byteOffset).getUint32(0x154, true), R).word;
      const built = C.buildContainer(b), back = C.openContainer(built.b0, built.b1);
      const t2 = Object.fromEntries(back.jsav.entries.map(e => [hex(e.hash), e.text]));
      for (const [h, s] of Object.entries(r.texts)) if (t2[h] !== s) throw new Error('the rebuilt save does not read back (block ' + h + ')');
      if (K.verify(G, t2, texts).length) throw new Error('the rebuilt save does not pass the checks');
      res.b0 = Buffer.from(built.b0).toString('base64'); res.b1 = Buffer.from(built.b1).toString('base64');
    }
    out(res);
  }
} catch (e) {
  out({ ok: false, error: String((e && e.message) || e) });
}
