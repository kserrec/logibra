"""Step 45.13. Exhaustive toggles over a fresh, complete source table."""


def search(states, start, editable, limit=262144):
    """Bits 0..1 withdraw a sign, 2..3 supply one, 4 reverses permission."""
    if (not 0 < len(states) <= 512 or len(states) & (len(states) - 1)
            or not 0 <= start < len(states) or not 0 <= editable < len(states)
            or editable & (editable + 1)
            or any(type(s) is not int or s not in range(4) for s in states)):
        raise ValueError("expected a complete signed table and editable low bits")
    initial = states[start]
    answers = [[] for _ in range(5)]
    effects = [0]
    comparisons = 0
    for edit in range(1, editable + 1):
        final = states[start ^ edit]
        effect = 16 if (initial == 1) != (final == 1) else 0
        if not edit & ~start:
            effect |= initial & ~final
        if not edit & start:
            effect |= (final & ~initial) << 2
        effects.append(effect)
        if not effect:
            continue
        # Every strict submask is numerically earlier. Do not stop even
        # if a smaller successful reversal has already been found.
        subset = edit
        while subset:
            if comparisons >= limit:
                raise OverflowError("subset comparison limit")
            subset = (subset - 1) & edit
            effect &= ~effects[subset]
            comparisons += 1
        for i, family in enumerate(answers):
            if effect & (1 << i):
                family.append(edit)
    return dict(withdraw=answers[:2], add=answers[2:4], reverse=answers[4]), comparisons


def blockers(reasons, present):
    """Minimal sets of editable present reports hitting all given routes."""
    if not reasons:
        raise ValueError("a present sign needs a reason")
    answers = []
    for edit in range(1, present + 1):
        if edit & ~present or not all(edit & route for route in reasons):
            continue
        if not any(edit & prior == prior for prior in answers):
            answers.append(edit)
    return answers
