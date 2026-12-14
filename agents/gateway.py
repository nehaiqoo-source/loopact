"""Standard-library-only gateway. Run each session in its own isolated process."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from threading import BoundedSemaphore

BASE = Path(__file__).resolve().parent
SLOTS = BoundedSemaphore(3)


def negotiate(state, text):
    if not isinstance(text, str) or not 1 <= len(text.strip()) <= 500 or len(text) > 500:
        raise ValueError("Send a message between 1 and 500 characters.")
    uv = shutil.which("uv")
    if not uv:
        raise RuntimeError("Install uv and restart the server to use Fetch.ai agents.")
    # Send no identifying data, event logs or uploaded files to the child.
    clean = {k: state[k] for k in ("status", "seconds", "minimum", "maximum", "revision",
                                    "private", "paused", "expires") if k in state}
    clean["people"] = [{"offer": p["offer"]} for p in state["people"]]
    if not SLOTS.acquire(blocking=False):
        raise RuntimeError("All agent slots are busy. Please retry in a moment.")
    try:
        result = subprocess.run(
            [uv, "run", "--no-project", "--python", "3.12", "--with-requirements",
             "requirements.txt", "python", "-B", "gateway.py"],
            input=json.dumps([clean, text.strip()]), capture_output=True, text=True,
            timeout=35, cwd=BASE, check=True,
        )
        return json.loads(result.stdout.splitlines()[-1])
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Fetch.ai timed out. Check uv dependencies and retry.") from exc
    except (OSError, IndexError, ValueError, subprocess.CalledProcessError) as exc:
        raise RuntimeError("Fetch.ai is unavailable. Run the checks in agents/README.md.") from exc
    finally:
        SLOTS.release()


if __name__ == "__main__":
    import asyncio
    from loopact import demo
    snapshot, prompt = json.load(sys.stdin)
    maximum = snapshot.get("maximum", None if snapshot.get("private") else 45)
    if type(maximum) is not int or not 1 <= maximum <= 60:
        maximum = 0
    print(json.dumps(asyncio.run(demo(prompt, maximum, lambda: snapshot))))
