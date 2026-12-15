"""Ask two Fetch.ai agents to validate a proposed cash and skill split."""

import os
import sys
import json
import tempfile
import subprocess
from pathlib import Path


def confirm(p, s, q):
    from manager import remaining

    cash, h = remaining(p)
    policy = dict(
        budget=cash,
        hours=h if p["offer"].casefold() == s["need"].casefold() else 0,
        fee=s["fee"],
        cap=s["cap"],
        credit=s["credit"],
    )
    with tempfile.TemporaryDirectory() as folder:
        run = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).resolve())],
            cwd=folder,
            input=json.dumps(policy),
            text=True,
            capture_output=True,
            timeout=25,
            env={
                "HOME": folder,
                "PATH": os.defpath,
                "PYTHONPATH": os.pathsep.join(sys.path),
            },
        )
    if (
        run.returncode
        or not run.stdout
        or json.loads(run.stdout.splitlines()[-1]) != [q["cash"], q["hours"]]
    ):
        raise ValueError("Agents could not confirm the quote. Refresh and try again.")


if __name__ == "__main__":
    import asyncio
    from loopact import Model, Context, Protocol, local_agent, receive

    class Offer(Model):
        hours: int

    class Terms(Model):
        cash: int
        hours: int

    async def negotiate(policy):
        buyer = local_agent("project-owner")
        seller = local_agent("service-provider")
        result = asyncio.get_running_loop().create_future()
        outgoing = Protocol(name="HireRequest", version="1.0.0")
        incoming = Protocol(name="ProviderQuote", version="1.0.0")

        @incoming.on_message(model=Offer, replies={Terms})
        async def quote(ctx: Context, sender: str, msg: Offer):
            if sender != buyer.address:
                return
            h = min(policy["cap"], msg.hours)
            while h > 0 and (h - 1) * policy["credit"] >= policy["fee"]:
                h -= 1
            await ctx.send(
                sender,
                Terms(cash=max(0, policy["fee"] - policy["credit"] * h), hours=h),
            )

        @outgoing.on_message(model=Terms)
        async def review(ctx: Context, sender: str, msg: Terms):
            if sender == seller.address and not result.done():
                result.set_result(
                    [msg.cash, msg.hours]
                    if msg.cash <= policy["budget"] and msg.hours <= policy["hours"]
                    else None
                )

        receive(buyer, outgoing)
        receive(seller, incoming)
        await buyer._build_context().send(seller.address, Offer(hours=policy["hours"]))
        return await asyncio.wait_for(result, 8)

    print(json.dumps(asyncio.run(negotiate(json.load(sys.stdin)))))
