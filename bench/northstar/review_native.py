"""Check the meaning of a one-object named support record against raw source rows."""

from review_source import Rejected, decode, digest, match


SUBJECT = ["o", True]
STATES = ("Neither", "Supported_only", "Opposed_only", "Both")


def atom(symbol, positive=True):
    return dict(symbol=["Class", symbol], names=[SUBJECT], positive=positive)


class Expected:
    def __init__(self, review):
        self.review = review
        flags = {k: f"F{i}" for i, k in enumerate(sorted(review.reports))}
        heads = {k: f"D{i}" for i, k in enumerate(review.heads)}
        names = [*flags.values(), *heads.values()]
        self.mapping = dict(version=review.version, reports=flags, decisions=heads,
                            first_report=len(names) + 2, locations=review.locations)
        self.declarations = ["@term " + name for name in names]
        self.flags = flags
        self.goals = [atom(heads[review.question], sign) for sign in (True, False)]
        self.goal = "±o*+" + heads[review.question]

        def literal(key):
            if key in flags:
                return "±?x+" + flags[key]
            name, sign = key.split(".")
            return "±?x" + ("+" if sign == "support" else "−") + heads[name]

        self.rules = [dict(body=list(map(literal, needs)) or ["±?x+Here"], head=literal(head))
                      for needs, head in review.rules.values()]
        self.ids = list(review.rules)

    def query(self, request):
        tag = digest([self.review.assignment, self.review.side, request])
        facts = ["±o*+Here"] + ["±o*+" + name for k, name in self.flags.items() if request["reports"][k]]
        text = "\n".join([*self.declarations, *facts, "-- " + tag])
        return dict(source=text, rules=self.rules, goal=self.goal)

    def verify(self, item, query, mask):
        match(item["mapping"], self.mapping, "source map")
        wire = decode(item["wire"])
        match(wire["request"], ["Support", query], "translation")
        kind, report = wire["evidence"]
        match(kind, "Support_report", "operation")
        match(report["query"], self.goal, "question")
        proof = report["evidence"]
        match(proof["rules"], self.rules, "translation")
        # Input occurrence IDs count declarations. Only the suffix after
        # declarations supplies written steps, whose IDs start at one.
        occurrences = proof["inputs"]
        statements = query["source"].splitlines()[:-1]
        match([x["text"] for x in occurrences], statements, "inputs")
        match([x["id"] for x in occurrences], list(range(1, len(statements) + 1)), "occurrence")
        match([x["text"] for x in proof["declarations"]], self.declarations, "declarations")
        inputs = occurrences[len(self.declarations):]
        facts = statements[len(self.declarations):]
        known, applications = {}, set()
        roots = [[], []]

        def ground(text):
            return atom(text[4:], text[3] == "+")

        for index, step in enumerate(proof["steps"], 1):
            match(step["id"], index, "numbering")
            head, (tag, data) = step["conclusion"], step["reason"]
            level = 0
            if index <= len(facts):
                match([tag, data], ["Written", inputs[index - 1]], "written")
                match(head, ground(facts[index - 1]), "fact")
            elif index == len(facts) + 1:
                match([tag, data, head], ["Reflexive", SUBJECT, dict(
                    symbol=["Identity"], names=[SUBJECT, SUBJECT], positive=True)], "identity")
            else:
                match(tag, "Applied", "application")
                match([data["assignment"], data["binding"]], [0, [["?x", SUBJECT]]], "binding")
                number = data["rule_id"]
                if type(number) is not int or not 1 <= number <= len(self.rules):
                    raise Rejected("rule")
                row, rule = self.ids[number - 1], self.rules[number - 1]
                if row in applications:
                    raise Rejected("applications")
                applications.add(row)
                match(head, ground(rule["head"]), "sign")
                parents = data["parents"]
                match([k for k, _ in parents], list(map(ground, rule["body"])), "dependency")
                level = data["round"]
                if type(level) is not int or level <= 0:
                    raise Rejected("round")
                for literal, parent in parents:
                    if type(parent) is not int or parent not in known or known[parent][1] >= level:
                        raise Rejected("dependency")
                    match(known[parent][0], literal, "dependency")
                for i, goal in enumerate(self.goals):
                    if head == goal:
                        roots[i].append(index)
            known[index] = (head, level)
        if len(known) < len(facts) + 1 or applications != set(self.review.hits[mask]):
            raise Rejected("applications")
        match(report["result"], dict(question=self.goals[0], support=roots[0], opposition=roots[1],
                                     state=[STATES[self.review.states[mask]]]), "result")
