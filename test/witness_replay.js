// Step 6.1. Replay only disagreements through the frozen engine's public
// operations. Double negation hides a dependent object from the raw witness
// walk. Canonicalization removes it before saturation, including It seeds.
// Check the unmodified replay too, so a different proof order cannot pass.
'use strict';

const tfl = require('../engine/tfl.js');
const readline = require('node:readline');

function protect(slot) {
  const t = slot.term;
  if (slot.sign !== '+' || t.type !== 'rel') return slot;
  const barrier = t.objects.findIndex(o => o.sign === '-' && !tfl.isFixedRef(o.term));
  const objects = t.objects.map((o, i) => {
    if (barrier < 0 || i < barrier) return protect(o);
    if (o.sign !== '+' || tfl.isFixedRef(o.term)) return o;
    return { ...o, term: tfl.Neg(tfl.Neg(o.term)) };
  });
  return { ...slot, term: tfl.Rel(t.head, objects) };
}

// Same size accounting as refuteSet. Preserve its absolute size cap even
// though the raw input acquired extra negation nodes.
function size(t) {
  switch (t.type) {
    case 'atom': return 1;
    case 'neg': return 1 + size(t.term);
    case 'compound': return 1 + t.elements.reduce((n, e) => n + size(e.term), 0);
    case 'rel': return 1 + size(t.head) + t.objects.reduce((n, o) => n + size(o.term), 0);
    case 'propterm': return 2 + size(t.inner);
    case 'prop': return size(t.subject.term) + size(t.predicate.term);
    default: throw new Error('unrecognized node');
  }
}

function replay(fn, args, scoped) {
  const premises = args[0];
  const opts = args[args.length - 1];
  function refute(entries) {
    if (!scoped) return tfl.refuteSet(entries, opts);
    const adjusted = entries.map(({ prop, rule }) => {
      const p = tfl.Prop(protect(prop.subject), protect(prop.predicate));
      if (!tfl.propEqUpTo(prop, p)) throw new Error('canonical input changed');
      return { prop: p, rule };
    });
    const largest = es => Math.max(...es.map(e => size(e.prop)));
    const cap = largest(entries) + (opts.slack || 8);
    const adjustedSize = largest(adjusted);
    const slack = cap - adjustedSize;
    // refuteSet reads zero as its default of eight. Its only size check
    // compares integer node counts with the cap, so half a node admits
    // exactly the same candidates as zero extra nodes.
    const options = { ...opts, slack: slack === 0 ? 0.5 : slack };
    if (Math.floor(adjustedSize + (options.slack || 8)) !== cap) {
      throw new Error('replay changed the size cutoff');
    }
    return tfl.refuteSet(adjusted, options);
  }
  if (fn === 'checkProgramConsistency') {
    const proof = refute(premises.map(prop => ({ prop, rule: 'fact' })));
    return proof.found ? { consistent: false, complete: false, proof }
                       : { consistent: true, complete: false };
  }
  if (fn !== 'checkArgument') throw new Error('unexpected operation');
  const entries = premises.map(prop => ({ prop, rule: 'premise' }));
  for (const verdict of ['valid', 'contradicted']) {
    const goal = verdict === 'valid' ? args[1] : tfl.contradictory(args[1]);
    const direct = tfl.derive(premises, goal, opts);
    if (direct.found) return { verdict, method: 'derivation', proof: direct };
    const proof = refute([...entries, { prop: tfl.contradictory(goal), rule: 'counterclaim' }]);
    if (proof.found) return { verdict, method: 'indirect', proof };
  }
  return { verdict: 'unknown', method: 'derivation' };
}

readline.createInterface({ input: process.stdin }).on('line', line => {
  const { fn, args } = JSON.parse(line);
  const ok = [replay(fn, args, false), replay(fn, args, true)];
  console.log(JSON.stringify({ ok }));
});
