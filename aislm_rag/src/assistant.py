from dataclasses import dataclass
from pathlib import Path

from src.chroma_manager import ChromaManager
from src.ingest import ensure_collection_populated
from src.llm import generate_answer
from src.log_parser import LogScanResult, prioritize_error_code, scan_and_persist_logs
from src.prompts import SYSTEM_PROMPT, build_user_prompt
from src.retriever import (
    find_document_by_error_code,
    format_retrieved_context,
    retrieve_documents,
)

NO_KB_MESSAGE = "I could not find this error in the knowledge base."


@dataclass
class AssistantResponse:
    answer: str
    detected_errors: list[str]
    prioritized_error: str | None
    retrieved_documents: list[dict]
    log_scan: LogScanResult | None = None


class AISLMAssistant:
    def __init__(
        self,
        log_dir: Path | None = None,
        kb_dir: Path | None = None,
        chroma_manager: ChromaManager | None = None,
    ):
        self.log_dir = log_dir
        self.kb_dir = kb_dir
        self.chroma_manager = chroma_manager or ChromaManager()
        self.log_scan = LogScanResult(detected_errors=[])

    @property
    def detected_errors(self) -> list[str]:
        return self.log_scan.detected_errors

    def refresh_logs(self) -> LogScanResult:
        kwargs = {}
        if self.log_dir is not None:
            kwargs["log_dir"] = self.log_dir
        self.log_scan = scan_and_persist_logs(**kwargs)
        return self.log_scan

    def startup(self, force_reingest: bool = False) -> tuple[LogScanResult, int]:
        self.refresh_logs()

        ingest_kwargs = {"chroma_manager": self.chroma_manager, "force_reingest": force_reingest}
        if self.kb_dir is not None:
            ingest_kwargs["kb_dir"] = self.kb_dir

        _, doc_count = ensure_collection_populated(**ingest_kwargs)
        return self.log_scan, doc_count

    def answer(self, question: str) -> AssistantResponse:
        self.refresh_logs()
        prioritized_error = prioritize_error_code(self.detected_errors, question)

        search_query = question
        if prioritized_error:
            search_query = f"{question} {prioritized_error}"

        retrieved = retrieve_documents(search_query, self.chroma_manager, n_results=3)

        if prioritized_error:
            exact_match = find_document_by_error_code(prioritized_error, self.chroma_manager)
            if exact_match:
                retrieved = [exact_match] + [
                    doc for doc in retrieved if doc["id"] != exact_match["id"]
                ]
                retrieved = retrieved[:3]

        if not retrieved:
            return AssistantResponse(
                answer=NO_KB_MESSAGE,
                detected_errors=self.detected_errors,
                prioritized_error=prioritized_error,
                retrieved_documents=[],
                log_scan=self.log_scan,
            )

        if prioritized_error:
            has_exact_match = any(
                doc.get("id") == prioritized_error
                or doc.get("metadata", {}).get("error_code") == prioritized_error
                for doc in retrieved
            )
            if not has_exact_match:
                return AssistantResponse(
                    answer=NO_KB_MESSAGE,
                    detected_errors=self.detected_errors,
                    prioritized_error=prioritized_error,
                    retrieved_documents=[],
                    log_scan=self.log_scan,
                )

        context = format_retrieved_context(retrieved)
        user_prompt = build_user_prompt(
            question=question,
            detected_errors=self.detected_errors,
            prioritized_error=prioritized_error,
            retrieved_context=context,
            log_scan=self.log_scan,
        )
        answer = generate_answer(SYSTEM_PROMPT, user_prompt)

        return AssistantResponse(
            answer=answer,
            detected_errors=self.detected_errors,
            prioritized_error=prioritized_error,
            retrieved_documents=retrieved,
            log_scan=self.log_scan,
        )
