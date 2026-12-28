"""python -m checks.check_words: the plain-words check. Makes no Claude calls: claude.ask is faked."""
import asyncio
import copy

import claude
import sample
import words

CLEAR = "QuickSheets has a strong record, so I chose it."
calls = []


def answers(*queue):
    """The fake Claude gives these answers one by one. An exception is raised instead."""
    queue = list(queue)
    calls.clear()

    async def fake(prompt, system, schema, model, tools=(), timeout=120, retries=2,
                   on_attempt=None, should_stop=None):
        on_attempt()
        calls.append((prompt, retries, tools))
        got = queue.pop(0)
        if isinstance(got, Exception):
            raise got
        return copy.deepcopy(got)
    claude.ask = fake


def ask(retries=2, tries=None):
    tries = [] if tries is None else tries
    return asyncio.run(words.ask("p", "s", {}, "sonnet", retries=retries,
                                 on_attempt=lambda: tries.append(1), should_stop=lambda: False))


# ---- What code swaps by itself ----
for before, after in [
        ("answer-checker verified all 5 answers", "Answer Checker checked all 5 answers."),
        ("the make-math-worksheet skill fits.", "The making math worksheets skill fits."),
        ("Mon 30 min and Thu 30 mins.", "Mon 30 minutes and Thu 30 minutes."),
        ("It respects daily_limit.", "It respects daily limit."), (CLEAR, CLEAR)]:
    answers({"reason": before})
    assert ask() == {"reason": after} and len(calls) == 1, ask
print("PASS ids, codes and hard words are swapped by code, with no extra call")

for text in [*words.SWAPS, "minimum", "administration", "a min-max plan", *(a[1] for a in sample.AGENTS)]:
    assert words.facts(words.swap(text))[0] == words.facts(text)[0], text
assert words.swap("minimum check-mathX BrightPage Worksheet Maker") == \
    "minimum check-mathX BrightPage Worksheet Maker"
print("PASS a swap never changes a number, a name or part of a longer word")

# ---- What needs a rewrite ----
for text in ("The JSON was fine.", "It used wrong_ids to decide.", "Mon 30 and Thu 45.",
             "word " * 31 + "end.", "This one stops,"):
    assert words.problems(text), text
for text in (CLEAR, "Lesson on Mon for 30 minutes.", "1/2 + 1/3 = 5/6, not 2/5.",
             "It is a 30-minute lesson. Every other day is free!", "Mon 1 hour, Tue 30 minutes."):
    assert not words.problems(text), (text, words.problems(text))
assert not words.problems("Steps:\n1. Find a number\n3/6 + 2/6 = 5/6", "text")
assert not words.problems("Make the Bottoms Match", "title")
print("PASS technical words, codes, bare times, long and unfinished sentences are found")

BAD = "The payload for BrightPage has 5 answers and 1/2."
SHEET = {"questions": [{"id": 1, "a": "1/2", "op": "+", "b": "1/3", "reason": "payload"}],
         "answer_key": {"1": "5/6"}, "reason": BAD}
good = "The worksheet for BrightPage has 5 answers and 1/2."
tries, before = [], words.rewrites
answers(SHEET, {"0": good})
got = ask(tries=tries)
assert got == {**SHEET, "reason": good} and len(tries) == 2 and words.rewrites == before + 1
assert calls[1][1:] == (0, ()) and "payload" in calls[1][0] and "questions" not in calls[1][0]
print("PASS one rewrite of the text only; the questions and answer key are not sent or changed")

for second in ({"0": "The worksheet has 6 answers and 1/2 for BrightPage."}, {"0": "It has 5 answers and 1/2."},
               claude.ClaudeFailed("the usage limit is reached"), claude.Stopped("stopped")):
    answers(SHEET, second)
    assert ask() == SHEET and len(calls) == 2, second
answers(SHEET)
assert ask(retries=0) == SHEET and len(calls) == 1  # no tries left
answers({"reply": "The API says so.", "action": "open", "value": "map"})
assert ask()["reply"] == "The API says so." and len(calls) == 1
print("PASS a rewrite that changes a number or name, or fails, is dropped and the first text shown")

answers({"maker": {"agent": "quicksheets", "reason": "quicksheets is best"},
         "checker": {"agent": "answer-checker", "reason": "The schema fits."}},
        {"0": "Its skill fits."})
assert ask() == {"maker": {"agent": "quicksheets", "reason": "QuickSheets is best."},
                 "checker": {"agent": "answer-checker", "reason": "Its skill fits."}}
print("PASS a hire keeps the agent ids; only the reasons change")
print("PASS check_words")
