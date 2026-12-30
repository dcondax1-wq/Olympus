"""Two hands on one paper: what each changed since the version they both started from, put together part by part. Nothing either of them wrote is lost: a part both changed is a question, not a guess."""


def id_(s): return s.get("id") or s.get("head") or s.get("text", "")[:60]
def parts(L): return {id_(s): s for s in L}
def same(a, b): return bool(a) and bool(b) and (a.get("head", ""), a.get("text", "")) == (b.get("head", ""), b.get("text", ""))
def weave(base, a, b):
    """(sections, [ids only a changed], [ids only b changed], [{"id", "base", "a", "b"} both changed differently]). The order is a's, new parts of b go behind the part they stood behind"""
    B, x, y = parts(base), parts(a), parts(b); out, mine, theirs, both = [], [], [], []
    def pick(i):
        o, p, q = B.get(i), x.get(i), y.get(i)
        if same(p, q) or not p and not q: return p
        if same(o, q) or not o and not q: mine.append(i); return p                                  # only a touched it (p is None: a took it out)
        if same(o, p) or not o and not p: theirs.append(i); return q
        both.append({"id": i, "base": o, "a": p, "b": q}); return p or q
    order = [id_(s) for s in a]
    for n, s in enumerate(b):
        if id_(s) not in x: before = next((id_(t) for t in reversed(b[:n]) if id_(t) in order), None); order.insert(order.index(before) + 1 if before else len(order), id_(s))
    for i in [*order, *(k for k in B if k not in order)]:
        if s := pick(i): out.append(s)
    return out, mine, theirs, both


def his(old, versions, new):
    """an agent writes a paper again: the parts the owner changed himself stay his, and what the agent has now for them is kept beside as "offer" -> (sections, [heads kept])"""
    base = parts(next((v["data"].get("sections") or [] for v in versions if v["by"] != "owner"), [])); now = parts(old.get("sections") or []); kept = []; out = []
    for s in new:
        o = now.get(id_(s))
        if o and (o.get("his") or old["by"] == "owner" and base and not same(o, base.get(id_(s)))): out.append({**o, "his": True, **({"offer": s.get("text", "")} if not same(o, s) else {})}); kept.append(o.get("head") or id_(o))
        else: out.append(s)
    return [*out, *(o for i, o in now.items() if i not in parts(new) and (o.get("his") or old["by"] == "owner" and base and i not in base))], kept
