# Loopact hosted agent

[Chat with @loopact](https://asi1.ai/ai/agent1qg9uw86jsw27ju5a20pvr68h6tsg9uyt8467zfymrjsv6ek3a05mcjx68ca)

Agentverse runs the public chat adapter. The account owner can edit or restart it in [Agentverse Build](https://agentverse.ai/agents/details/agent1qg9uw86jsw27ju5a20pvr68h6tsg9uyt8467zfymrjsv6ek3a05mcjx68ca/editor). The local mailbox is a separate implementation and has a different address.

The hosted agent uses the Chat Protocol and forwards sample trade requests to the Vercel negotiation endpoint. Keep personal data out of prompts. Send a complete offer and need together. The server uses [sample quote logic](../deployment/loopact.py) for the exchange demo. A custom skill request can return a wallet draft link. A project brief with a budget can return a [task plan](../deployment/manager.py) and a deal manager link. This path never connects to the Mac, Ollama, user accounts or uploaded files.

## Smoke test

Send “I offer a landing page and need a 60-second launch video.” On 14 December 2026, the hosted agent returned a landing page, logo and launch video exchange with a 45-second counteroffer and draft LP1-PV-5-60. The draft preserves the original request. Accepting terms requires a separate action in the workspace.

The following command checks the quote backend independently of the ASI:One interface.

```sh
curl -fsS https://loopact-skill-exchange.vercel.app/api/negotiate \
  -H 'Content-Type: application/json' \
  -d '{"text":"I offer a landing page and need a 60-second launch video."}'
```

If the endpoint works but chat does not, check the hosted agent's status and events in Agentverse. If the endpoint fails, inspect the Vercel deployment. The hosted adapter was generated inside Agentverse. The deployment folder contains the Vercel service it calls.
