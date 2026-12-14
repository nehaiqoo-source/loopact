# Loopact agents

Start the Loopact dashboard server first. Run these commands from the agents directory with uv installed.

```sh
uv run --python 3.12 --with-requirements requirements.txt loopact.py "Show the exchange"
uv run --python 3.12 --with-requirements requirements.txt loopact.py --limit 45 "Can I get 60 seconds?"
uv run --python 3.12 --with-requirements requirements.txt test_loopact.py
python3 -B test_gateway.py
```

The first two commands read the current proposal from http://127.0.0.1:8743/api/state. A local chat client sends a Fetch.ai ChatMessage and checks its acknowledgement. Loopact asks a separate editor uAgent for a duration quote. The editor caps its offer at the configured limit, which defaults to 30 seconds. Loopact checks the draft against the proposal minimum. Enter the agreed duration in the dashboard to request fresh approvals.

Messages travel between uAgents in one process. The SDK may contact the public Almanac for a contract version check at startup. The local path skips agent publication and registration. Quote handling uses deterministic rules and recognizes durations such as “45 seconds” and “30s”. The dashboard works independently of this optional bridge.

## Dashboard adapter

The server calls `agents.gateway.negotiate(state, text)` with a trusted snapshot. Install uv on the server PATH. The first request may download Python 3.12 and the pinned SDK packages. Each call runs in a fresh process. It passes service labels, revision and constraints over stdin. It omits names and activity logs. Up to three processes can run at once. The 35-second timeout and missing dependencies raise RuntimeError. Invalid prompt lengths raise ValueError.

A private exchange uses its supplied limits and never creates sample participants. A demo exchange uses a 45-second editor cap. In demo mode, mentioning two supported services previews an independent sample exchange. This preview assumes a one-second minimum. The dashboard requires a separate action to change the actual proposal.

## Test record

Python 3.12, uagents 0.26.1 and uagents-core 0.4.12. Local tests cover a counteroffer, an incompatible minimum, an exact quote, an empty search, sample matching and the private mode boundary. With the local demo server at revision 1, asking for 60 seconds with a 45-second limit returned a 45-second counteroffer. The proposal stayed at 30 seconds.

## Hosted chat and optional mailbox

[Chat with Loopact on ASI:One](https://asi1.ai/ai/agent1qg9uw86jsw27ju5a20pvr68h6tsg9uyt8467zfymrjsv6ek3a05mcjx68ca). On 14 December 2026 the hosted agent returned a three-person exchange and a 45-second counteroffer through ASI:One. Public mode uses only two fixed in-memory listings. It has no account linking or dashboard access. It cannot approve or edit exchanges. Each message needs the full offer and request.

To opt in, use a dedicated Agentverse account and supply a new private agent seed through the LOOPACT_AGENT_SEED environment variable. Keep it outside the repository. The following command enables mailbox registration and publishes the protocol manifest. Keep the agent running, then verify the agent profile in Agentverse and open its ASI:One chat. Send “I offer a landing page and need a 60-second launch video” to preview a three-person exchange and a 45-second counteroffer. Try “I offer a website for a logo” to see a direct swap.

```sh
uv run --python 3.12 --with-requirements requirements.txt loopact.py --publish --limit 45
```

[Fetch.ai Chat Protocol guide](https://innovationlab.fetch.ai/resources/docs/next/examples/chat-protocol/asi-compatible-uagents)

## Import a draft

When a chat request describes two supported services, the response can include a portable code such as LP1-PV-5-60. In a signed-in idle workspace choose Import agent draft, review the fields and submit to search real listings. The code carries plain preferences. It is neither a credential nor a verified identity. The public agent never receives account details, file contents or permission to approve exchanges.
