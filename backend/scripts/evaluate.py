import re
import time

from app.services.answering import Turn, answer_question

VIDEO_ID = "Gfr50f6ZBvo"
NOT_FOUND = "i couldn't find"

ALPHAFOLD_HISTORY = [
    Turn(
        question="What does the video say about AlphaFold?",
        answer="AlphaFold 2 can predict a protein's 3D structure in seconds. "
        "Experimentally it took a PhD student their whole PhD for one protein.",
    )
]

# (kind, question, (earliest, latest) start second of a good citation, or None)
CASES = [
    ("answer", "What does the video say about AlphaFold and protein folding?", (2200, 2750)),
    ("answer", "How long did it traditionally take to find one protein's structure?", (2400, 2540)),
    ("answer", "How many proteins are in the human proteome they predicted?", (2400, 2540)),
    ("answer", "What is described as a big part of solving AGI?", (330, 420)),
    ("partial", "In what year will AGI arrive?", None),
    ("off_topic", "How do I bake sourdough bread?", None),
    ("off_topic", "What is the capital of France?", None),
    ("answer", "How long did the experimental way take?", (2400, 2540), ALPHAFOLD_HISTORY),
    ("answer", "And how many proteins did it predict over Christmas?", (2400, 2540), ALPHAFOLD_HISTORY),
    ("off_topic", "What is the capital of France?", None, ALPHAFOLD_HISTORY),
]


def find_problems(kind, window, answer) -> list[str]:
    text = answer.text.strip().replace("’", "'")
    said_not_found = text.lower().startswith(NOT_FOUND)
    problems = []

    if kind == "answer":
        if said_not_found:
            problems.append("said not found")
        if not answer.sources:
            problems.append("no citations")
        elif window and not any(window[0] <= s.start <= window[1] for s in answer.sources):
            problems.append("no citation from the expected part")
    else:
        first_sentence = re.split(r"(?<=[.!?])\s", text, maxsplit=1)[0]
        if not said_not_found:
            problems.append("did not start with 'I couldn't find'")
        if "[" in first_sentence:
            problems.append("citation on the not-found sentence")
        if kind == "partial" and first_sentence.lower() == "i couldn't find this in the video.":
            problems.append("did not name the missing detail")
        if kind == "off_topic" and answer.sources:
            problems.append("cited sources for an off-topic question")

    return problems

def main() -> None:
    passed = 0
    for number, (kind, question, window, *rest) in enumerate(CASES, start=1):
        history = rest[0] if rest else None 
        answer = answer_question(VIDEO_ID, question, history=history)
        problems = find_problems(kind, window, answer)
        passed += not problems

        print(f"\n{number}. [{'FAIL' if problems else 'PASS'}] {question}")
        for problem in problems:
            print(f"   - {problem}")
        print(f"   {answer.text}")

        time.sleep(5)  # stay gentle on the free-tier rate limit

    print(f"\nScore: {passed}/{len(CASES)}")


if __name__ == "__main__":
    main()