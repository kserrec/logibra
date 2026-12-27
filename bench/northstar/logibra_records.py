"""Lossless textual dictionary for repeated canonical support evidence.

Only byte boundaries depend on version 1. Restoring a wire requires no
evaluation, source graph, translator or native library.
"""

from zen_graph import decode, encode


def pieces(wire):
    # Keep separators verbatim. Split repeated declarations and rule lists
    # as blocks and variable written facts and steps at occurrence boundaries.
    header, source = wire.split(b',"request":', 1)
    facts, rules = source.split(b',"rules":', 1)
    body, inputs = rules.split(b',"inputs":', 1)
    written, declarations = inputs.split(b',"declarations":', 1)
    terms, repeated = declarations.split(b',"rules":', 1)
    again, steps = repeated.split(b',"steps":', 1)
    applications, result = steps.split(b',"identities":', 1)
    names, reports = facts.split('±o*+Here'.encode(), 1)
    # A constant-length comment binds even two orders with identical flags.
    prefix, tag = reports.rsplit(b'\\n-- ', 1)
    start, rest = written.split('"text":"±o*+Here"'.encode(), 1)
    yield header
    yield b',"request":' + names + '±o*+Here'.encode()
    yield prefix
    yield b'\\n-- ' + tag
    yield b',"rules":' + body
    yield b',"inputs":' + start + '"text":"±o*+Here"'.encode()
    for i, field in enumerate(rest.split(b'},{"id":')):
        yield (b'},{"id":' if i else b'') + field
    yield b',"declarations":' + terms
    yield b',"rules":' + again
    for i, step in enumerate(applications.split(b'},{"id":')):
        yield (b'},{"id":' if i else b',"steps":') + step
    yield b',"identities":' + result


class Archive:
    def __init__(self):
        self.index = {}
        self.entries = []

    def pack(self, wire):
        refs, new = [], []
        for chunk in pieces(wire):
            ref = self.index.setdefault(chunk, len(self.entries))
            if ref == len(self.entries):
                self.entries.append(chunk)
                new.append(chunk.decode())
            refs.append(ref)
        if restore(self.entries, refs) != wire:
            raise ValueError("native evidence did not round-trip")
        return dict(add=new, refs=refs)


def restore(entries, refs):
    if not refs or any(type(i) is not int or i < 0 or i >= len(entries) for i in refs):
        raise ValueError("invalid evidence reference")
    return b"".join(entries[i] for i in refs)


def write(stream, **fields):
    stream.write(encode(fields) + "\n")
    stream.flush()


def read(path):
    """Yield header, versioned results with their bytes, then final claims."""
    entries = []
    with path.open() as stream:
        for line in stream:
            record = decode(line)
            if "archive" in record:
                saved = record.pop("archive")
                entries.extend(v.encode() for v in saved["add"])
                record["wire"] = restore(entries, saved["refs"])
            yield record
