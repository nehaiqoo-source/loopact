"""Loopact Chat Protocol bridge and in-process uAgent round trip."""
import argparse
import asyncio
import json
import os
import re
import secrets
import time
from itertools import permutations
from urllib.request import urlopen

if __package__:
    from .local_terms import PLANS, infer, normalize
else:
    from local_terms import PLANS, infer, normalize

from uagents import Agent, Context, Model, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement, ChatMessage, EndSessionContent, TextContent, chat_protocol_spec,
)

STATE_URL = "http://127.0.0.1:8743/api/state"


def read_state():
    with urlopen(STATE_URL, timeout=3) as response:
        return json.load(response)


class Request(Model):
    duration: int


class Quote(Model):
    seconds: int


def local_agent(name):
    return Agent(name=name, seed=secrets.token_hex(32), enable_agent_inspector=False,
                 report_events=False, publish_agent_details=False,
                 loop=asyncio.get_running_loop())


def receive(agent, protocol):
    # Only start in-process listeners. No server, registry or startup callbacks.
    agent.include(protocol)
    agent.start_message_receivers()


def start_editor(owner, limit):
    agent = local_agent("loopact-editor")
    protocol = Protocol(name="LoopactQuote", version="1.0.0")

    @protocol.on_message(model=Request, replies={Quote})
    async def quote(ctx: Context, sender: str, msg: Request):
        if sender == owner and 0 < msg.duration <= 60:
            await ctx.send(sender, Quote(seconds=min(msg.duration, limit)))

    receive(agent, protocol)
    return agent


def chat_protocol(bridge, editor, source):
    protocol = Protocol(spec=chat_protocol_spec)

    @protocol.on_message(ChatAcknowledgement)
    async def acknowledged(ctx: Context, sender: str, msg: ChatAcknowledgement):
        pass

    @protocol.on_message(ChatMessage)
    async def chat(ctx: Context, sender: str, msg: ChatMessage):
        if not msg.text().strip():
            await ctx.send(sender, ChatAcknowledgement(acknowledged_msg_id=msg.msg_id))
            return
        await ctx.send(sender, ChatAcknowledgement(acknowledged_msg_id=msg.msg_id))
        try:
            state = await asyncio.to_thread(source)
            raw = msg.text()
            terms = {}
            prompt = raw
            if not state.get("public_sample") and len(raw) <= 500:
                try:
                    terms = await asyncio.wait_for(asyncio.to_thread(infer, raw), 14.5)
                except asyncio.TimeoutError:
                    pass
                prompt = normalize(raw, terms, not state.get("private") and not parse_terms(raw))
            answer = await summarize(state, prompt, bridge, editor(), terms.get("plan"))
            if not state.get("private") and len(prompt) <= 500:
                code = draft(prompt)
                if code:
                    answer += f"\nImport draft in your Loopact account: {code}\nReview before matching. This code only contains task preferences."
        except (OSError, KeyError, ValueError, TypeError, TimeoutError):
            answer = "I couldn't read the local Loopact demo. Check that the server is running."
        await ctx.send(sender, ChatMessage(content=[TextContent(answer), EndSessionContent()]))

    return protocol


def parse_terms(text):

    service = re.compile(r"landing page|website|logo(?: design)?|(?:launch )?video", re.I)
    def label(match):
        val = match[0].lower()
        return "Logo design" if "logo" in val else "Launch video" if "video" in val else "Landing page"
    parts = list(dict.fromkeys(label(m) for m in service.finditer(text)))
    if len(parts) != 2 or parts[0] == parts[1]:
        return None
    if re.search(r"\b(?:want|need|looking for|seeking|receive)\b", text[:service.search(text).start()], re.I):
        parts.reverse()
    hours = re.search(r"\b(\d+)\s*(?:hours?|hrs?|h)\b", text, re.I)
    return parts, int(hours[1]) if hours else 5


def draft(text):
    parsed = parse_terms(text)
    if not parsed:
        return ""
    parts, hours = parsed
    duration = re.search(r"\b(\d+)\s*[- ]?s(?:ec(?:ond)?s?)?\b", text, re.I)
    seconds = int(duration[1]) if duration else 60
    if not 1 <= hours <= 168 or not 1 <= seconds <= 60:
        return ""
    keys = {"Landing page":"P","Launch video":"V","Logo design":"L"}
    return f"LP1-{keys[parts[0]]}{keys[parts[1]]}-{hours}-{seconds}"


def preview(text):
    roster = [("Logo design", "Landing page"), ("Launch video", "Logo design")]
    parsed = parse_terms(text)
    if not parsed:
        return None
    parts,hours = parsed
    enough_time = hours >=  (3 if parts[0] == "Landing page" else 2)
    for count in (1, 2):
        for peers in permutations(roster, count):
            cycle = [tuple(parts), *peers]
            if enough_time and all(a[0] == b[1] for a, b in zip(cycle, cycle[1:] + cycle[:1])):
                return {"status": "proposed", "preview": True, "minimum": 1, "seconds": 30,
                        "people": [{"offer": offer} for offer, _ in cycle]}
    return {"status": "searching", "preview": True, "people": []}


def public_sample():
    return {"public_sample": True, "status": "searching", "people": []}


async def summarize(state, text, bridge, editor, plan=None):
    # Only demo service labels are public. Never echo names, limits or event logs.
    if len(text) > 500:
        return "Please keep the request under 500 characters."
    if not state.get("private"):
        example = preview(text)
        if example:
            state = example
        elif state.get("public_sample"):
            return "Try ‘I offer a landing page and need a 60-second launch video’. I can match landing pages, logos and videos in the sample roster."
    people = state["people"]
    if state.get("paused"):
        return "This exchange is paused. No offer can be made."
    if state.get("preview") and len(people) < 2:
        return "No sample match fits these skills and hours. Try offering a landing page for a logo or a video."
    if state["status"] == "searching" or len(people) < 2:
        return "Loopact is still looking for a compatible exchange."
    allowed = {"Logo design", "Launch video", "Landing page"}
    offers = [p["offer"] if p["offer"] in allowed else "Other service" for p in people]
    if state.get("preview"):
        lines = ["Sample match · participant 1 is you · no changes saved"]
    else:
        title = "Loopact" if state.get("private") else "Loopact demo"
        lines = [f"{title} · {state['status']} · revision {int(state['revision'])}"]
    lines.extend(f"{i+1} → {(i+1)%len(offers)+1} · {offer}" for i, offer in enumerate(offers))
    if "Launch video" not in offers:
        return "\n".join(lines)
    current = int(state["seconds"])
    if not state.get("preview"):
        lines.append(f"Video in this exchange: {current} seconds.")
    match = re.search(r"\b(\d+)\s*[- ]?s(?:ec(?:ond)?s?)?\b", text, re.I)
    if not match:
        lines.append("Try ‘Can the editor do 60 seconds?’ for a draft quote.")
    elif editor is None:
        lines.append("The editor is connecting. Please try again.")
    elif state["status"] != "proposed" or (state.get("expires") and state["expires"] <= time.time()):
        lines.append("Only open proposals can be negotiated.")
    elif state.get("private") and (type(state.get("minimum")) is not int or
                                  type(state.get("maximum")) is not int or
                                  not 1 <= state["minimum"] <= state["maximum"] <= 60):
        lines.append("The participants need to confirm compatible video limits first.")
    elif not 1 <= int(match[1]) <= 60:
        lines.append("Choose a duration between 1 and 60 seconds.")
    else:
        requested = int(match[1])
        # A separate context isolates this request from the incoming chat session.
        quote, _ = await bridge._build_context().send_and_receive(
            editor.address, Request(duration=requested), Quote, timeout=4
        )
        if not isinstance(quote, Quote):
            lines.append("The editor did not reply. No terms changed.")
        elif quote.seconds < int(state["minimum"]):
            lines.append("No compatible offer. The duration conflicts with the agreed minimum.")
        else:
            label = "Counteroffer" if requested != quote.seconds else "Draft offer"
            lines.append(f"{label}: {quote.seconds} seconds. Review in Loopact. No terms changed.")
            if quote.seconds < requested:
                lines.append(f"The editor can cover {quote.seconds} of the requested {requested} seconds.")
            if plan in PLANS:
                lines.append(f"Local AI · Suggested message: {PLANS[plan]}")
                lines.append("Only duration goes into the counter. Confirm scope and timing with everyone.")
            else:
                lines.append("Suggested next step: agree on source footage and a preview before final delivery.")
    return "\n".join(lines)


async def demo(text, limit, source=read_state):
    bridge = local_agent("loopact")
    editor = start_editor(bridge.address, limit)
    receive(bridge, chat_protocol(bridge, lambda: editor, source))
    client = local_agent("requester")
    protocol = Protocol(spec=chat_protocol_spec)
    done = asyncio.get_running_loop().create_future()
    ack = asyncio.Event()
    request = ChatMessage(content=[TextContent(text)])

    @protocol.on_message(ChatAcknowledgement)
    async def on_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
        if sender == bridge.address and msg.acknowledged_msg_id == request.msg_id:
            ack.set()

    @protocol.on_message(ChatMessage)
    async def on_reply(ctx: Context, sender: str, msg: ChatMessage):
        if sender == bridge.address and not done.done():
            await ctx.send(sender, ChatAcknowledgement(acknowledged_msg_id=msg.msg_id))
            done.set_result(msg.text())

    receive(client, protocol)
    await client._build_context().send(bridge.address, request)
    await asyncio.wait_for(ack.wait(), 5)
    return await asyncio.wait_for(done, 21)


def publish(limit):
    seed = os.environ.get("LOOPACT_AGENT_SEED")
    if not seed:
        raise SystemExit("Set LOOPACT_AGENT_SEED before enabling publication.")
    bridge = Agent(name="Loopact", seed=seed, mailbox=True, report_events=False,
                   enable_agent_inspector=os.getenv("LOOPACT_INSPECT")=="1", port=8766,
                   description="Match a sample skill exchange. Tell me what you offer and need, such as a landing page for a 60-second launch video.")

    editor = None
    bridge.include(chat_protocol(bridge, lambda: editor, public_sample), publish_manifest=True)

    @bridge.on_event("startup")
    async def setup(ctx: Context):
        nonlocal editor
        editor = start_editor(bridge.address, limit)

    bridge.run()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("message", nargs="?", default="Can the editor do 60 seconds?")
    parser.add_argument("--limit", type=int, default=30, choices=range(1, 61), metavar="SECONDS")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if args.publish:
        publish(args.limit)
    else:
        print(asyncio.run(demo(args.message, args.limit)))
