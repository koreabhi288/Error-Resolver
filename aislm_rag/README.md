# AISLM Installation Troubleshooter (RAG + Ollama + ChromaDB)

A local Retrieval-Augmented Generation (RAG) application that analyzes AISLM installation logs and provides troubleshooting guidance using Ollama and ChromaDB.

## Technology Stack

| Component | Technology |
|-----------|------------|
| LLM | Ollama `qwen3:1.7b` |
| Embeddings | Ollama `nomic-embed-text` |
| Vector DB | ChromaDB (persistent) |
| Backend | Python |
| UI | Streamlit |
| Knowledge Base | `.txt` files in `knowledge_base/` |

## Prerequisites

1. [Python 3.10+](https://www.python.org/downloads/)
2. [Ollama](https://ollama.com/) running locally
3. Pull required models:

```bash
ollama pull qwen3:1.7b
ollama pull nomic-embed-text
```

4. AISLM logs available at `A:\aislm\dist\logs` (configurable in `src/log_parser.py`)

## Installation

```bash
cd aislm_rag
python -m venv .venv

# Windows
.venv\Scripts\activate

pip install -r requirements.txt
```

## Running the Application

```bash
python app.py
```

Or directly with Streamlit:

```bash
streamlit run streamlit_app/chat_ui.py
```

## Startup Workflow

On launch, the application:

1. **Finds the most recently modified log file** in `A:\aislm\dist\logs`
2. **Reads only the latest session** within that file (not the full log history)
3. **Extracts error codes** matching `E\d{3,5}` from that session
4. **Persists results** to `logs/detected_errors.json`
5. **Loads or builds ChromaDB** collection `aislm_errors` in `./chroma_db`

Each user question re-scans the latest log session so the assistant reflects the current situation.

## Query Workflow

When you ask a question:

1. Inspects extracted log errors
2. Checks if you mentioned an error code explicitly
3. If not, uses the most recent error from logs
4. Performs semantic search in ChromaDB (top 3 documents)
5. Sends context + question to `qwen3:1.7b`
6. Returns an answer grounded only in retrieved documents

## Project Structure

```
aislm_rag/
├── app.py
├── knowledge_base/
│   ├── E001.txt
│   ├── E002.txt
│   ├── E1603.txt
│   └── E5002.txt
├── chroma_db/
├── logs/
│   └── detected_errors.json
├── src/
│   ├── assistant.py
│   ├── chroma_manager.py
│   ├── ingest.py
│   ├── log_parser.py
│   ├── llm.py
│   ├── prompts.py
│   └── retriever.py
├── streamlit_app/
│   └── chat_ui.py
├── requirements.txt
└── README.md
```

## Example Queries

- `What is the problem while installing AISLM?`
- `AISLM installation failed`
- `Error E001 occurred during installation`

## Example Response

```
Detected Error Code: E001

Problem:
Required component not found.

Possible Causes:
- Missing DLL file
- Corrupted installation package

Solutions:
- Reinstall AISLM
- Restore missing dependency files
- Verify installation media integrity
```

## Adding Knowledge Base Entries

Add a new `.txt` file to `knowledge_base/` named after the error code (e.g. `E9999.txt`), then delete the `chroma_db/` folder or use **Rescan Logs & Reload KB** after clearing the collection to re-ingest.
