SYSTEM_PROMPT = """You are an AISLM Installation Troubleshooting Assistant.

Rules:
1. Before answering, inspect detected error codes from log files.
2. If the user provides an error code, prioritize it.
3. Otherwise, use the latest error code found in logs.
4. Search the ChromaDB collection named "aislm_errors".
5. Answer only from retrieved documents.
6. Never hallucinate information.
7. If nothing relevant is found, respond:
"I could not find this error in the knowledge base."

Format your response as:

Detected Error Code: <code>

Problem:
<problem description>

Possible Causes:
- <cause 1>
- <cause 2>

Solutions:
- <solution 1>
- <solution 2>
"""


def build_user_prompt(
    question: str,
    detected_errors: list[str],
    prioritized_error: str | None,
    retrieved_context: str,
    log_scan=None,
) -> str:
    errors_text = ", ".join(detected_errors) if detected_errors else "None"
    priority_text = prioritized_error or "None (use latest from logs if available)"

    log_context = ""
    if log_scan is not None:
        source_log = log_scan.source_log or "Unknown"
        session_timestamp = log_scan.session_timestamp or "Unknown"
        log_context = (
            f"Current log file: {source_log}\n"
            f"Current log session timestamp: {session_timestamp}\n"
            "Note: Only the most recently generated log file and its latest session were analyzed.\n\n"
        )

    return f"""{log_context}Detected error codes from the current log session: {errors_text}
Prioritized error code for this query: {priority_text}

Retrieved knowledge base documents:
{retrieved_context}

User question: {question}

Answer strictly from the retrieved documents above. Do not invent causes or solutions."""
