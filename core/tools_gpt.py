"""JARVIS, FRIDAY and EDITH ask GPT over the same link Claude uses (connector/link.py). A question leaves the computer, so it waits for the owner's yes."""
from connector import link
from .tools import tool


GPT = r"(?:chat ?)?gpt"
HEAR = {"connector_status": [rf"(?:is|check|show|how is).{{0,20}}\b{GPT}\b.{{0,20}}(?:connect\w*|link\w*|working|ready|status)", rf"\b{GPT} (?:status|connection|link)\b"],
        "review_work": [rf"^(?:please )?(?:ask|let|have) {GPT} (?:to )?(?P<goal>(?:review|check|judge|proofread)\b[^:]*):\s*(?P<draft>(?s:.+))"],
        "ask_gpt": [rf"^(?:please )?ask {GPT}(?: about| to|:|,)? (?P<goal>(?s:.+))", rf"^what does {GPT} (?:think|say) (?:about|of) (?P<goal>(?s:.+))"]}


def _add(name, say, params, need):
    @tool(name, say, "AI collaboration", "read" if name == "connector_status" else "ask", params, None if name == "connector_status" else link.ready, need, HEAR[name])
    def fn(ctx, **args): return link.use(name, args, ctx["agent"])


for _n, _t in link.TOOLS.items(): _add(_n, *_t)
