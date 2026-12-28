"""python -m checks.check_signing"""
import os
import shutil
import tempfile

# Set first, so this can never touch the real data folder.
os.environ["DUMROO_DATA_DIR"] = tempfile.mkdtemp()

import signing  # noqa: E402

key, other = signing.new_key(), signing.new_key()
public = signing.public_text(key)
message = {"sender": "quicksheets", "receiver": "principal", "job": 10, "type": "work",
           "content": {"kind": "worksheet", "answer_key": {"1": "5/6"}},
           "reason": "One sentence.", "time": "2026-12-28T04:00:00Z", "nonce": "abc"}
signed = signing.sign(message, key)

assert signing.verify(signed, public)
print("good message passes")

changes = {"sender": "brightpage", "receiver": "answer-checker", "job": 11, "type": "verdict",
           "content": {"kind": "worksheet", "answer_key": {"1": "2/5"}}, "reason": "Other.",
           "time": "2026-12-28T04:00:01Z", "nonce": "abd"}
assert set(changes) == set(message)
for field, value in changes.items():
    assert not signing.verify({**signed, field: value}, public), field
    assert not signing.verify({k: v for k, v in signed.items() if k != field}, public), field
assert not signing.verify({**signed, "extra": 1}, public)
print("editing or removing each of the", len(changes), "fields, or adding one, fails")

assert not signing.verify(signed, signing.public_text(other))
assert not signing.verify(signing.sign(message, other), public)
print("wrong key fails")

assert not signing.verify(message, public)
for bad in (None, 5, "", "not base64!!", "AAAA", signed["signature"] + "!", "é"):
    assert not signing.verify({**signed, "signature": bad}, public), bad
for bad_key in (None, 5, "", "not base64!!", "AAAA"):
    assert not signing.verify(signed, bad_key), bad_key
for bad_content in (float("nan"), {1, 2}, b"x"):
    assert not signing.verify({**signed, "content": bad_content}, public)
assert not signing.verify(None, public) and not signing.verify("text", public)
print("missing or garbage input returns False without crashing")

assert signing.verify(dict(reversed(list(signed.items()))), public)
print("key order does not matter")

signing.save_key("tester", key)
assert signing.verify(signing.sign(message, signing.load_key("tester")), public)
print("a saved key loads back and signs the same")

shutil.rmtree(os.environ["DUMROO_DATA_DIR"])
print("PASS")
