"""Run one short-lived Fetch.ai agent per participant in a candidate trade."""
import asyncio
import json
import sys
from loopact import local_agent, receive, Protocol, Model, Context


class Ask(Model):
    target: int
    floor: int


class Bid(Model):
    hours: int


async def negotiate(policies):
    agents = [local_agent('member-' + str(i)) for i in range(len(policies))]
    replies = [asyncio.get_running_loop().create_future() for a in agents]

    def attach(i, policy):
        protocol = Protocol(name='TradeHours', version='1.0.0')

        @protocol.on_message(model=Ask, replies={Bid})
        async def offer(ctx: Context, sender: str, msg: Ask):
            if sender == agents[(i+1)%len(agents)].address:
                amount = min(policy['hours'], msg.target)
                await ctx.send(sender, Bid(hours=amount if amount >= msg.floor else 0))

        @protocol.on_message(model=Bid)
        async def collect(ctx: Context, sender: str, msg: Bid):
            if sender == agents[i-1].address and not replies[i-1].done():
                replies[i-1].set_result(msg.hours)

        receive(agents[i], protocol)

    for i, policy in enumerate(policies):
        attach(i,policy)
    for i, policy in enumerate(policies):
        await agents[i]._build_context().send(agents[i-1].address,
            Ask(target=policy['target'], floor=policy['floor']))
    return await asyncio.wait_for(asyncio.gather(*replies), 7)


if __name__ == '__main__':
    print(json.dumps(asyncio.run(negotiate(json.load(sys.stdin)))))
