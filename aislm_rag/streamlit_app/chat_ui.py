import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.assistant import AISLMAssistant


def init_session_state() -> None:
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "assistant" not in st.session_state:
        st.session_state.assistant = AISLMAssistant()
    if "initialized" not in st.session_state:
        st.session_state.initialized = False


def run_startup(force_reingest: bool = False) -> None:
    with st.spinner("Scanning latest AISLM log and loading knowledge base..."):
        log_scan, doc_count = st.session_state.assistant.startup(
            force_reingest=force_reingest
        )
    st.session_state.initialized = True
    st.session_state.log_scan = log_scan
    st.session_state.doc_count = doc_count


def render_sidebar() -> None:
    with st.sidebar:
        st.header("System Status")
        st.write(f"Knowledge base documents: {st.session_state.get('doc_count', 0)}")

        log_scan = st.session_state.get("log_scan")
        if log_scan and log_scan.source_log:
            st.subheader("Current Log Session")
            st.caption(f"File: `{log_scan.source_log}`")
            if log_scan.session_timestamp:
                st.caption(f"Session: `{log_scan.session_timestamp}`")

        errors = log_scan.detected_errors if log_scan else []
        st.subheader("Detected Log Errors")
        if errors:
            for code in errors:
                st.code(code)
            st.caption(f"Latest error: **{errors[-1]}**")
        else:
            st.info("No error codes in the current log session.")

        if st.button("Rescan Logs & Reload KB"):
            run_startup(force_reingest=True)
            st.rerun()


def render_chat() -> None:
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Ask about AISLM installation issues..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Analyzing logs and searching knowledge base..."):
                response = st.session_state.assistant.answer(prompt)
            st.markdown(response.answer)

            with st.expander("Retrieval details"):
                if response.log_scan and response.log_scan.source_log:
                    st.write(f"Current log file: `{response.log_scan.source_log}`")
                    if response.log_scan.session_timestamp:
                        st.write(f"Session timestamp: `{response.log_scan.session_timestamp}`")
                if response.prioritized_error:
                    st.write(f"Prioritized error code: `{response.prioritized_error}`")
                if response.retrieved_documents:
                    for doc in response.retrieved_documents:
                        code = doc.get("metadata", {}).get("error_code", doc.get("id"))
                        st.markdown(f"**{code}**")
                        st.text(doc["text"][:300] + ("..." if len(doc["text"]) > 300 else ""))
                else:
                    st.write("No documents retrieved.")

        st.session_state.messages.append({"role": "assistant", "content": response.answer})
        if response.log_scan:
            st.session_state.log_scan = response.log_scan


def main() -> None:
    st.set_page_config(
        page_title="AISLM Installation Troubleshooter",
        page_icon="🔧",
        layout="wide",
    )
    st.title("AISLM Installation Troubleshooter")
    st.caption("RAG-powered assistant using Ollama + ChromaDB")

    init_session_state()

    if not st.session_state.initialized:
        run_startup()

    render_sidebar()
    render_chat()


if __name__ == "__main__":
    main()
