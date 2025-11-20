# processor.py
import json
from redactor import LogRedactor
from duplicate_checker import DuplicateChecker
from ai_debugger import AIDebugger

redactor = LogRedactor()
checker = DuplicateChecker()
debugger = AIDebugger()

def _parse_ai_for_meta(ai_result_str):
    """
    Try to parse JSON from AI result and extract severity/category keys.
    Returns (severity, category). May be (None, None) if not present.
    """
    try:
        parsed = json.loads(ai_result_str) if isinstance(ai_result_str, str) else ai_result_str
        severity = parsed.get("severity") or parsed.get("Severity") or parsed.get("severity_rating")
        category = parsed.get("error_category") or parsed.get("category") or parsed.get("issue_type")
        return severity, category
    except Exception:
        return None, None

def process_log(log_text):
    """
    Full pipeline:
     - redact
     - hash
     - check exact duplicate (returns ai_result string if found)
     - check similarity (returns ai_result string if found)
     - otherwise call AI, store result, and return it
    Returns: (ai_result_string, status_string)
    Status string one of: "EXACT_DUPLICATE", "SIMILAR_MATCH", "NEW_ANALYSIS"
    """
    # 1️⃣ Redact
    cleaned = redactor.redact(log_text)

    # 2️⃣ Hash
    log_hash = checker.compute_hash(cleaned)

    # 3️⃣ Exact duplicate?
    duplicate_ai = checker.is_exact_duplicate(log_hash)
    if duplicate_ai:
        return duplicate_ai, "EXACT_DUPLICATE"

    # 4️⃣ Similar?
    similar_ai = checker.find_similar(cleaned)
    if similar_ai:
        return similar_ai, "SIMILAR_MATCH"

    # 5️⃣ Fresh Log → Run AI Debugger (this returns a string - JSON string recommended)
    ai_result = debugger.analyze(cleaned)
    if ai_result is None:
        ai_result = '{"root_cause":"Unknown","explanation":"No analysis returned","fix_steps":"","severity":"Low","error_category":"Unknown"}'

    # 6️⃣ Try to parse severity/category then save everything in cache
    severity, category = _parse_ai_for_meta(ai_result)
    checker.store_result(log_hash, cleaned, ai_result, severity=severity, category=category)

    return ai_result, "NEW_ANALYSIS"
