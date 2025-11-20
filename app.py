# app.py
import streamlit as st
from utils import validate_file
from db_layer import ensure_schema, insert_cache
import os
from datetime import datetime

# Create redacted_files directory if it doesn't exist
REDACTED_FILES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'redacted_files')
os.makedirs(REDACTED_FILES_DIR, exist_ok=True)

# Try to import your processor (redact/hash/duplicate/ai pipeline)
try:
    from processor import process_log
except Exception:
    process_log = None

# Ensure DB schema exists
ensure_schema()

st.set_page_config(page_title="AI Bug Tracker", layout="wide")
st.title("🛠️ AI Bug Tracker — Smart Debug Assistant")
st.subheader("Upload a log file to analyze (redaction → dedup → AI → cache)")

uploaded_file = st.file_uploader("📂 Upload log (.log, .txt, .json)", type=["log", "txt", "json"])

if uploaded_file:
    st.info(f"**File Name:** {uploaded_file.name}")
    st.info(f"**File Size:** {uploaded_file.size / 1024:.2f} KB")

    valid, file_content = validate_file(uploaded_file)
    if not valid:
        st.error(file_content)

    else:
        st.success("File validated successfully!")

        # ----------------------------------------------------
        # 1️⃣ PARALLEL PREVIEW → Original + Redacted Content
        # ----------------------------------------------------
        from redactor import LogRedactor
        _preview_redactor = LogRedactor()
        preview_redacted = _preview_redactor.redact(file_content)

        col1, col2 = st.columns(2)

        with col1:
            st.text_area("📝 Original Log (Unredacted)", file_content, height=350)

        with col2:
            st.text_area("🔒 Redacted Preview (PII Removed)", preview_redacted, height=350)

        # ----------------------------------------------------
        # 2️⃣ Save raw uploaded file to local path
        # ----------------------------------------------------
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        saved_name = f"{timestamp}_{uploaded_file.name}"
        local_path = os.path.join(REDACTED_FILES_DIR, saved_name)

        with open(local_path, "wb") as f:
            f.write(uploaded_file.getvalue())

        st.info(f"📁 Saved uploaded file to `{local_path}`")

        # ----------------------------------------------------
        # 3️⃣ PROCESS (Redact → Hash → Duplicate → AI → Cache)
        # ----------------------------------------------------
        if st.button("🔍 Analyze Log"):

            with st.spinner("Processing (redact → dedup → maybe AI)..."):

                if process_log is None:
                    # ------------------------------------------------
                    # Fallback Mode (no processor.py available)
                    # ------------------------------------------------
                    from duplicate_checker import DuplicateChecker
                    from redactor import LogRedactor

                    checker = DuplicateChecker()
                    redactor = LogRedactor()

                    redacted = redactor.redact(file_content)
                    h = checker.compute_hash(redacted)

                    duplicate = checker.is_exact_duplicate(h)
                    if duplicate:
                        ai_result = duplicate[0]
                        status = "EXACT_DUPLICATE"
                    else:
                        ai_result = '{"root_cause":"Simulated","explanation":"Simulated analysis","fix_steps":"Check DB","severity":"Medium","category":"Database"}'
                        checker.store_result(h, redacted, ai_result)
                        status = "NEW_ANALYSIS"

                    insert_cache(
                        h, redacted, ai_result,
                        severity="Medium", category="Database",
                        original_filename=uploaded_file.name,
                        original_path=local_path
                    )

                else:
                    # ------------------------------------------------
                    # REAL Pipeline (processor.py)
                    # ------------------------------------------------
                    ai_result, status = process_log(file_content)

                    try:
                        import json
                        parsed = json.loads(ai_result)
                        severity = parsed.get("severity")
                        category = parsed.get("error_category") or parsed.get("category")
                    except Exception:
                        severity = None
                        category = None

                    from redactor import LogRedactor
                    from duplicate_checker import DuplicateChecker

                    redactor = LogRedactor()
                    checker = DuplicateChecker()

                    redacted = redactor.redact(file_content)
                    h = checker.compute_hash(redacted)

                    insert_cache(
                        h, redacted, ai_result,
                        severity=severity,
                        category=category,
                        original_filename=uploaded_file.name,
                        original_path=local_path
                    )

            # ----------------------------------------------------
            # 4️⃣ Output AI result
            # ----------------------------------------------------
            st.success(f"Analysis Status: {status}")

            st.subheader("🤖 AI Result")
            try:
                import json
                st.json(json.loads(ai_result))
            except Exception:
                st.text(ai_result)

            st.markdown("---")
            st.markdown("📄 View stored logs & downloads in **History** (left sidebar).")