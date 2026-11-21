# Nexus Intelligence — Multi-Agent Research & Review Studio

[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB.svg?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangChain](https://img.shields.io/badge/LangChain-v0.2+-1C3C3C.svg?style=flat)](https://www.langchain.com/)
[![Gemini](https://img.shields.io/badge/Google%20Gemini-3.5%20Flash--Lite-4285F4.svg?style=flat&logo=google&logoColor=white)](https://ai.google.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.4+-38B2AC.svg?style=flat&logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

An autonomous multi-agent research synthesis and peer-review system powered by **Google Gemini** (`gemini-3.5-flash-lite`), **LangChain**, and **Tavily Search**, paired with an executive web dashboard designed with an editorial, quiet-luxury color system.

---

## Architecture Overview

```mermaid
flowchart TD
    User["User Query / Topic"] --> API["FastAPI Server (SSE Endpoint)"]
    
    subgraph MultiAgentPipeline ["Sequential Multi-Agent Pipeline"]
        direction TB
        A1["01 / Search Agent<br/>(Tavily Web Search)"] -->|Candidate URLs & Snippets| A2["02 / Reader Agent<br/>(Deep Web Scraper)"]
        A2 -->|Clean Primary Text| A3["03 / Writer Agent<br/>(Gemini Synthesis Chain)"]
        A3 -->|Draft Research Report| A4["04 / Critic Agent<br/>(Peer Review & Scoring)"]
    end
    
    API --> MultiAgentPipeline
    MultiAgentPipeline -->|Real-time SSE Events| UI["Executive Web Dashboard"]
    
    subgraph UIComponents ["Dashboard Output"]
        UI --> Rep["Markdown Report Viewer"]
        UI --> Score["Critic Scorecard (X/10)"]
        UI --> Src["Verified Web Citations"]
        UI --> Hist["Session History Drawer"]
    end
```

---

## Key Features

- **Coordinated 4-Stage Agentic Pipeline**:
  1. **Search Agent**: Queries Tavily search indexes for fresh, authoritative sources and whitepapers.
  2. **Reader Agent**: Autonomously inspects candidate URLs and scrapes clean, readable body text using BeautifulSoup.
  3. **Writer Agent**: Synthesizes multi-source context into an executive research document with structured sections (*Executive Summary, Key Findings, Strategic Analysis, Conclusion, Sources*).
  4. **Critic Agent**: Acts as an objective peer-reviewer, assigning a strict quality score ($X/10$), identifying strengths, noting areas to improve, and delivering a verdict.

- **Real-Time Server-Sent Events (SSE)**:
  - Streams stage-by-stage progression directly to the browser with zero polling.
  - Active agents highlight dynamically with live status updates and an inspector drawer for raw tool payloads.

- **Dual Execution Modes**:
  - **Live Pipeline Mode**: Queries live web indexes via Tavily and generates reports with Gemini.
  - **Demo Mode**: Instant zero-token simulation for showcasing UI features and local workflows.

- **Executive UI Palette**:
  - Purposefully crafted with a refined editorial color system:
    - Primary Canvas: `#F2F1EF` (Warm Alabaster)
    - Card Surfaces: `#FFFFFF` / `#FAF9F7`
    - Structural Borders: `#D8CFD0` / `#B1A6A4`
    - Core Accent: `#697184` (Slate Blue-Gray)
    - Header & High-Contrast Typography: `#413F3D` (Deep Charcoal Espresso)

- **Publication-Ready Export**:
  - Clean Markdown typography with code block styling and blockquotes.
  - Quick action toolbar: **Copy to Clipboard**, **Download `.md`**, and **Browser Print / PDF**.

---

## Quick Start

### 1. Prerequisites
- Python 3.10+
- Google Gemini API Key
- Tavily Search API Key

### 2. Running the Application

```bash
# Windows launcher
run.bat

# Or directly with Python
python app.py
```

Then open your browser at:
👉 **[http://127.0.0.1:8000](http://127.0.0.1:8000)**

---

## License

This project is licensed under the [MIT License](LICENSE).
