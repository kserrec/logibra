#!/bin/bash
# Run in a disposable environment. Only the download directory is shared.
set -euo pipefail
cd "$1"
downloads=$PWD
base=logibra-1.0.0-linux-x86_64
sha256sum -c "$base.tar.gz.sha256"
export HOME
HOME=$(mktemp -d)
tar -xzf "$base.tar.gz" -C "$HOME"
cd "$HOME/$base"
sha256sum --quiet -c SHA256SUMS
grep -Fq "\"commit\": \"$2\"" BUILD.json
if [[ ${3:-} == clean ]]; then
    for cmd in ocaml ocamlc opam dune tfl logibra-engine logibra-lsp; do
        if command -v "$cmd"; then echo "Unexpected $cmd" >&2; exit 1; fi
    done
fi
prefix="$HOME/.local/logibra-1.0.0"
mkdir -p "$HOME/.local"
mkdir "$prefix"
install -m 755 bin/tfl bin/logibra-engine bin/logibra-lsp "$prefix/"
export PATH="$prefix:$PATH"
cd "$HOME"
for cmd in tfl logibra-engine logibra-lsp; do
    test "$(command -v "$cmd")" = "$prefix/$cmd"
done
tfl --help > help
printf '%s\n' '{"cmd":"compile","program":"-Man+Animal"}' | logibra-engine > engine
grep -Fq '"schema":"logibra-runtime-0.1"' engine
grep -Fq '"ok":true' engine
frame() { printf 'Content-Length: %d\r\n\r\n%s' "${#1}" "$1"; }
{
    frame '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"capabilities":{}}}'
    frame '{"jsonrpc":"2.0","method":"initialized","params":{}}'
    frame '{"jsonrpc":"2.0","id":2,"method":"shutdown"}'
    frame '{"jsonrpc":"2.0","method":"exit"}'
} | logibra-lsp > lsp
grep -Fq '"positionEncoding":"utf-16"' lsp
cd "$HOME/$base"
# Only execute the trusted tutorial shipped by this build.
awk '/^```sh$/{code=1;next} /^```$/{code=0} code' docs/tutorial.md |
    bash -eo pipefail > "$HOME/tutorial"
for expected in '3 of 3 names checked' '7 passed, 0 failed' '6 passed, 0 failed' \
                'Verified modules against supplied inputs. Result open.' '"version":"logibra-embed-1"'; do
    grep -Fq "$expected" "$HOME/tutorial"
done
test "$(tfl project-ask examples/logibra.json '±Mei*+(PathsV1.Reach±Eve*)')" = yes
direct=0
answer=$(tfl project-ask examples/logibra.json '±Mei*+(PathsV1.Direct±Eve*)') || direct=$?
test "$direct" = 1 && test "$answer" = open || exit 1
goal='±Mei*+(PathsV1.Reach±Eve*)'
tfl evidence project-ask examples/logibra.json "$goal" > "$HOME/proof"
tfl replay project-ask examples/logibra.json "$goal" < "$HOME/proof"
printf '\n-- changed import\n' >> examples/stdlib/v1/paths.tfl
status=0
tfl replay --json project-ask examples/logibra.json "$goal" < "$HOME/proof" > "$HOME/rejected" || status=$?
test "$status" = 2
grep -Fq '"class":"different_request"' "$HOME/rejected"
# Restore the disposable copy before running the full tour.
tar -xzf "$downloads/$base.tar.gz" -C "$HOME" "$base/examples/stdlib/v1/paths.tfl"
checks/tour --records > "$HOME/records"
replay() {
    local count=0 record
    while IFS= read -r record || [[ -n "$record" ]]; do
        printf '%s' "$record" | tfl replay --json > /dev/null
        count=$((count+1))
    done < "$1"
    test "$count" = "$2"
    echo "$count records verified from $1"
}
replay "$HOME/records" 96
replay test/evidence-v1.records 52
if [[ ${3:-} == comparisons ]] || command -v python3 > /dev/null; then
    # The archive must work directly, even with an unrelated tfl on PATH.
    mkdir "$HOME/other"
    printf '#!/bin/sh\nexit 99\n' > "$HOME/other/tfl"
    chmod 755 "$HOME/other/tfl"
    PATH="$HOME/other:$PATH" sh checks/compare.sh
fi
sha256sum --quiet -c SHA256SUMS
cd "$HOME"
for cmd in tfl logibra-engine logibra-lsp; do unlink "$prefix/$cmd"; done
rmdir "$prefix"
hash -r
for cmd in tfl logibra-engine logibra-lsp; do
    if [[ $(command -v "$cmd" || true) == "$prefix/$cmd" ]]; then exit 1; fi
done
echo "Install, tutorial, project, replay and uninstall passed."
