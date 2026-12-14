import asyncio
from loopact import demo, public_sample

def state():
    return dict(status="proposed", revision=1, seconds=30, minimum=20,
                people=[{"offer": v} for v in ("Landing page", "Logo design", "Launch video")])

def run():
    output = asyncio.run(demo("I need a 60-second video", 45, state))
    print(output)
    assert "Counteroffer: 45 seconds" in output
    assert "agreed minimum" in asyncio.run(demo("10s", 45, state))
    assert "Draft offer: 30" in asyncio.run(demo("30s", 45, state))
    assert "still looking" in asyncio.run(demo("inspect", 45, lambda: {"status": "searching","people":[]}))
    sample = asyncio.run(demo("I offer a landing page and need a 60 second launch video. Find a sample exchange and negotiate the video length.", 45, public_sample))
    assert "LP1-PV-5-60" in sample and "Counteroffer: 45 seconds" in sample and "3 → 1" in sample
    assert "2 → 1" in asyncio.run(demo("I offer a website for a logo", 45, public_sample))
    assert "No sample match" in asyncio.run(demo("I offer a website for a logo in 1 hour", 45, public_sample))
    print("7 checks passed")

if __name__ == "__main__":
    run()
