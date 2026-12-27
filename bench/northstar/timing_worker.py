"""Serve exactly one cold request and its repeats using frozen evaluators."""

from contextlib import nullcontext
from datetime import date
import sys
from time import monotonic_ns as now

from history_trace import pack
from logibra_bridge import driver, digest, Stopped, Translation
from python_model import Index, read, edits, receipt
from python_search import request
from python_worker import native
from zen_graph import decode, encode, UnsupportedGraph


def point(d, mask):
    day, price = d["days"][0], d["prices"][0]
    return [f'{d["id"]}-{day}-{price}-{mask}', day, price, mask]


class Version:
    def __init__(self, job, side, indexed, minimal, engine):
        source = job["sources"][side]
        self.d = d = job["domain"]
        self.indexed = indexed
        if len(d["flags"]) != 6 or len(job["sources"]) != 2:
            raise ValueError("wrong review domain")
        self.header = dict(side=side, versions=[s["version"] for s in job["sources"]])
        if not minimal:
            component = dict(job, method="python" if indexed else "logibra")
            self.header["assignment"] = digest(component)
        if indexed or minimal:
            self.model = read(source, True, d["flags"] + d["fixed"])
        else:
            self.adapter = Translation(component, side, self.header["assignment"])
            self.header["mapping"] = self.adapter.key
            self.model = self.adapter.model
        self.rows = {r.id: r for stage in self.model.stages for r in stage}
        if indexed or not minimal:
            self.index = Index(self.model)
        if indexed and not minimal:
            self.header["eligible"] = [[r.id, list(r.requires), r.conclusion]
                                       for r in self.rows.values()
                                       if r.covers(d["prices"][0], date.fromisoformat(d["days"][0]))]
        self.decision = engine.create_decision(encode(source["graph"])) if engine else None

    def run(self, mask, ask, minimal, stats):
        tick = now()
        item = dict(self.header, point=point(self.d, mask))
        req = request(self.model, self.d, item["point"])
        observed = None
        if self.decision is not None:
            observed, raw = native(self.decision, self.model, req, trace=not minimal)
            stats["zen_ns"] = now() - tick
            if not minimal:
                tick = now()
                guards = {}
                item.update(trace=pack(raw, guards), guards=guards)
                stats["pack_ns"] = now() - tick
        tick = now()
        if self.indexed:
            hits = self.index.evaluate(self.model.point(req))
        elif minimal:
            hits = observed
        else:
            query, eligible = self.adapter.translate(req)
            stats["translate_ns"] = now() - tick
            tick = now()
            meta, wire = ask(query)
            hits, state = self.adapter.project(meta, eligible)
            stats.update(cpu_us=meta["cpu_us"], work=meta["work"], wire_bytes=len(wire))
            item.update(wire=wire.decode(), work=meta["work"])
        stats["derive_ns"] = now() - tick
        if observed is not None and hits != observed:
            raise ValueError("source derivation differs")
        tick = now()
        claim = receipt(self.rows, hits, self.d, mask, explain=not minimal)
        item.update(claim=claim)
        stats["receipt_ns"] = now() - tick
        if not minimal:
            if not self.indexed and state != claim["state"]:
                raise ValueError("projection differs")
            tick = now()
            table = {mask: claim}
            for diff in range(1, 32):
                target = mask ^ diff
                req = request(self.model, self.d, point(self.d, target))
                rows = self.index.evaluate(self.model.point(req))
                table[target] = receipt(self.rows, rows, self.d, target, False)
            claim.update(edits(table, mask, 5))
            stats.update(edits_ns=now() - tick, edit_candidates=len(table) - 1)
        return item


def serve(exe):
    stream = sys.stdin.buffer
    start = now()
    job, method, mask = decode(stream.readline())
    indexed, minimal = method.endswith("python"), method.startswith("minimal-")
    engine = None
    if method.startswith("zen-") or method == "minimal-zen":
        import zen
        engine = zen.ZenEngine()
    models = []
    with nullcontext() if indexed or minimal else driver(exe) as ask:
        while True:
            stats, items = [], []
            setup_ns = now() - start
            try:
                for side in (0, 1):
                    tick = now()
                    if len(models) == side:
                        models.append(Version(job, side, indexed, minimal, engine))
                    phase = dict(prepare_ns=now() - tick)
                    stats.append(phase)
                    items.append(models[side].run(mask, ask, minimal, phase))
                    phase["total_ns"] = now() - tick
                result = dict(status="complete")
            except Stopped as exc:
                result = dict(status=exc.status, detail=exc.report)
            except (UnsupportedGraph, ValueError, OverflowError, MemoryError) as exc:
                status = {UnsupportedGraph: "unsupported", OverflowError: "work_refusal",
                          MemoryError: "memory_limit"}.get(type(exc), "invalid_input")
                result = dict(status=status, detail=str(exc))
            tick = now()
            data = encode(items)
            result.update(export_ns=now() - tick, phases=stats, setup_ns=setup_ns)
            print(encode(result), data, sep="\n", flush=True)
            if result["status"] != "complete" or stream.readline() != b"repeat\n":
                return
            start = now()


if __name__ == "__main__":
    print("ready", flush=True)
    serve(sys.argv[1])
