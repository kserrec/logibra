#!/bin/bash
# Run in a disposable environment. Only the download directory is shared.
set -euo pipefail
cd "$1"
version=1.1.0
base=logibra-$version-linux-x86_64
sha256sum -c "$base.tar.gz.sha256"
export HOME
HOME=$(mktemp -d -t 'Logibra user.XXXXXXXX')
if [[ ${3:-} == clean ]]; then
    for cmd in ocaml ocamlc opam dune tfl logibra-engine logibra-lsp; do
        if command -v "$cmd"; then echo "Unexpected $cmd" >&2; exit 1; fi
    done
fi
# Check the exact revision and contents before running any guide commands.
tar -xzf "$base.tar.gz" -C "$HOME"
(
    cd "$HOME/$base"
    sha256sum --quiet -c SHA256SUMS
    grep -Fq "\"version\": \"$version\"" BUILD.json
    grep -Fq "\"commit\": \"$2\"" BUILD.json || {
        echo "Expected commit $2 in BUILD.json" >&2
        exit 1
    }
)
# Exercise the trusted guide itself in a fresh download directory,
# including its working directory and PATH changes.
guide_commands() {
    awk -v heading="## $1" '
        /^## / { section=($0==heading) }
        /^```sh$/ { code=1; next }
        /^```$/ { code=0 }
        section && code { print; found=1 }
        END { if (!found) exit 1 }
    ' "$HOME/$base/README.md"
}
guide_commands "Try the archive" > "$HOME/install.sh"
guide_commands "Uninstall" > "$HOME/uninstall.sh"
mkdir "$HOME/downloads"
cp -- "$base.tar.gz" "$base.tar.gz.sha256" "$HOME/downloads/"
cd "$HOME/downloads"
# A reader does not have this script's variables, functions or arguments.
guide_shell() {
    env -i HOME="$HOME" PATH="$PATH" LC_ALL=C.UTF-8 bash -euo pipefail "$@"
}
guide_shell -c '
    . "$HOME/install.sh" > "$HOME/help"
    pwd > "$HOME/extracted"
    printf "%s" "$PATH" > "$HOME/installed-path"
'
bundle=$PWD/$base
test "$(<"$HOME/extracted")" = "$bundle"
PATH=$(<"$HOME/installed-path")
prefix="$HOME/.local/logibra-$version"
cd "$HOME"
for cmd in tfl logibra-engine logibra-lsp; do
    if [[ $(command -v "$cmd" || true) != "$prefix/$cmd" ]]; then
        echo "Install guide did not put $prefix/$cmd first on PATH" >&2
        exit 1
    fi
    cmp "$HOME/$base/bin/$cmd" "$prefix/$cmd"
done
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
cd "$bundle"
# Only execute the trusted tutorial shipped by this build.
awk '/^```sh$/{code=1;next} /^```$/{code=0} code' docs/tutorial.md |
    bash -eo pipefail > "$HOME/tutorial"
for expected in '3 of 3 names checked' '7 passed, 0 failed' '6 passed, 0 failed' \
                'Verified modules against supplied inputs. Result open.' '"version":"logibra-embed-1"'; do
    grep -Fq "$expected" "$HOME/tutorial"
done
answer=$(tfl project-ask examples/logibra.json '±Mei*+(PathsV1.Reach±Eve*)')
test "$answer" = yes
direct=0
answer=$(tfl project-ask examples/logibra.json '±Mei*+(PathsV1.Direct±Eve*)') || direct=$?
test "$direct" = 1 && test "$answer" = open || exit 1
goal='±Mei*+(PathsV1.Reach±Eve*)'
tfl evidence project-ask examples/logibra.json "$goal" > "$HOME/proof"
tfl replay project-ask examples/logibra.json "$goal" < "$HOME/proof"
# Work limits affect project identity even when the logical request stays fixed.
project=examples/logibra.json
checked=$(tfl check --json --max-work 8000000 "$project")
[[ $checked =~ \"fingerprint\":\"(sha256:[0-9a-f]{64})\" ]]
approved=${BASH_REMATCH[1]}
answer=$(tfl project-ask --max-work 8000000 --expect-fingerprint "$approved" "$project" "$goal")
test "$answer" = yes
tfl evidence project-ask --max-work 8000000 --expect-fingerprint "$approved" "$project" "$goal" |
    cmp - "$HOME/proof"
tfl replay --json --max-work 8000000 project-ask --expect-fingerprint "$approved" "$project" "$goal" \
    < "$HOME/proof" | grep -Fq "\"fingerprint\":\"$approved\""
reject_build() {
    local rc=0
    "$@" < "$HOME/proof" > "$HOME/output" 2> "$HOME/diagnostic" || rc=$?
    test "$rc" = 2
    test ! -s "$HOME/output"
    grep -Fq 'different_build' "$HOME/diagnostic"
}
reject_build tfl project-ask --max-work 7999999 --expect-fingerprint "$approved" "$project" "$goal"
reject_build tfl evidence project-ask --max-work 7999999 --expect-fingerprint "$approved" "$project" "$goal"
reject_build tfl replay --max-work 7999999 project-ask --expect-fingerprint "$approved" "$project" "$goal"

printf '\n-- changed import\n' >> examples/stdlib/v1/paths.tfl
status=0
tfl replay --json project-ask examples/logibra.json "$goal" < "$HOME/proof" > "$HOME/rejected" || status=$?
test "$status" = 2
grep -Fq '"class":"different_request"' "$HOME/rejected"
# Restore the disposable copy before running the full tour.
cp -- "$HOME/$base/examples/stdlib/v1/paths.tfl" examples/stdlib/v1/paths.tfl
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
guide_shell "$HOME/uninstall.sh"
test ! -e "$prefix"
hash -r
for cmd in tfl logibra-engine logibra-lsp; do
    if [[ $(command -v "$cmd" || true) == "$prefix/$cmd" ]]; then exit 1; fi
done
echo "Install, tutorial, project, replay and uninstall passed."
