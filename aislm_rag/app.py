"""Entry point for the AISLM RAG troubleshooter."""

import subprocess
import sys
from pathlib import Path


def main() -> None:
    project_root = Path(__file__).resolve().parent
    chat_ui = project_root / "streamlit_app" / "chat_ui.py"
    subprocess.run(
        [sys.executable, "-m", "streamlit", "run", str(chat_ui)],
        cwd=str(project_root),
        check=False,
    )


if __name__ == "__main__":
    main()
