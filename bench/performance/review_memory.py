"""Linux-only diagnostics for the Phase 40 partial-catalog peak."""
import json
from pathlib import Path
import select
import subprocess
from time import monotonic

import run
from bindings import replace
from common import encode, limits, require

HEAP = "_build/default/heap/measure.exe"


def build(root):
    folder = root/"heap"
    folder.mkdir(exist_ok=True)
    source = (root/"probe/probe.ml").read_text()
    # Collect separately to avoid perturbing the original executable.
    text = replace(source, "let live = (Gc.stat ()).live_words in",
                   """let st = Gc.stat () in
  Printf.eprintf "%d %d %d\\n%!" st.heap_words st.top_heap_words st.heap_chunks;
  let live = st.live_words in""")
    (folder/"measure.ml").write_text(text)
    (folder/"dune").write_text("(executable (name measure) (libraries tfl yojson unix))\n")
    subprocess.run(["dune", "build", *run.FLAGS, "heap/measure.exe"], cwd=root, timeout=600, check=True)
    segments = subprocess.check_output(["size", run.PROBE], cwd=root, text=True).splitlines()[1].split()
    return dict(heap=run.digest((root/HEAP).read_bytes()), text=int(segments[0]),
                data=int(segments[1]), bss=int(segments[2]))


def watch(root, data):
    # Observe only this child. Sample up to its first output, then drain
    # the pipe. The probe reads its own high-water mark before writing.
    start = monotonic()
    with subprocess.Popen([run.PROBE, "sample"], cwd=root, preexec_fn=limits, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        samples = []
        try:
            child.stdin.write(data)
            child.stdin.flush()
            status = Path("/proc")/str(child.pid)/"status"
            while not select.select([child.stdout], [], [], .002)[0]:
                if monotonic()-start >= 12:
                    raise subprocess.TimeoutExpired(child.args, 12)
                values = {k: int(v.split()[0]) for k, v in
                          (line.split(":", 1) for line in status.read_text().splitlines())
                          if k in ("VmRSS", "VmHWM", "RssAnon", "RssFile", "RssShmem")}
                if len(values) == 5:
                    samples.append(values)
            output, err = child.communicate(timeout=max(0, 12-(monotonic()-start)))
        except BaseException:
            child.kill()
            child.communicate()
            raise
    elapsed = (monotonic()-start)*1000
    require(samples and not err and child.returncode == 0, (child.returncode, err[:200]))
    high = max(samples, key=lambda r: r["VmRSS"])
    return output, elapsed, dict(samples=len(samples), high=high,
                                 anon_max=max(s["RssAnon"] for s in samples),
                                 file_max=max(s["RssFile"] for s in samples))


def schedule():
    for mode in ("external", "heap"):
        for group in range(6):
            order = ("reference", "control", "indexed", "delta")
            i = group//2
            order = order[i:]+order[:i]
            for name in order[::-1] if group%2 else order:
                yield dict(case="people-64", batch=1, mode=mode, build=name, pair=group)


def collect(work, emit):
    raw = (encode(dict(run.fixture("people", 64), batch=1))+"\n").encode()
    history = json.loads(run.committed(run.BASE, "bench/compare/results/scale.json"))
    target = next(r["samples"][0] for r in history["series"]
                  if (r["series"], r["n"], r["tool"]) == ("people", 64, "Logibra"))
    first = None
    for item in schedule():
        root = work/item["build"]
        if item["mode"] == "external":
            out, ms, diagnostic = watch(root, raw)
        else:
            start = monotonic()
            out, err = run.invoke(root, [HEAP, "sample"], raw, stderr_expected=True)
            ms = (monotonic()-start)*1000
            final, high, chunks = map(int, err.split())
            diagnostic = dict(final_words=final, high_words=high, chunks=chunks)
        sample = json.loads(out)
        outcome = run.validate("people", 64, target, sample)
        if first is None:
            first = sample["wire"]
        require(sample["wire"] == first, "different catalog proof")
        emit(dict(**item, diagnostic=diagnostic, process_ms=ms, outcome=outcome,
                  **{k: sample[k] for k in ("peak_kib", "live_words", "stages")}))
