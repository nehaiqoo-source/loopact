# Loopact setup and tests

[Back to the README](../README.md) · [Workflow guide](workflows.md)

## Pick a runtime

| Goal | Start here | What you need |
| --- | --- | --- |
| Try sample deals | [Hosted studio](https://loopact-skill-exchange.vercel.app/studio.html) or [deal manager](https://loopact-skill-exchange.vercel.app/deals.html) | A browser |
| Match real users | [Wallet workspace](https://loopact-skill-exchange.vercel.app/workspace.html#signin) | ASI Wallet, one address per participant |
| Run the original workspace | [server.py](../server.py) | Python 3.9+, plus `uv` for agent quotes |
| Deploy the hosted app | [deployment/](../deployment/) | Python 3.12 functions on Vercel and private Blob storage for real accounts |
| Run scheduled matching | [worker/](../worker/) | Optional Linux host with systemd and an Ed25519 key pair |

## Local workspace

From the repository root, run `python3 -B server.py`. Visit [the local homepage](http://127.0.0.1:8743) and keep the terminal open. On macOS, [Start.command](../Start.command) opens the same server. Stop it with Ctrl+C in its terminal.

If port 8743 is busy, use `PORT=18743 python3 -B server.py` and visit [the alternate address](http://127.0.0.1:18743). The standalone agent CLI assumes port 8743 by default.

- Choose **Try the demo** for sample participants. Ask “Can the editor do 60 seconds?” and review the counteroffer. Use **Activity** to reset the demo.
- Choose **Create account** to test files. Open a distinct browser profile for each participant and follow the [three-person example](workflows.md#try-a-three-person-exchange).
- Keep this loopback server local. Usernames, password records, exchanges and uploads live in `demo.sqlite3` by default. Set `LOOPACT_DB` to use another file. The local upload limit is 10 MB. There is no password recovery or automatic cleanup.
- For optional language assistance, see [Ollama planning](../agents/LOCAL_AI.md). Set `LOOPACT_AI=0` before starting the local server to disable it.

## Deploy the hosted app

The root server and the hosted app use different interfaces and storage. Deploy [deployment/](../deployment/) as the project root. Its [Vercel configuration](../deployment/vercel.json) serves `public/` and packages the Python API functions.

1. Pick your HTTPS origin. Set `ORIGIN` in [cloud.py](../deployment/cloud.py) to that exact origin without a trailing slash. The wallet flow checks the origin on POST requests.
2. Replace the production host in [skills.py](../deployment/skills.py) and [loopact.py](../deployment/loopact.py) so both swap drafts and project links return to your site. Review the legacy redirect in `vercel.json` and the ASI:One link in [index.html](../deployment/public/index.html) before publishing a fork.
3. Connect a dedicated **private** Vercel Blob store and confirm that the project has `BLOB_READ_WRITE_TOKEN`. Keep credentials server-side. Public simulations do not require a wallet. The signed-in workspace needs the store.
4. If you run the optional worker, configure `LOOPACT_TICK_PUBLIC` as described below. Redeploy after changing environment variables.
5. Open `/studio.html` and `/deals.html` on the deployed host. Try both public demos. Then sign in from the configured origin and run the [two-device quote test](../README.md#test-a-real-quote-on-two-devices).

The hosted pilot writes wallet fingerprints, session records, listings, tasks and room metadata to a SQLite snapshot in private Blob storage. Conditional writes protect against concurrent updates. File objects are stored separately. Treat the store as sensitive and keep credentials, local databases and agent seeds out of commits.

### Hosted chat and local mailbox

The public agent runs on Agentverse. The [hosted chat notes](../agents/HOSTED.md) include its address and a backend smoke test. Running the local server does not repoint that agent. A fork needs its own chat adapter configured to call its own `/api/negotiate` endpoint.

To run a separate mailbox agent on macOS, install `uv` and open [Agentverse.command](../Agentverse.command). The launcher creates `.runtime/agent.seed` and reuses it on later runs. Keep it private. Follow the registration instructions in the terminal and keep the process running. See [agents/README.md](../agents/README.md) for the CLI alternative.

## Optional background worker

New and edited listings trigger matching immediately. The separate worker checks waiting swaps and expired proposals every 15 minutes. It sends signed requests to `/api/sweep` and receives no account data. It does not host the website, process payments or send alerts.

For a new Linux installation, use a host with systemd, OpenSSL, Python 3 with `cryptography`, and the `flock` and `setpriv` utilities. Review [launch.sh](../worker/launch.sh) and [loopact.service](../worker/loopact.service) first. The example reserves numeric UID and GID 47291. Check that both are unused. Change the IDs consistently in both files if necessary.

1. As an administrator, copy `worker/check.py`, `worker/launch.sh` and `worker/loopact.service` to a root-owned `/opt/loopact` directory. Allow the worker to traverse the directory and read the script. Set the URL in `check.py` to your own deployed endpoint.
2. In that directory, generate a fresh **worker** key only on first installation. These commands preserve an existing key and print only the public value.

```sh
cd /opt/loopact
umask 077
test -e tick.key || openssl genpkey -algorithm ED25519 -out tick.key
openssl pkey -in tick.key -pubout -outform DER | openssl base64 -A
echo
```

3. Set the printed public value as `LOOPACT_TICK_PUBLIC` on Vercel and redeploy. Keep the VPS clock synchronized.
4. Run `sh launch.sh` as an administrator. It enables the service through links under `/etc/systemd/system` and starts it. The unit runs the worker without root privileges, starts at boot and retries ten seconds after a process exit.
5. Check `systemctl is-enabled loopact.service`, `systemctl is-active loopact.service` and `tail -n 5 /opt/loopact/worker.log`. A successful sweep logs `OK`. The worker also uses a lock to prevent duplicate runs.

## Test commands

Run these from the repository root with Python 3 and `uv`. The agent checks can take longer on a cold start. The following commands use POSIX shell syntax.

```sh
python3 -B -m unittest test_server test_exchange
uv run --python 3.12 --with-requirements deployment/requirements.txt python -B tests/test_wallet.py
uv run --python 3.12 --with-requirements deployment/requirements.txt python -B tests/test_manager.py
LOOPACT_DELEGATES=1 uv run --python 3.12 --with-requirements deployment/requirements.txt python -B tests/test_market.py
(
  cd agents
  python3 -B test_local_terms.py
  python3 -B test_gateway.py
  uv run --python 3.12 --with-requirements requirements.txt python -B test_loopact.py
)
```

For the [browser smoke test](../tests/browser/brief.mjs), use Node.js, npm and Google Chrome. This example installs Playwright Core in a temporary directory. The test checks mobile layout, stale brief protection, undo, rebuilding and the agent draft link. It needs no wallet.

```sh
tmp=$(mktemp -d)
cp tests/browser/brief.mjs "$tmp/"
npm install --prefix "$tmp" --no-save --no-package-lock playwright-core
node "$tmp/brief.mjs"
```

To check a different deployment, set `LOOPACT_BASE` to its HTTPS origin before running Node.
