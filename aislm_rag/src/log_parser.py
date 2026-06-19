import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

ERROR_CODE_PATTERN = re.compile(r"E\d{3,5}")
ERROR_CODE_FIELD_PATTERN = re.compile(r"ErrorCode=(E\d{3,5}|NONE)")
SESSION_HEADER_PATTERN = re.compile(
    r"^={10,}\s*\n\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\].*$",
    re.MULTILINE,
)

DEFAULT_LOG_DIR = Path(r"A:\aislm\dist\logs")
DEFAULT_OUTPUT_PATH = Path(__file__).resolve().parent.parent / "logs" / "detected_errors.json"


@dataclass
class LogScanResult:
    detected_errors: list[str]
    source_log: str | None = None
    session_timestamp: str | None = None
    log_modified_at: str | None = None
    scanned_at: str | None = None

    @property
    def latest_error(self) -> str | None:
        return self.detected_errors[-1] if self.detected_errors else None


def extract_error_codes_from_text(text: str) -> list[str]:
    return list(dict.fromkeys(ERROR_CODE_PATTERN.findall(text)))


def extract_error_codes_from_log_lines(text: str) -> list[str]:
    errors: list[str] = []
    for line in text.splitlines():
        match = ERROR_CODE_FIELD_PATTERN.search(line)
        if not match:
            continue
        code = match.group(1)
        if code != "NONE":
            errors.append(code)
    return list(dict.fromkeys(errors))


def extract_latest_session_text(text: str) -> tuple[str, str | None]:
    matches = list(SESSION_HEADER_PATTERN.finditer(text))
    if not matches:
        return text, None

    last_match = matches[-1]
    session_text = text[last_match.start() :]
    return session_text, last_match.group(1)


def extract_latest_session_from_jsonl(text: str) -> tuple[str, str | None]:
    entries: list[dict] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    if not entries:
        return "", None

    session_start = 0
    for index, entry in enumerate(entries):
        description = entry.get("description", "")
        if "Startup initiated" in description or "Installation started" in description:
            session_start = index

    session_entries = entries[session_start:]
    session_text = "\n".join(json.dumps(entry) for entry in session_entries)
    session_timestamp = session_entries[0].get("timestamp")
    return session_text, session_timestamp


def extract_error_codes_from_jsonl_session(text: str) -> list[str]:
    errors: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue

        code = entry.get("error_code", "NONE")
        if isinstance(code, str) and ERROR_CODE_PATTERN.fullmatch(code):
            errors.append(code)

    return list(dict.fromkeys(errors))


def parse_current_log_content(text: str, log_path: Path) -> tuple[list[str], str | None]:
    if log_path.suffix.lower() == ".jsonl":
        session_text, session_timestamp = extract_latest_session_from_jsonl(text)
        errors = extract_error_codes_from_jsonl_session(session_text)
        if not errors:
            errors = extract_error_codes_from_text(session_text)
        return errors, session_timestamp

    session_text, session_timestamp = extract_latest_session_text(text)
    errors = extract_error_codes_from_log_lines(session_text)
    if not errors:
        errors = extract_error_codes_from_text(session_text)
    return errors, session_timestamp


def log_base_name(path: Path) -> str:
    name = path.name.lower()
    if name.endswith(".jsonl"):
        name = name[:-6]
    if name.endswith(".log"):
        name = name[:-4]
    return name


def find_latest_log_file(log_dir: Path = DEFAULT_LOG_DIR) -> Path | None:
    if not log_dir.exists():
        return None

    candidates = [path for path in log_dir.iterdir() if path.is_file()]
    if not candidates:
        return None

    grouped: dict[str, list[Path]] = {}
    for path in candidates:
        grouped.setdefault(log_base_name(path), []).append(path)

    latest_group = max(
        grouped.values(),
        key=lambda paths: max(path.stat().st_mtime for path in paths),
    )

    plain_logs = [
        path
        for path in latest_group
        if path.suffix.lower() == ".log" and not path.name.lower().endswith(".jsonl")
    ]
    if plain_logs:
        return max(plain_logs, key=lambda path: path.stat().st_mtime)

    return max(latest_group, key=lambda path: (path.stat().st_mtime, path.name.lower()))


def scan_latest_log(log_dir: Path = DEFAULT_LOG_DIR) -> LogScanResult:
    scanned_at = datetime.now(timezone.utc).isoformat()
    latest_log = find_latest_log_file(log_dir)

    if latest_log is None:
        return LogScanResult(detected_errors=[], scanned_at=scanned_at)

    try:
        content = latest_log.read_text(encoding="utf-8", errors="ignore")
        modified_at = datetime.fromtimestamp(
            latest_log.stat().st_mtime, tz=timezone.utc
        ).isoformat()
    except OSError:
        return LogScanResult(detected_errors=[], scanned_at=scanned_at)

    errors, session_timestamp = parse_current_log_content(content, latest_log)
    return LogScanResult(
        detected_errors=errors,
        source_log=latest_log.name,
        session_timestamp=session_timestamp,
        log_modified_at=modified_at,
        scanned_at=scanned_at,
    )


def scan_log_directory(log_dir: Path = DEFAULT_LOG_DIR) -> list[str]:
    return scan_latest_log(log_dir).detected_errors


def get_latest_error_code(errors: list[str]) -> str | None:
    return errors[-1] if errors else None


def extract_error_code_from_query(query: str) -> str | None:
    matches = ERROR_CODE_PATTERN.findall(query)
    return matches[-1] if matches else None


def prioritize_error_code(detected_errors: list[str], user_query: str) -> str | None:
    query_error = extract_error_code_from_query(user_query)
    if query_error:
        return query_error
    return get_latest_error_code(detected_errors)


def save_detected_errors(
    result: LogScanResult | list[str],
    output_path: Path = DEFAULT_OUTPUT_PATH,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(result, list):
        payload = {"detected_errors": result}
    else:
        payload = asdict(result)
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_detected_errors(output_path: Path = DEFAULT_OUTPUT_PATH) -> LogScanResult:
    if not output_path.exists():
        return LogScanResult(detected_errors=[])

    try:
        payload = json.loads(output_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return LogScanResult(detected_errors=[])

    return LogScanResult(
        detected_errors=payload.get("detected_errors", []),
        source_log=payload.get("source_log"),
        session_timestamp=payload.get("session_timestamp"),
        log_modified_at=payload.get("log_modified_at"),
        scanned_at=payload.get("scanned_at"),
    )


def scan_and_persist_logs(
    log_dir: Path = DEFAULT_LOG_DIR,
    output_path: Path = DEFAULT_OUTPUT_PATH,
) -> LogScanResult:
    result = scan_latest_log(log_dir)
    save_detected_errors(result, output_path)
    return result
