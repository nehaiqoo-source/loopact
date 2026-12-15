# Using Loopact

[Back to the README](../README.md) · [Open the wallet workspace](https://loopact-skill-exchange.vercel.app/workspace.html#signin)

## Skill exchanges

A wallet can have one current swap listing. Choose **New request** and enter what you offer and need. Set your available hours, target hours, minimum acceptable hours and delivery date. The server checks the earliest shared deadline in UTC. For launch videos it also checks duration limits.

You can enter your own skill names. Common aliases such as “search engine optimization” and “SEO” match. Other labels need the same spelling after normalization. The draft parser recognizes a few patterns in English, Hindi, Hinglish, Spanish and French. Try `Photography → SEO` when a sentence fails.

Other signed-in members can browse a waiting request only if you choose to share it. Matched participants can read each other’s briefs. Keep contact details and secrets out of the brief.

### Try a three-person exchange

Use three distinct wallets or three separate local accounts in different browser profiles. Make the dates and hour limits compatible.

| Participant | Offers | Needs |
| --- | --- | --- |
| Developer | Landing page | Launch video |
| Designer | Logo design | Landing page |
| Editor | Launch video | Logo design |

Select **Find my exchange** in each account. A compatible direct swap takes priority. Search examines up to 20,000 candidate steps, so it can miss a possible trade. If someone leaves before approval, Loopact can look for a replacement.

A counteroffer clears earlier approvals. Once everyone agrees, each participant sends a preview to their recipient. The recipient can ask for one correction. A second rejection pauses the exchange. After everyone approves previews, upload final files. Each recipient can download their incoming final file once everyone has uploaded. Save a copy before starting another exchange.

A recipient can rate the provider when accepting a delivery. The profile shows completed exchanges, average stars and vote count. One person can control multiple wallets. A paused exchange requires manual intervention.

## Project deals

[Open the deal manager](https://loopact-skill-exchange.vercel.app/deals.html). You can add up to eight tasks. If you change the brief, rebuild the plan or restore the previous brief before comparing offers or saving.

Each provider sets a fee, scope, turnaround, accepted skill and credit per hour. **My preferences** stores your default skill, planning rate and sorting choice with your wallet. Your bio and HTTPS portfolio link appear on your quotes. You can prioritize the lowest cash payment, fewest trade hours, fastest delivery or lowest combined value.

Open or refresh a project to see up to ten compatible quotes per task. Sending a proposal shares that task with the selected provider. A pending proposal reserves cash and hours. Withdrawal releases them. Active and completed tasks continue to count against the project budget. Only projects whose tasks are all open can be edited.

**Enable alerts** requests browser permission and checks for changes every 90 seconds while the tab stays open. Background tabs may update less often. Use **Refresh offers** for an immediate check.

### What the file checks cover

Unlike group swaps, project deals allow a recipient to download an incoming file as soon as it is delivered. A cash-only task needs just the provider’s file. If the deal includes trade hours, the client also delivers the agreed return file.

Project deliveries have a 3 MB limit. Loopact records a SHA-256 fingerprint and verifies it on download.

| File | Check |
| --- | --- |
| TXT | Readable UTF-8 text and an optional required phrase |
| ZIP | Archive entries, optional required filename and an HTML entry for landing pages |
| PNG or JPG | Image format and dimensions. Logo PNGs must have transparency and measure at least 512 × 512 pixels. |
| PDF, MP3 or MP4 | Basic file markers only |

A file can pass these checks and still miss the brief. Review the content before accepting. Where a [browser language model](https://developer.chrome.com/docs/ai/prompt-api) is installed and ready, the client can request feedback on the first 5,500 characters of an incoming TXT file. The model cannot approve work, send a proposal or change a budget.
