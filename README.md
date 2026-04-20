# EDITH — AI Browser Agent Extension

> **E**very **D**ay **I**ntelligent **T**hought **H**elper  
> An agentic AI Chrome extension that can chat, automate browser tasks, research the web, and answer questions from your documents — all from a side panel.

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
  - [1. Extension Setup (Frontend)](#1-extension-setup-frontend)
  - [2. Doc Engine Setup (Backend)](#2-doc-engine-setup-backend)
- [Configuration](#configuration)
- [Running the Project](#running-the-project)
- [Usage Guide](#usage-guide)
  - [Chat Mode](#chat-mode)
  - [Agent Mode](#agent-mode)
  - [Research Mode](#research-mode)
  - [Doc Mode](#doc-mode)
- [API Reference](#api-reference)
- [How It Works](#how-it-works)
- [Keywords](#keywords)

---

## Overview

EDITH is an intelligent, agentic AI system built as a **Chrome browser extension**. It bridges the gap between document-based query answering and autonomous browser task execution.

Unlike conventional chatbots limited to conversational output, EDITH can:
- Autonomously **control your browser** tabs to complete tasks end-to-end
- Conduct **parallel multi-tab web research**
- **Parse and answer questions** from uploaded documents (PDF, DOCX, PPTX, XLSX, images)
- Respond to **voice input** via the browser's Speech-to-Text API
- Persist **conversation history** across sessions via Chrome storage

---

## Features

| Feature | Description |
|---|---|
| 💬 **Chat Mode** | Standard conversational AI using any OpenAI-compatible LLM |
| 🤖 **Agent Mode** | Autonomous browser automation — clicks, types, scrolls, fills forms |
| 🔬 **Research Mode** | Multi-tab parallel web search and synthesis |
| 📄 **Doc Mode** | Upload or link a document; ask questions answered by RAG + Groq |
| 🎤 **Voice Input** | Speak queries using the Web Speech API |
| 🕓 **History** | Persistent conversation history saved in Chrome local storage |
| ⚙️ **Settings** | Configure API provider, model, base URL, and Doc Engine endpoint |

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                  Chrome Extension (WXT + React)          │
│                                                         │
│  ┌─────────────┐   ┌──────────────────────────────────┐ │
│  │  Sidepanel  │   │         Background Service Worker │ │
│  │  (App.tsx)  │◄──│  agent.ts / research.ts /        │ │
│  │             │   │  automation.ts / llm.ts           │ │
│  └─────────────┘   └──────────────────────────────────┘ │
│         │                        │                       │
│         │ (Doc Mode)             │ (Agent/Research)      │
│         ▼                        ▼                       │
│  ┌─────────────┐        Chrome Tabs API                 │
│  │ doc_retrieval│                                        │
│  │   .ts       │                                        │
│  └──────┬──────┘                                        │
└─────────┼───────────────────────────────────────────────┘
          │ HTTP
          ▼
┌─────────────────────────────────────────────────────────┐
│              Doc Engine (FastAPI + Python)               │
│                                                         │
│  main.py → document_parser.py → embeddings.py           │
│                              → retrieval.py (FAISS+Groq) │
└─────────────────────────────────────────────────────────┘
```

---

## Tech Stack

### Extension (Frontend)
| Technology | Purpose |
|---|---|
| [WXT](https://wxt.dev/) | Chrome extension build framework |
| React 18 + TypeScript | Sidepanel UI |
| Tailwind CSS | Utility-first styling |
| OpenAI SDK | LLM API client (OpenAI / Groq compatible) |
| Web Speech API | Voice-to-text input |
| Chrome Storage API | Persistent conversation history |

### Doc Engine (Backend)
| Technology | Purpose |
|---|---|
| FastAPI + Uvicorn | REST API server |
| PyMuPDF (fitz) | PDF parsing with embedded link extraction |
| python-docx | DOCX parsing |
| python-pptx | PowerPoint parsing + OCR on embedded images |
| pandas + openpyxl | Excel parsing |
| Pillow + pytesseract | OCR for image documents |
| sentence-transformers | Local embedding model (`all-MiniLM-L6-v2`) |
| FAISS | Vector similarity search for RAG |
| Groq SDK | LLM inference for document Q&A |
| BeautifulSoup4 | HTML/URL document parsing |

---

## Project Structure

```
EDITH - Ext/
│
├── entrypoints/
│   ├── background/
│   │   └── index.ts          # Service worker — routes CHAT/AGENT/RESEARCH/DOC_RUN messages
│   ├── sidepanel/
│   │   ├── App.tsx           # Main UI — all four modes, voice input, history
│   │   └── useSpeechToText.ts# Web Speech API hook
│   └── newtab/               # New tab page (optional)
│
├── lib/
│   ├── agent.ts              # Agent system prompt, browser tools, snapshot formatter
│   ├── automation.ts         # Chrome tab control — click, type, scroll, screenshot, snapshot
│   ├── llm.ts                # LLM call wrapper (OpenAI-compatible, streaming tools)
│   ├── research.ts           # Multi-tab parallel research orchestration
│   ├── lead_intelligence.ts  # Lead generation utilities
│   ├── doc_retrieval.ts      # Calls Doc Engine upload/query endpoints
│   ├── storage.ts            # Chrome storage helpers — settings, conversations
│   ├── tab_manager.ts        # Chrome tab lifecycle management
│   └── docs_engine/          # Python backend (Doc Engine)
│       ├── main.py           # FastAPI app — /api/v1/doc/run, /api/v1/doc/upload, /health
│       ├── document_parser.py# Multi-format document parser (PDF/DOCX/PPTX/XLSX/image)
│       ├── embeddings.py     # sentence-transformers embedding wrapper
│       ├── retrieval.py      # FAISS-based RAG + Groq answer generation
│       ├── requirements.txt  # Python dependencies
│       └── .env.example      # Environment variable template
│
├── assets/                   # Extension icons and static assets
├── public/                   # Public assets
├── package.json              # Node.js dependencies and scripts
├── wxt.config.ts             # WXT extension configuration
├── tailwind.config.js        # Tailwind configuration
└── tsconfig.json             # TypeScript configuration
```

---

## Prerequisites

### For the Extension
- **Node.js** >= 18
- **npm** >= 9
- **Google Chrome** (or any Chromium browser)
- An **OpenAI-compatible API key** (OpenAI, Groq, or any compatible provider)

### For the Doc Engine
- **Python** >= 3.10
- **Tesseract OCR** (for image/PPTX embedded image parsing)
  - macOS: `brew install tesseract`
  - Ubuntu: `sudo apt install tesseract-ocr`
  - Windows: [Download installer](https://github.com/UB-Mannheim/tesseract/wiki)
- A **Groq API key** (for document Q&A inference)

---

## Installation

### 1. Extension Setup (Frontend)

```bash
# Clone the repository
git clone <your-repo-url>
cd "EDITH - Ext"

# Install Node.js dependencies
npm install
```

### 2. Doc Engine Setup (Backend)

```bash
cd "lib/docs_engine"

# Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # macOS/Linux
# venv\Scripts\activate         # Windows

# Install Python dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env and fill in your values (see Configuration below)
```

---

## Configuration

### Doc Engine — `lib/docs_engine/.env`

```env
GROQ_API_KEY=your_groq_api_key_here
DOC_SERVICE_TOKEN=your_secure_token_here
```

| Variable | Description |
|---|---|
| `GROQ_API_KEY` | Your Groq API key from [console.groq.com](https://console.groq.com) |
| `DOC_SERVICE_TOKEN` | A secret token used to authenticate requests from the extension to the Doc Engine. Can be any secure string. Leave empty to disable auth. |

### Extension — Settings Panel (in-app)

After loading the extension, open the **⚙️ Settings** panel and fill in:

| Setting | Description | Example |
|---|---|---|
| **API Key** | Your LLM provider API key | `sk-...` or Groq key |
| **API Base URL** | OpenAI-compatible endpoint | `https://api.openai.com/v1` |
| **Model** | Model name to use | `gpt-4o` / `llama-3.3-70b-versatile` |
| **Doc Service URL** | URL of your running Doc Engine | `http://localhost:8000` |
| **Doc Service Token** | Matches `DOC_SERVICE_TOKEN` in `.env` | Your secure token |

---

## Running the Project

### Start the Doc Engine (Backend)

```bash
cd "lib/docs_engine"
source venv/bin/activate
python main.py
# Server runs at http://localhost:8000
```

Verify it's running:
```bash
curl http://localhost:8000/health
# {"status":"ok","service":"EDITH Doc Engine"}
```

### Start the Extension (Development)

```bash
# From the project root
npm run dev
```

This launches WXT in dev mode and outputs the extension to `.output/chrome-mv3-dev/`.

### Load the Extension in Chrome

1. Open Chrome and go to `chrome://extensions`
2. Enable **Developer mode** (top-right toggle)
3. Click **Load unpacked**
4. Select the `.output/chrome-mv3-dev/` folder
5. Click the EDITH extension icon in the toolbar → **Open side panel**

### Build for Production

```bash
npm run build
# Output: .output/chrome-mv3/
```

---

## Usage Guide

Open the EDITH side panel by clicking the extension icon in Chrome's toolbar.

### Chat Mode
> 💬 Standard conversational AI

- Select **💬 Chat** from the mode bar
- Type your question or press 🎤 to use voice input
- Press **Enter** or the send button to submit
- Conversation history is saved automatically

---

### Agent Mode
> 🤖 Autonomous browser automation — EDITH controls your browser

- Select **🤖 Agent** from the mode bar
- Describe the task in plain English, e.g.:
  - *"Go to YouTube and search for Coldplay music"*
  - *"Search Amazon for wireless headphones under $50"*
  - *"Open Gmail and send an email to john@example.com about the meeting"*
- EDITH will take a snapshot of your current browser state, then autonomously click, type, scroll, and navigate to complete the task
- A live **progress log** shows each step being taken
- Click **⏹ Stop** at any time to halt execution

> ⚠️ **Warning**: Agent Mode has real control over your browser. It can click, type, and navigate on your behalf.

**Supported automations include:** web search, product shopping, YouTube, Gmail, WhatsApp Web, Google Sheets data entry, lead prospecting, and more.

---

### Research Mode
> 🔬 Multi-tab parallel web research

- Select **🔬 Research** from the mode bar
- Enter a research topic or question
- EDITH opens multiple tabs in parallel, scrapes results, and synthesizes a comprehensive answer
- Results are returned as a structured response in the chat

---

### Doc Mode
> 📄 Document Q&A using RAG + Groq

**Option A — Upload a file:**
1. Select **📄 Doc** from the mode bar
2. Click the 📎 (paperclip) button to attach a document
3. Supported formats: `.pdf`, `.docx`, `.pptx`, `.xlsx`, `.xls`, `.jpg`, `.jpeg`, `.png`, `.bmp`, `.gif`, `.tiff`
4. Type your question(s) in the text area (one per line for multiple questions)
5. Send — the backend parses the document, builds a FAISS index, and answers each question using Groq

**Option B — Query by URL:**
1. Select **📄 Doc** from the mode bar (without attaching a file)
2. Type a document URL followed by your question(s)
3. EDITH sends the URL to the Doc Engine, which downloads and parses the document automatically

The document context persists for follow-up questions within the same conversation.

---

## API Reference

The Doc Engine exposes three endpoints:

### `GET /health`
Health check.
```json
{ "status": "ok", "service": "EDITH Doc Engine" }
```

---

### `POST /api/v1/doc/run`
Query a document by URL.

**Request body:**
```json
{
  "documents": "https://example.com/paper.pdf",
  "questions": ["What is the main conclusion?", "Who are the authors?"]
}
```

**Response:**
```json
{
  "answers": ["The main conclusion is...", "The authors are..."]
}
```

---

### `POST /api/v1/doc/upload`
Upload and query a local file.

**Form data:**
| Field | Type | Description |
|---|---|---|
| `file` | File | The document file |
| `questions` | string | JSON array of question strings |

**Response:**
```json
{
  "answers": ["Answer 1...", "Answer 2..."]
}
```

---

## How It Works

### Agent Mode — Execution Loop

```
User prompt
    │
    ▼
Background Worker sends AGENT_RUN
    │
    ▼
LLM receives: System Prompt + Page Snapshot + Conversation History
    │
    ▼
LLM calls a Browser Tool (open_browser / click / type_text / scroll / ...)
    │
    ▼
automation.ts executes the action on the Chrome tab
    │
    ▼
New snapshot taken → fed back to LLM
    │
    ▼
Loop until LLM calls task_complete()
    │
    ▼
Result saved to conversation history → Sidepanel updated
```

### Doc Mode — RAG Pipeline

```
Document (file or URL)
    │
    ▼
document_parser.py
(PDF → PyMuPDF | DOCX → python-docx | PPTX → python-pptx + OCR
 XLSX → pandas | Image → pytesseract)
    │
    ▼
Text chunks
    │
    ▼
embeddings.py → sentence-transformers (all-MiniLM-L6-v2)
    │
    ▼
FAISS index built in-memory
    │
    ▼
Each question → top-k similar chunks retrieved
    │
    ▼
Groq LLM answers each question using retrieved context
    │
    ▼
Answers returned to Extension
```

---

## Keywords

`Agentic AI` · `Browser Extension` · `Large Language Models (LLM)` · `Retrieval-Augmented Generation (RAG)` · `FAISS` · `Semantic Search` · `Document Parsing` · `Natural Language Processing (NLP)` · `Browser Automation` · `Multi-tab Research` · `Voice Interface` · `Speech-to-Text` · `FastAPI` · `React.js` · `GPT` · `Groq` · `Chrome Extension` · `Autonomous Agent` · `Vector Embeddings` · `Context-Aware Query Answering` · `WXT` · `TypeScript`
