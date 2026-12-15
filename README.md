# Loopact

A developer needs a launch video. The editor needs a logo. A designer offers that logo in exchange for a landing page. Loopact finds this three-person exchange, negotiates a workable video length and asks everyone to approve the same proposal.

[Chat with Loopact on ASI:One](https://asi1.ai/ai/agent1qg9uw86jsw27ju5a20pvr68h6tsg9uyt8467zfymrjsv6ek3a05mcjx68ca) · [Open the public demo](https://loopact-skill-exchange.vercel.app/) · [Watch the 57-second walkthrough](https://loopact-skill-exchange.vercel.app/demo.mp4)

![Loopact exchange workspace](docs/workspace.png)

## Fetch.ai integration

In ASI:One, send “I offer a landing page and need a 60-second launch video.” The public @loopact agent runs on Agentverse and uses the deployed Vercel quote API. No local server is required for this chat. The optional mailbox version has a separate address.

Ask “Can the editor do 60 seconds?” The chat agent acknowledges the request, asks an editor uAgent for a quote and compares the response against the requester's minimum. Try a counteroffer, then withdraw Alex. The replacement has to satisfy both sides of the exchange. Everyone reviews the new terms.

- **Public sandbox** uses sample profiles and Fetch.ai uAgents. The tab stores demo actions and the server replays them. Deploy the deployment directory as a standalone Vercel project. No credentials or private database are needed.
- **Local workspace** supports separate accounts, real user listings, direct and circular trades, corrections and recipient-only file handoffs. Optional [Ollama planning](agents/LOCAL_AI.md) interprets informal requests and suggests scope. Hard limits remain explicit.
- **Agentverse mailbox** runs a separate sample agent. On macOS run Agentverse.command, keep it open, and connect your agent through the inspector URL in the terminal. The first run creates an identity in .runtime. Keep it private. [Agent setup](agents/README.md)

## Wallet workspace

[Sign in with ASI Wallet](https://loopact-skill-exchange.vercel.app/workspace.html#signin) in a browser with the ASI Wallet extension. An ADR-36 message proves control of a Fetch address. Check the origin, wallet address and five-minute expiry in the wallet prompt. Never share a recovery phrase. The login does not send a transaction. Returning with the same address opens the same pseudonymous profile.

In the wallet workspace, create a request or import the LP1 code from chat. Real listings only match other signed-in participants. Participants review previews before submitting final files. Downloads are restricted to the recipient and unlock once all final files have been submitted. Uploads are limited to 3 MB each.

The hosted pilot uses private Vercel Blob storage. A small SQLite snapshot holds wallet fingerprints, sessions, challenge records, listings and room metadata. Conditional writes guard against concurrent updates. File objects are stored separately. Use non-sensitive test files only. Operators have storage access and the pilot does not automate deletion or scan uploads.

To deploy your own instance, connect a dedicated private Blob store to the Vercel project, update ORIGIN in deployment/cloud.py to your HTTPS site, and deploy the deployment folder. Keep all storage credentials out of Git. Run wallet checks with `uv run --python 3.12 --with cryptography --with bech32 python -B tests/test_wallet.py`.

## Local workspace

## Start

Double-click Start.command on macOS or run `python3 -B server.py` with Python 3.9 or newer. Open [Loopact](http://127.0.0.1:8743). Keep the terminal running. Install uv for agent quotes. The first quote may download Python 3.12 and Fetch.ai packages.

## Two-minute demo

1. Click **Try the demo**. The three arrows represent work going from provider to recipient.
2. Under **Ask agent**, ask “Can the editor do 60 seconds?” The sample editor can offer 45. Review the quote and send the counteroffer.
3. Approve for Ankit, then withdraw Alex. Riya joins the new proposal. All participants need to approve again.
4. Use the sample controls to mark submissions and accept work. Activity shows the sequence. Reset demo restores the sample.
5. Ask “I offer a landing page and need a 60 second video”. The reply includes a portable draft code. Create an account and use **Import agent draft** to review it before searching. Codes carry only offer, need, hours and target duration. A draft never logs anyone in or authorizes an exchange.

## Try an exchange with files

Use three distinct browser profiles on the same machine. Tabs sharing a login cookie represent the same person. Each profile needs its own username and a unique password. The app supports one current listing per account.

| Participant | Offers | Requests |
|---|---|---|
| Developer | Landing page | Launch video |
| Designer | Logo design | Landing page |
| Editor | Launch video | Logo design |

Set compatible deadlines and duration ranges. Each person clicks **Find my exchange**. Matching runs as listings arrive. Workspaces refresh every three seconds. Direct swaps take priority. A fourth compatible listing can replace a departing editor before approval.

Review the proposal in each account. A duration change clears approvals. After everyone agrees, each person uploads a preview and reviews their incoming work. One correction is allowed. Upload final files after all previews are approved. Only the recipient can download a final file, and only after all participants submit. Save a copy before starting another request.

## Boundaries

- This local pilot uses Python's HTTP server on loopback, SQLite and username/password accounts. Keep it off the public internet. It has no password recovery, hosted access, automatic deletion, malware scanner or file encryption at rest. Use non-sensitive test files up to 10 MB. Uploaded content is untrusted.
- Data persists in demo.sqlite3. Exclude it from source control. The person running this machine can read it. A paused exchange requires manual intervention. There is no dispute console.
- Time budgets are recorded for users. Personal matching checks service compatibility, date and duration bounds. Agree on detailed specifications with collaborators separately.
- Fetch.ai agents exchange structured messages locally and use explicit rules for supported services and duration quotes. The sample roster is separate from account matches. Publication is opt-in. See [agent setup](agents/README.md).

## Checks

Run `python3 -B -m unittest test_server test_exchange` in this directory. Inside agents, run `python3 -B test_gateway.py` and `uv run --python 3.12 --with-requirements requirements.txt python -B test_loopact.py`.

Geist and Lucide licenses are in public. Demo portraits come from Pravatar.

## Archil Holiday Hackathon · Delivery Agent

[Check a delivered MP4](https://loopact-skill-exchange.vercel.app/verify.html) against the agreed video length. A 30-second draft for a 45-second agreement triggers a revision. A corrected 45-second export passes the duration check. The agent reads the movie and video track metadata, including dimensions and sample offsets. The tolerance is half a second. It does not decode frames or judge quality.

The server processes the video in a temporary file, then sends a JSON report to a dedicated Archil disk using the Python SDK. The report includes a SHA-256 fingerprint, the target duration, measured duration, resolution and verdict. It excludes the video, original filename and account details. The API reads the saved object back before returning its random report ID. A reviewer with the ID can reopen the report without the original file. Keep IDs private. Reports have no automatic deletion. Use non-sensitive examples.

For a separate deployment, set ARCHIL_API_KEY and ARCHIL_DISK_ID as server-side secrets. Set ARCHIL_REGION to match your disk (default aws-us-east-1). Deploy the deployment directory to Vercel. Without storage access, the checker labels results as unsaved and does not issue IDs.

Run the parser tests from the repo root with `python3 -B -m unittest discover -s tests -p test_video_check.py`. To check the integration with your own non-sensitive sample, run

```sh
curl -fsS -H 'Content-Type: video/mp4' --data-binary @sample.mp4 'https://loopact-skill-exchange.vercel.app/api/verify?seconds=45'
curl -fsS "https://loopact-skill-exchange.vercel.app/api/verify?id=$REPORT_ID"
```
