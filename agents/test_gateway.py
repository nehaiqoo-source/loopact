"""Exercise independent chat sessions through the standard-library HTTP adapter."""
from gateway import negotiate

prompt = "I offer a landing page and need a 60-second launch video"
state = dict(status="proposed", revision=1, seconds=30, minimum=20,
             people=[{"offer": v} for v in ("Landing page", "Logo design", "Launch video")])

if __name__ == "__main__":
    assert "Counteroffer: 45 seconds" in negotiate(state, "60s")
    assert "Sample match" in negotiate(state, prompt)
    private = dict(state, private=True, minimum=30, maximum=40)
    response = negotiate(private, prompt)
    assert "Sample match" not in response and "Counteroffer: 40 seconds" in response
    assert "No compatible offer" in negotiate(private, "10s")
    assert "still looking" in negotiate(dict(private, status="searching"), prompt)
    assert "compatible video limits" in negotiate(dict(private, maximum=None), "40s")
    try:
        negotiate(private, " ")
        raise AssertionError("Blank message accepted")
    except ValueError:
        pass
    print("7 gateway checks passed")
