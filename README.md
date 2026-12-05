# AI-Based Intelligent Requirement Traceability, Drift Detection & Change Impact Analysis System

## Project Overview

The **AI-Based Intelligent Requirement Traceability, Drift Detection & Change Impact Analysis System** is a software engineering project designed to analyze changing software requirements and identify potentially affected code components and test cases.

Software requirements often change during development. If these changes are not tracked properly, they can lead to inconsistent documentation, missed test cases, and unexpected software defects.

This project combines **Natural Language Processing (NLP), semantic similarity, requirement comparison, and change impact analysis** to help developers understand how requirement changes may affect a software system.

The current prototype focuses on requirement term changes, semantic matching, code component descriptions, related test cases, and missing test coverage.


## Problem Statement

Software requirements frequently change during the software development lifecycle. Manually tracking these changes across source code, documentation, and test cases can be time-consuming and error-prone.

When a requirement changes, developers need to identify:
- Which code components may be affected.
- Which existing test cases are related to the change.
- Whether important requirement terms are missing from the available test coverage.

This project aims to provide an AI-assisted approach to make requirement change analysis more systematic and easier to understand.

## Project Objectives

- Detect added and removed terms between old and new requirements.
- Compare requirement descriptions using semantic similarity.
- Identify potentially affected code components using their names and descriptions.
- Find test cases related to a changed requirement.
- Highlight requirement terms that may not be covered by existing test descriptions.
- Generate an initial impact analysis report with an illustrative risk score.

## Key Features

### 1. Requirement Drift Detection
- Compares old and updated requirement text.
- Identifies added and removed terms.
- Normalizes selected terms such as "one-time password" and "OTP".

### 2. Semantic Requirement Matching
- Uses a pre-trained Sentence Transformer model to generate sentence embeddings.
- Calculates cosine similarity between requirement and code or test descriptions.
- Helps identify semantically related text even when the wording differs.

### 3. Code Component Analysis
- Parses Python source code using Python's Abstract Syntax Tree (AST).
- Extracts top-level class and function names along with their docstrings.
- Uses extracted descriptions as evidence for potential impact analysis.

### 4. Test Traceability Analysis
- Compares changed requirement terms with test descriptions.
- Identifies related test cases.
- Highlights changed terms that may be missing from the available test descriptions.

### 5. Impact Report
- Lists potentially affected code components and related test cases.
- Includes matching evidence and semantic similarity scores.
- Produces an illustrative rule-based risk score.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core AI engine and analysis logic |
| Sentence Transformers | Semantic sentence embeddings |
| all-MiniLM-L6-v2 | Pre-trained language model for semantic matching |
| PyTorch | Tensor computation used by the model |
| Python AST | Extracting classes and functions from Python source code |
| JSON | Storing sample test-case descriptions and project data |
| pytest | Automated testing of the Python engine |
| Git and GitHub | Version control and project hosting |


Project Structure

AI-Requirement-Traceability/
â”œâ”€â”€ ai-engine/
â”‚   â”œâ”€â”€ data/
â”‚   â”‚   â”œâ”€â”€ components.json
â”‚   â”‚   â””â”€â”€ test_cases.json
â”‚   â”œâ”€â”€ drift/
â”‚   â”‚   â””â”€â”€ drift_detector.py
â”‚   â”œâ”€â”€ impact/
â”‚   â”‚   â”œâ”€â”€ code_parser.py
â”‚   â”‚   â””â”€â”€ impact_analyzer.py
â”‚   â”œâ”€â”€ requirements/
â”‚   â”‚   â””â”€â”€ requirement_processor.py
â”‚   â”œâ”€â”€ tests/
â”‚   â”‚   â”œâ”€â”€ test_analysis.py
â”‚   â”‚   â””â”€â”€ test_semantic_matcher.py
â”‚   â”œâ”€â”€ app_source.py
â”‚   â”œâ”€â”€ main.py
â”‚   â””â”€â”€ semantic_matcher.py
â”œâ”€â”€ backend/
â”œâ”€â”€ database/
â”œâ”€â”€ datasets/
â”œâ”€â”€ docs/
â”œâ”€â”€ frontend/
â”œâ”€â”€ .gitignore
â””â”€â”€ README.md

The ai-engine directory contains the Python prototype for requirement processing, semantic matching, drift detection, code analysis, and impact reporting. The other directories are reserved for the broader project components.


Installation and Setup

Prerequisites

Python 3.13 or a compatible Python version

Git

Visual Studio Code (recommended)

1. Clone the Repository

git clone https://github.com/princekaushik-1503/AI-Requirement-Traceability.git
cd AI-Requirement-Traceability

2. Create and Activate a Virtual Environment

On Windows PowerShell:

python -m venv .venv
.\.venv\Scripts\Activate.ps1

3. Install Dependencies

Install the required Python packages in your virtual environment:

python -m pip install sentence-transformers pytest

The Sentence Transformer model may download automatically the first time it is used. An internet connection is required for the initial model download unless the model is already cached locally.

4. Run the AI Engine

cd ai-engine
python main.py

The prototype compares an old requirement with a new requirement and prints a drift report and an impact analysis report.

5. Run Tests

From the ai-engine directory, run:

python -m pytest tests -v

The tests check requirement drift detection, semantic matching, impact analysis, and missing-test detection.

## Current Limitations

- Requirement normalization currently handles selected terms and phrases rather than general natural-language variations.
- Semantic similarity scores are signals for matching, not calibrated probabilities or guaranteed correctness.
- Code analysis currently extracts top-level Python classes, functions, and their docstrings.
- Test traceability uses available test descriptions; it does not execute the application's test suite.
- The risk score is an illustrative rule-based score and has not been validated against real-world project defects.
- The current prototype does not yet provide a complete integrated web application.

## Future Enhancements

- Improve requirement normalization and synonym handling using NLP techniques.
- Build a persistent traceability graph connecting requirements, code components, documentation, and test cases.
- Improve change impact analysis using code dependencies and richer semantic evidence.
- Integrate with version control to detect requirement changes across revisions.
- Add a web dashboard for interactive requirement comparison and impact reports.
- Evaluate matching quality and risk estimates using labeled datasets and appropriate metrics.


## Team Contributions

The project is being developed collaboratively, with responsibilities divided across the main system components.
- **Prince Kaushik — AI/NLP Engine:** Requirement normalization, semantic similarity, drift detection, and change impact analysis.
- **Pavan Kumar — Backend and Integration:** Proposed responsibility for API development and integration of the AI engine with the application.
- **Ramyadeep — Frontend and Data Integration:** Proposed responsibility for the user interface and integration with the project's data layer.

*The final responsibilities may be adjusted according to the team's implementation plan.*

