# Optional local AI

Loopact tries Ollama at 127.0.0.1:11434 with the model qwen2.5:1.5b. Start Ollama and install that model if you want natural-language planning. The connector itself never pulls a model. Set LOOPACT_AI=0 before starting the server to disable it.

Ask “Can we do a one-minute reel with captions for Instagram?” The local model reads the prompt and chooses a scope proposal from five options. Suggestions can cover a vertical crop, supplied footage or one correction round. The dashboard applies only a duration change after review. It cannot commit anyone to a new deadline or extra work.

In demo mode, try “I can build a microsite for a promo reel of forty seconds”. When the planner recognizes both services, the agent can preview a sample exchange and generate a draft. Confirm the directions and quantities before import. The model can misinterpret informal requests.

The model receives only the text you type. Keep secrets out of it. The public sample and private account records are separate. Public ASI:One mode uses only the rules. Private mode skips all sample matches. If Ollama is absent, slow or returns malformed data, the local bridge falls back to explicit service names and durations. Try “I offer a landing page and need a 60-second video”.

Run python3 -B test_local_terms.py for the planner checks.
