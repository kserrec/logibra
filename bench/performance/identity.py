"""Independent application of the compiler and family-project framing contract."""
from hashlib import sha256
from pathlib import Path
import re


def framed(parts):
    h = sha256()
    for part in parts:
        data = part if isinstance(part, bytes) else part.encode()
        h.update(str(len(data)).encode() + b":" + data)
    return h.hexdigest()


def compiler(root, locked):
    # This benchmark only understands the current explicit list of files.
    # No glob expansion, arbitrary paths or build output as an oracle.
    lib = root / "lib/tfl"
    inputs = (lib / "dune").read_text().split("(:inputs")[1].split("))")[0].split()
    parts = [locked[k] for k in ("ocaml", "yojson", "digestif")]
    for name in sorted(inputs):
        if not re.fullmatch(r"dune|[a-z_]+\.(?:mli?|c)|\.\./\.\./tools/(?:compiler_stamp|evidence_codec)\.ml",
                            name):
            raise ValueError(f"unrecognized compiler input {name}")
        parts.extend([name, (lib / name).read_bytes()])
    return "logibra-sha256:" + framed(parts)


def fingerprint(stamp):
    # Fixed files from the independent checkout. A candidate changing the
    # example, not just the compiler, must never pass as an identity change.
    examples = Path(__file__).resolve().parents[2] / "examples"
    parts = ["logibra-project-0.1", stamp, "core-0.1", "positive-rules-0.1",
             "family.tfl", "max_work", "8000000", "2"]
    for name, path in [("PathsV1", "stdlib/v1/paths.tfl"), ("Family", "family.tfl")]:
        parts.extend([name, path, (examples / path).read_bytes()])
    return "sha256:" + framed(parts + ["0"])
