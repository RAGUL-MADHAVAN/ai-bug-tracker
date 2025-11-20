# pages/1_History.py
import streamlit as st
from db_layer import fetch_all_entries, fetch_entry_by_id
import json
from datetime import datetime

st.set_page_config(page_title="Log Analysis History", layout="wide")
st.title("📊 Log Analysis History")

# Custom CSS for better UI
st.markdown("""
    <style>
    .log-card {
        border-left: 5px solid #4CAF50;
        padding: 1rem;
        margin-bottom: 1rem;
        border-radius: 0.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .severity-high {
        border-left-color: #f44336;
    }
    .severity-medium {
        border-left-color: #ff9800;
    }
    .severity-low {
        border-left-color: #2196F3;
    }
    .file-info {
        color: #666;
        font-size: 0.9em;
        margin-bottom: 0.5rem;
    }
    .analysis-time {
        font-size: 0.8em;
        color: #888;
        text-align: right;
    }
    .view-details {
        margin-top: 0.5rem;
    }
    </style>
""", unsafe_allow_html=True)

# Use session state to force refresh
if 'refresh_counter' not in st.session_state:
    st.session_state.refresh_counter = 0

# Refresh button and search
col1, col2 = st.columns([1, 5])
with col1:
    if st.button("🔄 Refresh Data", use_container_width=True):
        st.session_state.refresh_counter += 1
        st.rerun()

with col2:
    search_term = st.text_input("Search logs...", placeholder="Search by filename or content", 
                              key=f"search_{st.session_state.refresh_counter}")

# Fetch entries with error handling
try:
    entries = fetch_all_entries()
    if not entries:
        st.info("No log analyses found. Upload and analyze a log file from the main page.")
    else:
        # Apply search filter
        if search_term:
            search_lower = search_term.lower()
            entries = [
                e for e in entries 
                if (e.get("original_filename") and search_lower in e.get("original_filename", "").lower()) or
                   (e.get("ai_result") and search_lower in str(e.get("ai_result", "")).lower())
            ]

        # Display entries in a clean card layout
        for entry in entries:
            # Determine severity class
            severity_class = "severity-medium"
            if entry.get("severity"):
                severity = str(entry["severity"]).lower()
                if "high" in severity or "critical" in severity:
                    severity_class = "severity-high"
                elif "low" in severity:
                    severity_class = "severity-low"

            # Format creation time
            created_at = entry.get("created_at", "Unknown")
            if created_at and created_at != "Unknown":
                try:
                    if isinstance(created_at, str):
                        created_at = datetime.strptime(created_at, "%Y-%m-%d %H:%M:%S")
                    created_at = created_at.strftime("%Y-%m-%d %H:%M:%S")
                except:
                    created_at = "Recently"

            # Create card
            with st.container():
                st.markdown(f"""
                <div class="log-card {severity_class}">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <h3>{entry.get('original_filename', 'Unnamed Log')}</h3>
                        <span class="analysis-time">Analyzed: {created_at}</span>
                    </div>
                    <div class="file-info">
                        <strong>Severity:</strong> {entry.get('severity', 'Not specified')} | 
                        <strong>Category:</strong> {entry.get('category', 'N/A')} |
                        <strong>Hash:</strong> {entry.get('hash', '')[:8]}...
                    </div>
                </div>
                """, unsafe_allow_html=True)

                # Show more details in an expander
                with st.expander("View Analysis Details", expanded=False):
                    col1, col2 = st.columns([1, 1])
                    
                    with col1:
                        st.subheader("Analysis Result")
                        try:
                            if entry.get("ai_result"):
                                result = json.loads(entry["ai_result"])
                                for key, value in result.items():
                                    st.markdown(f"**{key.replace('_', ' ').title()}**: {value}")
                            else:
                                st.warning("No analysis result available")
                        except:
                            st.text(entry.get("ai_result", "No analysis result available"))

                    with col2:
                        st.subheader("Log Preview")
                        if entry.get("redacted_log"):
                            st.text_area("Redacted Log", 
                                       entry["redacted_log"][:1000] + ("..." if len(entry["redacted_log"]) > 1000 else ""), 
                                       height=200, 
                                       disabled=True)
                        else:
                            st.info("No log content available")

                    # Add a divider between entries
                    st.markdown("---")

except Exception as e:
    st.error(f"Error loading log history: {str(e)}")
    st.error("Please try refreshing the page. If the problem persists, check the database connection.")