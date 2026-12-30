"""JARVIS, FRIDAY and EDITH ask GPT over the same link Claude uses (connector/link.py). A question leaves the computer, so it waits for the owner's yes."""
from connector import link
from .tools import tool


def _add(name, say, params, need):
    @tool(name, say, "AI collaboration", "read" if name == "connector_status" else "ask", params, None if name == "connector_status" else link.ready, need)
    def fn(ctx, **args): return link.use(name, args, ctx["agent"])


for _n, _t in link.TOOLS.items(): _add(_n, *_t)
