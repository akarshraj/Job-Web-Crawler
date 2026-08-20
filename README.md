# 💼 AI-Powered Automated Career Site Matcher

An intelligent, local automation tool that processes a directory of company websites, crawls their career portals in parallel batches using local GPU acceleration, and matches open roles against a candidate's resume using Google Gemini AI. 

The application outputs a beautifully formatted, ranked, and color-coded Excel dashboard, as well as an interactive web UI for seamless sorting and filtering.

---

## ✨ Features

- **Automated Resume Parsing (Step 1):** Ingests a raw `.pdf` or `.docx` resume and uses Gemini AI to structure an anchor candidate profile (Skills, Seniority, Target Titles).
- **Smart Directory Cleaning & Deduplication (Step 2):** Reads an Excel tracking sheet, fixes malformed URLs, and drops duplicate company names (keeping only the first instance) to maximize speed and preserve API quotas.
- **High-Speed GPU Web Crawler (Step 3):** Uses **Playwright** headless browser automation to visit company homepages. Features dual-layer discovery:
  1. *Direct Sub-URL Guessing* (`/careers`, `/jobs`) to bypass marketing fluff.
  2. *Parallel Asynchronous Worker Batches* matching the rendering throughput directly to your local **GPU/VRAM**.
- **Quota-Resilient AI Matching Engine (Step 4):** Bundle evaluations inside custom 5-in-1 multi-company prompt schema structures. Leverages `gemini-3.5-flash-lite` to safely bypass API rate limitations.
- **Premium Excel Report Generator (Step 5):** Sorts leads automatically from highest compatibility score to lowest and applies professional corporate styling (Emerald Green for high match, Pastel Yellow for warm match).
- **Interactive Local Dashboard (Step 7):** Provides a visual **Streamlit Web UI** app to track discovered roles, search keywords, and slide scores in real-time.

---

## 🛠️ Tech Stack & Requirements

- **Language:** Python 3.10+
- **Browser Automation:** Playwright (Headless Chromium)
- **Data Engine:** Pandas, OpenPyXL
- **AI Core Engine:** Google GenAI SDK (Gemini AI Studio API)
- **Frontend Dashboard:** Streamlit
- **Hardware Acceleration:** Native GPU rendering configuration enabled

---

## 🚀 Installation & Setup

### 1. Clone the Repository
```bash
git clone https://github.com
cd ai-career-matcher
```

### 2. Install Python Dependencies
```bash
pip install pandas openpyxl pypdf pydantic google-genai playwright streamlit
```

### 3. Install Playwright Web Drivers
```bash
playwright install chromium
```

### 4. Configure Your Free Gemini API Key
Head over to [Google AI Studio](https://a ://google.com), generate a free API key within a fresh sandboxed project, and expose it to your environment console:

* **Windows (Command Prompt):**
  ```cmd
  set GEMINI_API_KEY=AIzaSyYourSecretKeyHere
  ```
* **Windows (PowerShell):**
  ```powershell
  $env:GEMINI_API_KEY="AIzaSyYourSecretKeyHere"
  ```
* **Mac/Linux:**
  ```bash
  export GEMINI_API_KEY="AIzaSyYourSecretKeyHere"
  ```

---

## 📦 Data Inputs Layout Setup

Place your initial baseline files inside the application root directory matching these names:

1. **`Akarsh_Raj_Resume.pdf`**: Your personal engineering resume layout.
2. **`bengaluru_records.xlsx`**: An Excel sheet tracker matching the following structural header configurations:
   - `Company Name` 
   - `Company Website` (Can point cleanly to standard company homepages)
   - `Linkedin URL` (Holds corporate page references or individual recruiter contacts)

---

## 🏃‍♂️ Running the Application

### Phase 1: Run the Automation Pipeline
Execute the master controller layer script. This handles the extraction, scraping, matching, and generation workflows sequentially:
```bash
python main_pipeline.py
```

*The script utilizes exponential backoff layers to handle 503 server overloads dynamically, batching processes through your GPU architecture safely.*

### Phase 2: Launch the Web UI Interface Dashboard
Once the output spreadsheet `Final_Job_Match_Report.xlsx` is compiled, open your interactive frontend matrix viewer tool:
```bash
streamlit run app_dashboard.py
```
*Your browser will automatically open to `http://localhost:8501` to view your ranked application paths.*

---

## 📂 Project Architecture

```text
├── Akarsh_Raj_Resume.pdf    # Source Resume Profile
├── bengaluru_records.xlsx   # Input Target Company Lead Directory
├── resume_parser.py         # Parses text and generates anchor profiles
├── excel_reader.py          # Data ingestion and unique key sanitization 
├── career_crawler.py        # Concurrent GPU-accelerated web scraping
├── matching_engine.py       # Core AI analytical matching parameters
├── report_generator.py      # Premium conditional Excel formatting layers
├── main_pipeline.py         # Master workflow orchestrator layer
├── app_dashboard.py         # Streamlit UI dashboard interface application
└── Final_Job_Match_Report.xlsx # Sorted, styled output data report matrix
```

---

## 📄 License
Distributed under the MIT License. Feel free to fork, adjust batch limits, and share with your networks!
