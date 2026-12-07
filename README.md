# Credit Underwriting Assistant

Upload a borrower's documents and financials, and get three AI-drafted outputs for a credit analyst to review:

| Output | What it contains |
|---|---|
| **Summary** | Key facts and risk factors, each with the page it came from |
| **Credit memo** | Borrower overview, financial analysis, risks, mitigants and a recommendation |
| **Alert report** | Early-warning signals, each with severity, evidence and a suggested action |

Financial ratios (debt service coverage, leverage, liquidity) are calculated by the code, not by the AI. The AI only explains them. Every output is marked as a draft and needs a human review before it can be downloaded.

---

## First-time setup (about 10 minutes)

You only do this once.

1. **Get a free OpenRouter API key.** Sign in at [openrouter.ai](https://openrouter.ai/settings/keys), click **Create API Key**, and copy it. No card is needed. The free models allow about 50 requests a day.
2. **Open the project in VS Code.** Choose **File → Open Folder…** and select the `credit-ai-assistant` folder. If VS Code asks whether you trust the authors, click **Yes**. If it offers to install recommended extensions, click **Install**.
3. **Run the setup.** In File Explorer, open the `credit-ai-assistant` folder and double-click **`setup.bat`**. A black window opens, installs everything, and says "Setup finished". Press any key to close it.
4. **Add your API key.** In VS Code, open the **`.env`** file from the file list on the left. Paste your key straight after `OPENROUTER_API_KEY=`, with no spaces or quotes, then save with **Ctrl+S**.

The `.env` file holds your secret key. Never share it or upload it anywhere.

**Using Claude instead (paid, higher quality):** in `.env`, change `LLM_PROVIDER=openrouter` to `LLM_PROVIDER=claude` and paste an Anthropic key after `ANTHROPIC_API_KEY=`.

## Using the app

1. Double-click **`run.bat`**. Your browser opens the app. Leave the black window open while you use it, and close it when you're done.
2. In the sidebar, turn on **Use the sample files** to try it with a made-up company. Or upload your own:
   - a **document**: PDF, Word (.docx) or text file, such as a loan application or annual report
   - **financials** (optional): a CSV or Excel file with one row per year, using the same column names as `samples/sample_financials.csv`
3. Pick a tab (**Summary**, **Credit memo** or **Alert report**) and click **Generate**. It takes up to a minute.
4. Read the draft and check its sources. Tick **I have reviewed this draft**, then click **Download as Word document**.

**Data safety:** free AI models may store and learn from what you send them. Use sample, made-up or public documents (for example, company filings from [SEC EDGAR](https://www.sec.gov/edgar/search/)) while you build. Don't upload real customers' data until your organisation has approved how it's handled.

---

## What each file does

| File or folder | What it's for |
|---|---|
| `setup.bat` / `run.bat` | Double-click to install, and to start the app |
| `app.py` | The screen you see in the browser |
| `credit_assistant/parsing.py` | Reads text out of PDF, Word and text files |
| `credit_assistant/financials.py` | Loads the financials and calculates the ratios |
| `credit_assistant/schemas.py` | Defines exactly what each output must contain |
| `credit_assistant/llm.py` | Sends the material to the AI (OpenRouter or Claude), with the instructions it follows |
| `credit_assistant/export.py` | Formats outputs for the screen and the Word download |
| `credit_assistant/audit.py` | Records every request and output in `logs/audit.jsonl` |
| `samples/` | A made-up borrower to test with |
| `tests/` | Automatic checks that the code works |
| `.env` | Your secret API key (not shared or uploaded) |

## Checking that everything works

In VS Code, choose **Terminal → Run Task… → Run tests**. All tests should show as passed. The tests don't use your API key and cost nothing.

## Common problems

| Problem | Fix |
|---|---|
| "The app isn't set up yet" | Run `setup.bat` first |
| "Could not find Python 3.12" | Install Python 3.12 from [python.org](https://www.python.org/downloads/) and tick **Add python.exe to PATH** |
| "API key is missing", "is wrong", or "No OpenRouter API key" | Check the `.env` file: the key must come straight after `=`, and the file must be saved. Then close the black window and double-click `run.bat` again |
| "No endpoints found matching your data policy" | On OpenRouter, open **Settings → Privacy** and allow free models (they may use your inputs), then try again |
| "Free usage limit" | Wait a minute and retry; if it keeps failing, the daily free limit is used up until tomorrow |
| "Wasn't in the expected format" | Free models are sometimes unreliable. Click Generate again |
| "No text found in this PDF" | The PDF is a scan (a picture of pages). Scanned documents aren't supported yet |

---

## Roadmap

Built so far (the underwriting stage):

- [x] Upload documents and financials, and extract text with page numbers
- [x] Ratios calculated in code
- [x] Summary, credit memo and alert report with page citations
- [x] Guardrails: low-confidence warnings, human review before download, audit log

Next steps:

- [ ] **Evaluate:** collect 10–20 sample documents with analyst-written memos and compare the outputs
- [ ] **Scanned PDFs:** add OCR (Tesseract)
- [ ] **Very long documents:** search the document for the relevant parts (a vector store) instead of sending all of it
- [ ] **Saving work:** a database (Postgres) for borrowers, documents and reports
- [ ] **More stages:** Monitoring (scheduled re-runs and alerts), Origination (fraud and consistency checks), then Collections
- [ ] **A separate backend (FastAPI)** once more than one app or user needs it
