# LineDrawApp — Practical Simulation Architecture

This document outlines the software architecture of the LineDrawApp installer and dependency simulation project. It is designed to mimic the behavior of enterprise desktop applications.

## 1. High-Level Architecture Overview

The system is divided into two primary subsystems:
1.  **The Deployment & Setup Subsystem (`setup_simulator.py`)**: Responsible for creating the initial state, copying files, generating cryptographic hashes, and creating the central registry (`manifest.json`).
2.  **The Application & Validation Subsystem (`LineDrawApp.exe`)**: Responsible for verifying the integrity of the installation environment upon every launch before allowing the user to access the core application.

## 2. Core Components

### 2.1. The Installer Simulator (`installer/setup_simulator.py`)
*   **Role**: Acts as the installation wizard (e.g., InstallShield, WiX Toolset).
*   **Functionality**:
    *   Creates required directories (`dist/libs`, `dist/config`, `dist/resources`, `dist/logs`).
    *   Generates dummy DLLs, configuration files, and resource files to simulate a complex software package.
    *   Computes the SHA-256 hash for every generated file.
    *   Writes `manifest.json`, acting as the "Windows Registry" or internal database of required components.
    *   Handles "Upgrade" (version bumping) and "Update" (patching) logic.

### 2.2. The Startup Orchestrator (`src/main.py`)
*   **Role**: The main entry point for the executable.
*   **Functionality**:
    *   Blocks immediate access to the GUI.
    *   Invokes the Dependency Validator.
    *   Analyzes the validation report.
    *   If critical errors exist, routes to the Error GUI (`error_dialog.py`) and terminates (Exit Code 1).
    *   If successful, routes to the Main GUI (`line_draw_app.py`).

### 2.3. The Dependency Validator (`src/dependency_validator.py`)
*   **Role**: The security and integrity guard.
*   **Functionality**:
    *   Reads `manifest.json`.
    *   Iterates through every registered file.
    *   Performs three checks per file:
        1.  **Existence**: Is the file on disk? (Produces `E001` if missing).
        2.  **Readability**: Can the OS open it? (Produces `E004` if locked).
        3.  **Integrity**: Does the newly computed SHA-256 hash match the manifest? (Produces `E002` if tampered).
    *   Returns a structured `ValidationReport` object to the orchestrator.

### 2.4. The Logging Subsystem (`src/logger.py`)
*   **Role**: Diagnostic and telemetry recording.
*   **Functionality**:
    *   Captures all events across both subsystems (Install, Upgrade, Launch, Validation).
    *   Uses a dual-write mechanism:
        *   `.log` files: Human-readable, aligned text formatting for administrators.
        *   `.log.jsonl` files: Machine-readable JSON Lines format for automated parsing or telemetry ingestion.

### 2.5. The Graphical Interfaces (`src/line_draw_app.py`, `src/error_dialog.py`)
*   **Role**: User interaction layer built on `tkinter`.
*   **Functionality**:
    *   `error_dialog.py`: A stylized, dark-themed alert window mimicking professional installers, displaying the exact failing component and log path.
    *   `line_draw_app.py`: The actual "payload" application containing the canvas, drawing tools, and image saving capabilities.

---

## 3. Data & Execution Flow (The Launch Lifecycle)

```mermaid
graph TD
    A[User double-clicks LineDrawApp.exe] --> B[main.py initializes]
    B --> C{Does manifest.json exist?}
    C -->|No| D[Trigger Error E003]
    C -->|Yes| E[dependency_validator.py reads manifest]
    
    E --> F[Loop through dependencies]
    F --> G{File Exists?}
    G -->|No| H[Flag E001: Missing]
    G -->|Yes| I{SHA-256 Matches?}
    I -->|No| J[Flag E002: Corrupted]
    I -->|Yes| K[Flag: Passed]
    
    H --> L[Compile Validation Report]
    J --> L
    K --> L
    
    L --> M{Any Critical Failures?}
    M -->|Yes| N[error_dialog.py displays Failure UI]
    N --> O[Write to launch.log: FAILURE]
    O --> P[Process Exits]
    
    M -->|No| Q[Write to launch.log: SUCCESS]
    Q --> R[line_draw_app.py initializes]
    R --> S[Drawing Canvas Opens]
```

---

## 4. Physical File Architecture

```text
Project Root (Development)
├── build_exe.bat           (Build orchestrator)
├── run.py                  (PyInstaller entry wrapper)
├── src/                    (Application Core)
│   ├── main.py
│   ├── dependency_validator.py
│   ├── logger.py
│   ├── error_dialog.py
│   └── line_draw_app.py
└── installer/              (Setup Subsystem)
    └── setup_simulator.py

Target Environment (dist/ - What the user sees)
├── LineDrawApp.exe         (The packaged application)
├── manifest.json           (The cryptographic registry)
├── libs/                   (Required DLLs)
├── config/                 (Required INI files)
├── resources/              (Optional/Warning JSON/DAT files)
└── logs/                   (Diagnostic output)
```

---
