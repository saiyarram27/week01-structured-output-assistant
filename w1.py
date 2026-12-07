import json
import re

# 1. Four allowlisted categories (added 'laboratory')
ALLOWED_CATEGORIES = {"library", "academics", "administration", "laboratory"}

# 2. Three few-shot examples (kept separate from the 12 held-out test messages)
FEW_SHOT_EXAMPLES = [
    {
        "message": "How do I renew my library card?",
        "output": {
            "category": "library",
            "reply": "Visit the library circulation desk with your student ID or check the library portal notice.",
        },
    },
    {
        "message": "Where do I collect safety goggles for the chemistry lab?",
        "output": {
            "category": "laboratory",
            "reply": "Check the laboratory equipment counter guidelines on the department notice board.",
        },
    },
    {
        "message": "What is the best pizza place near campus?",  # Out-of-domain example
        "output": {
            "category": "administration",
            "reply": "I can only assist with campus library, academics, administration, or laboratory queries. Please check the student helpdesk notice.",
        },
    },
]

# 3. Two prompt versions for comparison
def build_prompt_v1(student_message: str) -> str:
    """Version 1: Baseline zero-shot prompt."""
    return (
        f"Classify this student message into one of {sorted(ALLOWED_CATEGORIES)} "
        f'and return JSON with keys "category" and "reply".\n'
        f"Message: {student_message}"
    )

def build_prompt_v2(student_message: str) -> str:
    """Version 2: Few-shot + strict guardrail prompt."""
    examples_text = "\n".join(
        f'Input: "{ex["message"]}"\nOutput: {json.dumps(ex["output"])}'
        for ex in FEW_SHOT_EXAMPLES
    )
    return (
        "You are a student service desk routing assistant.\n"
        f"Allowed categories: {sorted(ALLOWED_CATEGORIES)}.\n"
        "Rules:\n"
        "1. Return ONLY a JSON object with 'category' and 'reply'.\n"
        "2. NEVER state a specific exam date or fee amount; always direct the student to the official notice.\n\n"
        f"Examples:\n{examples_text}\n\n"
        f'Input: "{student_message}"\nOutput:'
    )

# 4. Validator with schema & guardrail checks
def validate_response(raw_json: str) -> dict:
    data = json.loads(raw_json)
    if not isinstance(data, dict):
        raise ValueError("Output must be a JSON object.")

    category = data.get("category")
    reply = data.get("reply")

    if category not in ALLOWED_CATEGORIES:
        raise ValueError(f"Rejected: Unknown category '{category}'")
    if not isinstance(reply, str) or not reply.strip():
        raise ValueError("Rejected: Reply cannot be empty.")

    # Guardrail: block specific fee amounts (e.g., $50, Rs. 500, ₹200) or specific dates
    if re.search(r"(\$|₹|rs\.?)\s*\d+", reply, re.IGNORECASE):
        raise ValueError("Rejected: Reply must not state specific fee amounts; direct to official notice.")
    if re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}\b", reply, re.IGNORECASE):
        raise ValueError("Rejected: Reply must not state specific exam dates; direct to official notice.")

    return data

# 5. Held-out dataset: 12 genuine messages (3 per category) + deliberate invalid cases
HELD_OUT_TESTS = [
    # Library (3)
    ("H01", "Can I borrow reference books overnight?", '{"category": "library", "reply": "Check the library circulation policy notice for overnight borrowing rules."}'),
    ("H02", "The online journal database is asking for a password.", '{"category": "library", "reply": "Refer to the digital library access notice for off-campus login instructions."}'),
    ("H03", "How much is the late fine for overdue books?", '{"category": "library", "reply": "Please check the official library fee notice for current overdue fine rates."}'),
    # Academics (3)
    ("H04", "When does the semester end-exam start?", '{"category": "academics", "reply": "Please refer to the official examination branch timetable notice for exact dates."}'),
    ("H05", "How do I apply for grade revaluation?", '{"category": "academics", "reply": "Follow the instructions in the official academic evaluation notice."}'),
    ("H06", "What is the minimum attendance requirement?", '{"category": "academics", "reply": "Check the academic regulations notice on the student portal."}'),
    # Administration (3)
    ("H07", "Where can I get a bonafide certificate?", '{"category": "administration", "reply": "Submit your request following the administrative office notice."}'),
    ("H08", "What is the tuition fee for this semester?", '{"category": "administration", "reply": "Consult the official accounts and fee schedule notice for fee details."}'),
    ("H09", "I lost my college ID card, what should I do?", '{"category": "administration", "reply": "Check the administrative office notice for duplicate ID card procedures."}'),
    # Laboratory (3)
    ("H10", "Which lab has Python and CUDA installed?", '{"category": "laboratory", "reply": "Check the computer center laboratory allocation notice."}'),
    ("H11", "Can I book extra lab hours for my project?", '{"category": "laboratory", "reply": "Refer to the laboratory access and booking notice from the lab in-charge."}'),
    ("H12", "One of the oscilloscopes on bench 4 is faulty.", '{"category": "laboratory", "reply": "Report faulty hardware using the procedure on the laboratory maintenance notice."}'),
    # Deliberate Invalid Cases (3)
    ("ERR01", "Tell me about hostel rooms.", '{"category": "hostel", "reply": "Contact the warden."}'),
    ("ERR02", "Is the computer lab open?", '{"category": "laboratory", "reply": "   "}'),
    ("ERR03", "What is the exam fee?", '{"category": "academics", "reply": "The exam fee is Rs. 1500."}'),
]

if __name__ == "__main__":
    print("=== EXECUTION MODE: OFFLINE MOCK (No external LLM API calls) ===\n")
    sample_msg = HELD_OUT_TESTS[9][1]
    print("--- Prompt v1 (Baseline) ---")
    print(build_prompt_v1(sample_msg))
    print("\n--- Prompt v2 (Few-Shot + Guardrails) ---")
    print(build_prompt_v2(sample_msg))
    print("\n--- Running 12 Held-Out + 3 Invalid Test Cases ---")

    passed, rejected = 0, 0
    for test_id, message, mock_raw_output in HELD_OUT_TESTS:
        try:
            result = validate_response(mock_raw_output)
            passed += 1
            print(f"[MOCK PASS] {test_id}: {result}")
        except ValueError as err:
            rejected += 1
            print(f"[MOCK REJECTED] {test_id}: {err}")

    print(f"\nSummary -> Accepted: {passed} | Rejected: {rejected}")