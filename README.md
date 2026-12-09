# 💻 AetherOS — Filesystem-Native AI IDE, Linux CLI & Multi-Agent System

**AetherOS** is a modular, tool-augmented AI workspace built with **LangChain**, **LangGraph ReAct Agents**, **LCEL Runnables**, **Groq**, and **Streamlit**. It fuses a **sandboxed Virtual Linux CLI & VS Code-style IDE** (`drive/`) with a **real-time streaming AI agent** that can search the live web, scrape webpages, and create, read, update, and list files inside your workspace.

---

## ✨ Key Features

### 1. Virtual Linux CLI & Sandboxed Drive (`cli_engin.py`)
- **Isolated Root Drive (`./drive/`):** Terminal commands and AI file operations work inside `drive/` with path-traversal protection.
- **Shell Command Set:** Navigate and manage workspaces using `mkdir`, `cd`, `ls`, `tree`, `touch`, `open`, `cat`, `grep`, `save`, `clear`, `rm`, `pwd`, and `help`.
- **Per-Folder Persistent Memory (`.history.json`):** Each directory keeps its own chat history. Switching folders (`cd tech` vs. `cd finance`) loads that workspace's conversation, which survives browser refreshes.

### 2. Filesystem-Native ReAct AI Agent (`agents.py` & `tools.py`)
- **Autonomous File Operations:** `@tool` bindings (`drive_write_file`, `drive_read_file`, `drive_list_files`) let the AI create files and parent folders, generate Markdown reports, and propose edits for your approval.
- **Live Web Discovery & Extraction:** **Tavily Search (`web_search`)** and **BeautifulSoup (`scrape_webpage`)** provide real-time research and URL summarization.
- **Model Switcher & Fallback:** Switch between `openai/gpt-oss-20b` and `openai/gpt-oss-120b`. If a model call fails (for example, a Groq `429` rate limit), `ModelFallbackMiddleware` tries the other model.

### 3. VS Code-Style Split-Pane IDE (`chat_app.py`)
- **Collapsible Folder Explorer:** Expand or collapse nested directories (`▶` / `▼`) in the sidebar and click any file to open it.
- **Split-Pane Live Preview & Editor:** View rendered Markdown or use the **Edit & Save** tab to modify files manually.
- **Imports & `.zip` Export:** Import files or folders using the **`+`** button in the chat bar or the sidebar uploader, and export any workspace folder as a `.zip` archive.

### 4. Legacy 4-Stage Research Pipeline (`pipeline.py`)
- A standalone CLI pipeline (`Web Scout → Deep Reader → Synthesis Writer → Peer Critic`) for batch multi-source research reports.

---

## 🔒 Safety Measures (Agent Tools)

| Protection | Behaviour |
| :--- | :--- |
| Drive sandbox | AI file reads and writes are restricted to `drive/` |
| Hidden files | The AI file tools cannot read, write, or list dotfiles such as `.history.json` |
| Edit approval | Agent changes to existing files wait for Approve or Reject after a diff, and the old version is backed up |
| URL filtering | The scraper accepts only `http`/`https` URLs that resolve to public IP addresses, and checks each redirect |
| Size limits | Downloads and tool outputs are capped, and clipped text is marked `[truncated]` |

**Known limitations:** Approval covers only the agent write tool. URL filtering does not fully prevent DNS rebinding. Content from web pages and files can still attempt prompt injection.

---

## 📁 Project Structure

```text
multi_agent_AI/
├── drive/               # Sandboxed virtual Linux root drive (auto-created)
│   └── <workspace>/     # User/AI folders with Markdown notes & .history.json
├── .env                 # API credentials (GROQ_API_KEY, TAVILY_API_KEY)
├── requirements.txt     # Python dependencies
├── cli_engin.py        # VirtualLinuxFS command parser, grep, zip export & folder history
├── approvals.py         # Diff approval and backups for AI edits
├── tools.py             # Tavily search, safe web scraper & Drive @tool functions
├── agents.py            # Streaming ReAct agent with model fallback middleware
├── chat_app.py          # Streamlit VS Code Explorer + Split Editor + CLI Chat UI
├── pipeline.py          # Optional CLI 4-stage batch research pipeline
└── README.md            # Project documentation
```

---

## 🚀 Setup & Installation

**Requires Python 3.10 or newer.**

### 1. Clone & Create Virtual Environment
```powershell
git clone <your-repo-url>
cd multi_agent_AI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies
```powershell
pip install -r requirements.txt
```
*(Or using `uv`: `uv pip install -r requirements.txt`)*

### 3. Configure Environment Variables
Create a `.env` file in the project root:
```env
GROQ_API_KEY=gsk_your_groq_api_key_here
TAVILY_API_KEY=tvly_your_tavily_api_key_here
```

Keep secrets and local data out of Git by adding these to `.gitignore`:
```text
.env
.venv/
drive/
```

---

## 💻 Usage

### Launch AetherOS IDE & Streaming Chatbot
```powershell
streamlit run chat_app.py
```

### Virtual Linux CLI Commands
Type any of these commands into the chat input bar:

| Command | Example | Description |
| :--- | :--- | :--- |
| `mkdir <folder>` | `mkdir tech` | Create a new workspace folder inside `drive/` |
| `cd <folder>` | `cd tech` / `cd ..` / `cd ~` | Switch folders and load that folder's chat history |
| `ls` / `tree` | `ls` / `tree` | List files and nested directories in the current path |
| `touch <file>` | `touch notes.md` | Create and open a file in the right-pane editor |
| `save [file]` | `save` / `save summary.md` | Save the current conversation into a Markdown file |
| `cat [file]` | `cat notes.md` | Display a file's contents in the terminal |
| `grep <keyword>` | `grep WebRTC` | Search for a keyword across files in `drive/` |
| `clear [file]` | `clear` | Reset the active chat and wipe the active file's content |
| `rm <target>` | `rm notes.md` | Delete a file or directory |
| `help` | `help` | Display the CLI reference guide |

### Autonomous AI Prompts
Ask the AI in natural language to combine web research with file actions:
- *"Research WebRTC SFU vs MCU scaling in 2026 and save a comparison table to `tech/webrtc.md`."*
- *"Read `notes.md` and summarize the key action items."*
- *"Update `tech/webrtc.md`, then review the diff and approve it."*
- Click **`+`** in the input bar to import local files or folders into your current workspace and analyze them.

### Run the 4-Stage CLI Research Pipeline
```powershell
python pipeline.py
```

---

## 🛠️ Tech Stack
- **Agent Orchestration:** LangChain (`create_agent` ReAct agent on LangGraph), LCEL Runnables
- **LLM Inference:** Groq (`ChatGroq` with streaming and `ModelFallbackMiddleware`)
- **Web Search & Scraping:** Tavily Search API, BeautifulSoup4, Requests, `lxml`
- **Frontend & Virtual IDE:** Streamlit