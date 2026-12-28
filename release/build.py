"""Build Term Logibra from a committed revision in a fresh directory."""
from hashlib import sha256
from pathlib import Path
import gzip
import io
import json
import platform
import posixpath
import re
import subprocess
import sys
import tarfile
import tempfile

VERSION = "1.1.0"
NAME = f"logibra-{VERSION}-linux-x86_64"
EXCLUDE = [":(exclude,glob)**/" + pattern for pattern in
           (".env", "*.env", ".env.*", "*.env.*", "tfl-proof-survey.html")]
INPUTS = ["LICENSE", "CHANGELOG.md", "dune", "dune-project", "logibra.opam",
          "logibra.opam.template", "logibra.opam.locked", "bin", "lib", "tools",
          "examples", "docs", "release", "bench/trials", "bench/compare",
          "test/evidence-v1.records", "data/conformance/core-0.1.json"]
PROGRAMS = {"bin/tfl": "bin/tfl_command.exe", "bin/logibra-engine": "bin/tfl_cli.exe",
            "bin/logibra-lsp": "bin/tfl_lsp.exe", "checks/tour": "examples/tour.exe",
            "checks/trial": "bench/trials/trial.exe", "checks/native": "bench/compare/native.exe"}
GUIDES = """tutorial v1 v1-literature errors command-line embedding evidence operational-safety
core-language port-spec ordinary-tfl runtime-api data-import database-answers database-planning
declarations editor exact-counting existence explanations filters finite-rules finite-universe
modal-tfl modules moss named-relations numerical-relations numerical-terms polyadic program-tests
projects quantified-relations quantities query-variables relevance rule-alternatives rule-boundary
rules scoped-proterms sessions signed-dyads signed-terms statements support synthetic-tfl""".split()


def output(*cmd):
    return subprocess.check_output(cmd, text=True).strip()


def check_versions(src):
    locked = (src / "logibra.opam.locked").read_text()
    for filename in ["logibra.opam", "logibra.opam.locked"]:
        if f'\nversion: "{VERSION}"\n' not in (src / filename).read_text():
            raise ValueError("release version mismatch in " + filename)
    required = dict(re.findall(r'^  "([^"]+)" \{= "([^"]+)"\}$', locked, re.M))
    installed = dict(line.split() for line in output(
        "opam", "list", "--installed", "--columns=name,version", "--short",
        "--color=never").splitlines())
    for pkg, version in required.items():
        if installed.get(pkg) != version:
            raise ValueError("wrong locked package: " + pkg)
    if output("ocamlc", "-version") != required["ocaml"] or output("dune", "--version") != required["dune"]:
        raise ValueError("activate the locked switch")
    return required


def unpack_source(src, commit):
    raw = subprocess.check_output(["git", "archive", "--format=tar", commit, "--",
                                   *INPUTS, *EXCLUDE])
    files = []
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        for item in archive:
            if item.isdir():
                continue
            if not item.isfile() or item.name.startswith("/") or ".." in Path(item.name).parts:
                raise ValueError(item.name)
            dest = src / item.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(archive.extractfile(item).read())
            files.append(item.name)
    if Path(__file__).read_bytes() != (src / "release/build.py").read_bytes():
        raise ValueError("builder differs from committed sources")
    return files


def link_sources(content, commit):
    # Keep the offline manual navigable. A link to a source-only file
    # resolves to this exact revision. Recorded trial reports stay byte-exact.
    for name in content:
        if not name.endswith(".md") or name.startswith("bench/"):
            continue

        def link(match):
            dest = match[1]
            path, _, fragment = dest.partition("#")
            if not path or ":" in path:
                return match[0]
            if "/" not in path and not path.endswith(".md"):
                return match[0]
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), path))
            if target in content and not (target == "README.md" and fragment):
                return match[0]
            if target == "release/README.md":
                return "](README.md)"
            url = f"https://github.com/kserrec/logibra/blob/{commit}/{target}"
            return "](" + url + ("#" + fragment if fragment else "") + ")"

        chunks = content[name].decode().split("```")
        for i in range(0, len(chunks), 2):
            chunks[i] = re.sub(r"\]\(([^()\s]+)\)", link, chunks[i])
        content[name] = "```".join(chunks).encode()


def check_links(content):
    # Only ordinary inline Markdown links outside code blocks. TFL also
    # contains ](, e.g. a bracketed claim followed by a parenthesized term.
    pages = {name: "\n".join(data.decode().split("```")[::2])
             for name, data in content.items() if name.endswith(".md")}
    for name, page in pages.items():
        for dest in re.findall(r"\]\(([^()\s]+)\)", page):
            path, _, anchor = dest.partition("#")
            if ":" in path or (path and "/" not in path and "." not in path):
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), path)) if path else name
            if target not in content:
                raise ValueError(f"missing bundle link in {name}: {dest}")
            if anchor and target in pages:
                titles = re.findall(r"^#+ (.+)$", pages[target], re.M)
                if anchor not in {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in titles}:
                    raise ValueError(f"missing bundle section in {name}: {dest}")


def package(src, files, commit, versions):
    content = {}
    libraries = {}
    for name, target in PROGRAMS.items():
        binary = src / Path(target).stem
        # The linker's ID varied between temporary roots even when
        # every other byte of the stripped executables was identical.
        subprocess.run(["strip", "--strip-debug", "--remove-section=.note.gnu.build-id",
                        "-o", binary, src / "_build/default" / target], check=True)
        dynamic = output("readelf", "-d", binary)
        libs = sorted(re.findall(r"\(NEEDED\).*?\[(.*?)\]", dynamic))
        if libs != ["libc.so.6", "libm.so.6"] or re.search(r"\((?:RPATH|RUNPATH)\)", dynamic):
            raise ValueError((name, dynamic))
        libraries[name] = libs
        content[name] = binary.read_bytes()
    for name in files:
        if (name in ("LICENSE", "CHANGELOG.md", "logibra.opam.locked", "docs/evidence-v1.txt",
                     "test/evidence-v1.records", "data/conformance/core-0.1.json",
                     "lib/tfl/support.ml", "lib/tfl/runtime.ml", "docs/test-audit-trials.md")
                or name in ["docs/" + guide + ".md" for guide in GUIDES]
                or name.startswith("examples/") and name.endswith((".tfl", ".json", ".jsonl", ".csv", ".py", ".md", ".ml"))
                or name.startswith("bench/") and name.endswith((".json", ".py", ".md", ".rkt", ".txt", ".ml"))):
            content[name] = (src / name).read_bytes()
    content["checks/compare.sh"] = (src / "release/compare.sh").read_bytes()
    content["README.md"] = (src / "release/README.md").read_bytes().replace(b"](../", b"](")
    link_sources(content, commit)
    check_links(content)
    doc = Path(output("opam", "var", "doc"))
    for pkg in ("ocaml", "yojson", "digestif", "eqaf"):
        license_file = doc / pkg / ("LICENSE" if pkg == "ocaml" else "LICENSE.md")
        content["licenses/" + pkg + ".txt"] = license_file.read_bytes()
    meta = {"product": "Term Logibra", "version": VERSION, "commit": commit,
            "platform": "Ubuntu 24.04 x86-64", "locked_build_packages": versions,
            "dynamic_libraries": libraries}
    content["BUILD.json"] = (json.dumps(meta, indent=2, sort_keys=True) + "\n").encode()
    content["SHA256SUMS"] = "".join(
        f"{sha256(content[k]).hexdigest()}  {k}\n" for k in sorted(content)).encode()
    return content


def write_archive(dest, content):
    archive = dest / (NAME + ".tar.gz")
    with archive.open("xb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as stream:
        with tarfile.open(fileobj=stream, mode="w|") as bundle:
            for name, data in sorted(content.items()):
                info = tarfile.TarInfo(NAME + "/" + name)
                info.size = len(data)
                info.mode = 0o755 if name in PROGRAMS else 0o644
                bundle.addfile(info, io.BytesIO(data))
    checksum = sha256(archive.read_bytes()).hexdigest() + "  " + archive.name + "\n"
    with (dest / (archive.name + ".sha256")).open("x") as out:
        out.write(checksum)
    print(checksum, end="")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: opam exec -- python3 -ESB release/build.py NEW_DIRECTORY")
    osinfo = platform.freedesktop_os_release()
    if (osinfo["ID"], osinfo["VERSION_ID"], platform.machine()) != ("ubuntu", "24.04", "x86_64"):
        raise SystemExit("build on Ubuntu 24.04 x86-64")
    commit = output("git", "rev-parse", "--verify", "HEAD")
    destination = Path(sys.argv[1]).absolute()
    with tempfile.TemporaryDirectory() as directory:
        src = Path(directory)
        files = unpack_source(src, commit)
        versions = check_versions(src)
        subprocess.run(["dune", "build", "--root", ".", "--profile", "release",
                        "-j", "3", *PROGRAMS.values()], cwd=src, check=True)
        content = package(src, files, commit, versions)
    destination.mkdir(parents=True)
    write_archive(destination, content)


if __name__ == "__main__":
    main()
