# Loopact

[Live app](https://loopact-skill-exchange.vercel.app/) · [Watch the 59-second demo with English narration](https://loopact-skill-exchange.vercel.app/launch.mp4) · [Chat on ASI:One](https://asi1.ai/ai/agent1qg9uw86jsw27ju5a20pvr68h6tsg9uyt8467zfymrjsv6ek3a05mcjx68ca) · [Run locally](#run-locally)

You can take product photos. You need help with SEO. The SEO specialist wants a Python developer. Loopact looks for a chain of people who can help each other, then uses Fetch.ai agents to negotiate hours within each person’s limits.

If you have a project budget, you can also compare quotes that combine money and work. Everyone reviews the terms before committing. **Loopact does not move money or hold funds in escrow.**

## Try it without a wallet

Open [Try the agents](https://loopact-skill-exchange.vercel.app/studio.html) and click **Run sample negotiation**. Five agents negotiate a photography-for-SEO exchange. If you already entered a trade, **Restore my terms** brings back your group, skills and hours in this tab.

| Demo | What to do | Expected result |
| --- | --- | --- |
| [Five-person exchange](https://loopact-skill-exchange.vercel.app/studio.html) | Set **My minimum** to 5 and negotiate. Then try 2. | Kai can give only 3 hours. The first trade stalls. The second lets you give 4 hours of photography and receive 3 hours of SEO. |
| [Deal manager](https://loopact-skill-exchange.vercel.app/deals.html) | Keep the startup example. Click **Build my plan**, then compare **Spend less cash** and **Trade fewer hours**. | The same three tasks cost ₹0 plus 16 hours or ₹4,700 plus 7 hours. The second option gives you 9 hours back. |
| [Delivery walkthrough](https://loopact-skill-exchange.vercel.app/workspace.html) | Ask the editor for 60 seconds, send the 45-second counteroffer, then withdraw Alex. | Riya joins the revised proposal. Everyone needs to approve again. |

These demos use sample participants and illustrative prices. They don't contact providers or publish requests.

### Check the hours before agreeing

In [Try the agents](https://loopact-skill-exchange.vercel.app/studio.html), negotiate with the default group. You give 4h and get 3h, so the proposal flags a 25% gap. Choose **Rebalance deal** and **Reduce my offer to 3h**. The agents check the revised terms and return a new proposal. You can also keep the original terms if the work feels fair.

The table shows each person’s net hours (received minus given). Matching your hours can leave someone else with a gap. In a signed-in exchange, use **Counter hours** to propose a change. Everyone must approve the revised terms.

![Five agents propose a trade in photography, copywriting, illustration, Python development and SEO](docs/five-agent-trade.png)

## Ask the agent on ASI:One

Open [Loopact on ASI:One](https://asi1.ai/ai/agent1qg9uw86jsw27ju5a20pvr68h6tsg9uyt8467zfymrjsv6ek3a05mcjx68ca) and send a complete request in one message.

> I offer a landing page and need a 60-second launch video.

The sample editor offers 45 seconds. The draft code `LP1-PV-5-60` keeps your original 60-second target. Review the link or choose **Import agent draft** in an idle wallet workspace. The code cannot sign you in or approve a trade.

For a project plan, try this prompt.

> I need a website, logo and marketing for my startup. I have ₹5,000 and 20 hours of Python development. Launch in 15 days.

The planner suggests 16 hours of work across three tasks. At the sample rate of ₹500 per hour, that’s ₹8,000. Edit the scope, estimates, file requirements and deadline before saving. Keep private details out of chat and draft links. If ASI:One is unavailable, paste the brief directly into the [deal manager](https://loopact-skill-exchange.vercel.app/deals.html) and choose **Build my plan**.

## Test a real quote on two devices

Use the [hosted deal manager](https://loopact-skill-exchange.vercel.app/deals.html) on both devices. Each person needs the ASI Wallet browser extension and a **different wallet address**. The same address opens the same profile. Check the site and address before signing the five-minute login challenge. Never enter a recovery phrase into Loopact.

1. **Provider on laptop.** Sign in, choose **Offer a service** and list `Digital marketing` for ₹3,500 with a three-day turnaround. Describe the scope. Accept up to 5 hours of `Python development` at ₹500 per hour. Choose TXT as the file you want in return.
2. **Client on Mac.** Sign in and use the startup example above. Keep the marketing task as TXT. Select **Save and find providers**. Find the provider’s display name under **My projects**. The quote should be ₹1,000 plus 5 hours. Choose **Review proposal**, then **Send proposal**.
3. **Provider.** Open **Provider inbox** and refresh. Counter with ₹1,500 plus 4 hours. The client can approve or withdraw. Approval leaves ₹3,500 and 16 hours for the other tasks. Withdrawal releases the reservation.
4. **Both people.** For a delivery test, use non-sensitive TXT files under 3 MB. Select **Check and send**. Download each other’s work and request changes or accept it. The task closes after both recipients accept. No payment is processed.

If no quote appears, check the skill names, remaining cash, available hours and delivery date. Confirm the provider listed a service in the deal manager. A skill-swap listing belongs to a separate pool.

## How Fetch.ai fits in

| Component | Responsibility |
| --- | --- |
| [Hosted agent](agents/HOSTED.md) | Agentverse handles Chat Protocol messages and calls the [negotiation endpoint](deployment/api/negotiate.py). Public chat uses sample data and can return review links. |
| [Skill exchange](deployment/exchange.py) | Searches for direct swaps first, then for groups of up to five. [Temporary uAgents](deployment/delegates.py) request and return hour quotes for a compatible group. |
| [Deal manager](deployment/manager.py) | Ranks offers from registered providers. When you send a proposal, [two uAgents](deployment/broker.py) check the price and trade credit against the remaining budget. |
| [Background worker](worker/check.py) | Calls the signed maintenance endpoint every 15 minutes to recheck waiting swaps and expire proposals. New listings also trigger matching immediately. |

## Limits and privacy

- Matching uses explicit rules, common aliases and normalized skill names. The planner has a small task catalog. Add missing tasks manually. [Optional on-device AI](deployment/public/assistant.js) can suggest tasks and review text on supported browsers. People decide whether to accept the work.
- A deal manager proposal reserves part of your project budget. A skill swap requires everyone to approve the latest revision. The app does not search external freelance sites or resolve disputes.
- The hosted pilot stores account and project records in a SQLite snapshot on private Vercel Blob storage. Operators have storage access. Uploads have no automatic deletion or malware scanning. Use non-sensitive test material.
- [Read the workflow guide](docs/workflows.md) for file checks, visibility, ratings, alerts and the difference between project deliveries and group exchanges.

## Run locally

The root server runs the original local workspace with username and password accounts. For the wallet workspace, deal manager and five-agent studio, use the [live app](https://loopact-skill-exchange.vercel.app/) or [deploy the hosted version](docs/setup.md#deploy-the-hosted-app).

With Git and Python 3.9 or newer installed, run the following commands.

```sh
git clone https://github.com/nehaiqoo-source/loopact.git
cd loopact
python3 -B server.py
```

Open [127.0.0.1:8743](http://127.0.0.1:8743) and choose **Try the demo**. Keep the terminal open. On macOS, you can also run `Start.command`. Install `uv` for local agent quotes. The first quote may download Python 3.12 and the pinned dependencies.

[Setup, deployment and tests](docs/setup.md) · [Agent setup](agents/README.md) · [Optional Ollama planner](agents/LOCAL_AI.md)

Geist and Lucide licenses are in [public](public/). Sample portraits come from Pravatar.
