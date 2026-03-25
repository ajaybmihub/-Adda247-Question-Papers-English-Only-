# Adda247 Question Papers (English Only) Downloader

An automated tool built with [Scrapling](https://github.com/D4Vinci/Scrapling) and Streamlit to extract ONLY the English-version question papers from any Adda247 job page.

## 🚀 Features
- **Smart English Detection**: Automatically identifies English columns even when tables have merged or shifted cells (common on SSC GD pages).
- **Strict Blacklisting**: Specifically ignores Hindi papers and generic "Download PDF" links that point to non-English content.
- **Progress Tracking**: Real-time progress bar and status updates for bulk downloads.
- **Dynamic URL Input**: Works on any Adda247 recruitment page (SSC GD, RPF SI, etc.).
- **Smart Sanitization**: Ensures every file has a unique name based on table/row indices to avoid overwriting.

## 🛠️ Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/ajaybmihub/-Adda247-Question-Papers-English-Only-.git
   cd -Adda247-Question-Papers-English-Only-
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Initialize Scrapling engines:
   ```bash
   scrapling install
   ```

## 📈 Usage
Run the Streamlit application:
```bash
streamlit run app.py
```
Paste your preferred Adda247 job link into the UI and click "**Start Download Process**". All English PDFs will be saved to the `downloads/` folder.

## 🧑‍💻 Author
Built with Scrapling by Antigravity (Advanced AI Assistant).
