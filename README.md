# Loopact

You take product photos and need SEO help. The person who can help wants a Python developer. Loopact looks for a chain of people whose skills fit together, then asks each person’s Fetch.ai agent how many hours they can offer.

[Try a five-person trade](https://loopact-skill-exchange.vercel.app/studio.html) · [Open your wallet workspace](https://loopact-skill-exchange.vercel.app/workspace.html#signin) · [Watch the narrated demo](https://loopact-skill-exchange.vercel.app/launch.mp4)

## Hire for a project

[Open the deal manager](https://loopact-skill-exchange.vercel.app/deals.html). Try “I need a website, logo and marketing for my startup. I have ₹5,000 and 20 hours of Python development. Launch in 15 days.”

The planner suggests three editable tasks totaling 16 hours. At the example rate of ₹500 per hour, that comes to ₹8,000. Try **Spend less cash** and **Trade fewer hours** to compare combinations of fictional quotes. The sample prices are assumptions. No provider gets a message.

### Try a real quote with two wallets

1. As a provider, sign in and choose **Offer a service**. List Digital marketing for ₹3,500 with a three-day turnaround. Accept up to five hours of Python development at ₹500 per hour.
2. With a different wallet, save the startup plan. The marketing task should show a quote of ₹1,000 plus five hours. Review the scope and explicitly send the proposal.
3. In the provider inbox, counter with ₹1,500 plus four hours. Approve from the project wallet. This leaves ₹3,500 and 16 trade hours for the other tasks.
4. Upload both deliveries. Each recipient can download the file, request changes or accept the result. Cash settlement is outside Loopact. Acceptance does not confirm payment.

The manager looks for services listed here when you open or refresh the project. Providers set a price, optional skill credit, turnaround and scope. Quotes must fit the remaining budget and deadline. The app ranks up to ten by estimated cost and turnaround. Sending a proposal runs a Fetch.ai message exchange between two temporary agents. They use numeric limits and never receive wallets or uploaded files. Editing an uncommitted project invalidates old quotes. Pending, active and completed tasks count against the budget; withdrawing a pending proposal releases it.

### Preferences and updates

Under **My preferences**, save a default skill and hourly planning rate, then pick how to rank offers. You can prioritize the lowest cash payment, fewest trade hours, fastest delivery or lowest combined value. A provider can add a short bio and an HTTPS portfolio link to their quotes. Preferences stay with the signed-in wallet. **Enable alerts** asks for browser permission and checks for updates every 90 seconds while this tab stays open. Background tabs may update less often.

On browsers with an installed, ready [Prompt API model](https://developer.chrome.com/docs/ai/prompt-api), **Suggest tasks on this device** drafts an editable task list. The normal planner still works without this model. The optional text review reads up to 5,500 characters of an incoming text delivery and compares them with the brief. The model has no authority to approve, contact a provider or change the budget.

### What the checks cover

The brief parser uses a small task catalog and preset hours. Add missing skills manually. Planning estimates are editable. The manager does not search third-party freelance sites. The separate skill exchange still supports two to five participants.

Deliveries are limited to 3 MB. Loopact records SHA-256 fingerprints and can check a required text phrase, ZIP entry, HTML file presence or image dimensions. Logo PNGs need transparency and at least 512 pixels on each side. PDF, MP3 and MP4 checks inspect file markers only. Review quality and content yourself. Files are not scanned for malware. The pilot has no automatic storage cleanup, escrow or dispute service. Use non-sensitive test material.

Run the manager tests with `uv run --python 3.12 --with-requirements deployment/requirements.txt python -B tests/test_manager.py`.

## Try changing the deal

The studio starts with five sample partners including you. Set your minimum to five hours. Kai can only offer three, so no deal goes through. Lower your minimum to two and run it again. You offer four hours of photography and get three hours of SEO. The other participants review their own commitments.

The studio uses a disposable database. Follow the wallet link to review your own request. Sample partners never enter the live marketplace.

## How real exchanges work

- Type any skill in the offer and request fields. Common aliases like “SEO” and “search engine optimization” match. Other labels need the same spelling after case and whitespace normalization. Try “Photography → SEO” for a draft. The parser recognizes a few sentence patterns in English, Hindi, Hinglish, Spanish and French. It can miss informal phrasing.
- Set the most time you can give, your target and your minimum. Keep the brief specific. A listing stays private unless you choose to show it to signed-in members. Matches can read each other’s briefs.
- The server looks for a direct swap first, then loops of up to five people. It checks deadlines, hours and any video limits. It considers up to 20,000 candidate steps per search. It does not promise the best possible trade.
- Once a group fits, one short-lived Fetch.ai uAgent per person requests a quote from their provider. Agents use the limits saved with each listing. A counteroffer clears earlier approvals. Work starts only when everyone approves.
- After the final handoff, recipients can rate their provider. Profiles show completed trades, average stars and vote count. These are wallet histories. A wallet does not establish a unique human identity.

## Background matching

A new or changed listing triggers a search even if other participants are offline. A separate worker calls a signed maintenance endpoint every 15 minutes to check waiting listings and clear expired proposals. Its response has no account data. The worker stores its signing key on the VPS. The web project keeps only the public verification key in `LOOPACT_TICK_PUBLIC` (base64 DER Ed25519). Never commit the signing key. For a separate deployment, generate your own pair.

The installed worker runs from `/opt/loopact` under an unprivileged numeric UID. The systemd unit starts at boot and retries ten seconds after a crash. Check it with `systemctl status loopact.service`. The unit and application files stay under `/opt/loopact`. Only the service links live under `/etc/systemd/system`. The web app can still match new requests while the worker is down.

[Chat with Loopact on ASI:One](https://asi1.ai/ai/agent1qg9uw86jsw27ju5a20pvr68h6tsg9uyt8467zfymrjsv6ek3a05mcjx68ca) · [Open the public demo](https://loopact-skill-exchange.vercel.app/) · [Watch the 57-second walkthrough](https://loopact-skill-exchange.vercel.app/demo.mp4)

![Loopact exchange workspace](docs/workspace.png)

## Fetch.ai integration

In ASI:One, send “I offer a landing page and need a 60-second launch video.” For custom work, try “I offer photography and need SEO.” The backend returns a link to review the request in the wallet workspace. The public @loopact agent runs on Agentverse and uses the deployed Vercel quote API. No local server is required for this chat. The optional mailbox version has a separate address.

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
- The legacy local interface has fewer controls than the hosted wallet workspace. Matching checks skill, hours, dates and video limits. Agree on detailed specifications with collaborators separately.
- Fetch.ai agents exchange structured messages locally and use explicit rules for supported services and duration quotes. The sample roster is separate from account matches. Publication is opt-in. See [agent setup](agents/README.md).

## Checks

Run `python3 -B tests/test_market.py` for marketplace checks. To exercise the message protocol, run `LOOPACT_DELEGATES=1 uv run --python 3.12 --with-requirements deployment/requirements.txt python -B tests/test_market.py`. Run `python3 -B -m unittest test_server test_exchange` in this directory. Inside agents, run `python3 -B test_gateway.py` and `uv run --python 3.12 --with-requirements requirements.txt python -B test_loopact.py`.

Geist and Lucide licenses are in public. Demo portraits come from Pravatar.
