import streamlit as st
import os
import re
import requests
from scrapling.fetchers import Fetcher
import time

# Set page config for a premium look
st.set_page_config(
    page_title="Adda247 PDF Downloader",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for aesthetics
st.markdown("""
    <style>
    .main {
        background-color: #f8f9fa;
    }
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
        background-color: #ff4b4b;
        color: white;
    }
    .stDownloadButton>button {
        background-color: #007bff;
        color: white;
    }
    .css-1n76uvr {
        gap: 2rem;
    }
    .title-text {
        color: #ff4b4b;
        font-family: 'Inter', sans-serif;
        font-weight: 700;
        text-align: center;
        margin-bottom: 30px;
    }
    .success-text {
        color: #28a745;
        font-size: 1.2rem;
        font-weight: 600;
    }
    </style>
""", unsafe_allow_html=True)

def sanitize_filename(name):
    # Remove special characters from filenames
    return re.sub(r'[\\/*?:"<>|]', "_", name).strip()

def download_file(url, filename, folder="downloads"):
    if not os.path.exists(folder):
        os.makedirs(folder)
    
    filepath = os.path.join(folder, filename)
    
    header = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    try:
        # Use requests for the actual download
        r = requests.get(url, headers=header, stream=True, timeout=30, verify=False)
        r.raise_for_status()
        with open(filepath, 'wb') as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        return True
    except Exception as e:
        st.error(f"Error downloading {filename}: {e}")
        return False

def scrape_english_pdfs(target_url):
    status_msg = st.empty()
    progress_bar = st.progress(0)
    
    status_msg.info(f"Fetching page content from {target_url}...")
    try:
        page = Fetcher.get(target_url, verify=False)
    except Exception as e:
        st.error(f"Failed to fetch {target_url}: {e}")
        return []

    tables = page.css('table')
    all_links = []
    
    # Trackers for the crawl
    found_tables = 0
    
    for i, table in enumerate(tables):
        rows = table.css('tr')
        if not rows:
            continue
            
        # 1. Identify Header Row (Require at least 2 columns to be a valid data header)
        header_idx = -1
        for row_idx, row in enumerate(rows):
            header_cols = [c.css('::text').get('').strip().lower() for c in row.css('td, th')]
            if len(header_cols) < 2:
                continue
            potential_headers = ["paper", "shift", "click here", "pdf", "download", "english", "hindi", "exam", "subject"]
            if any(any(ph in col for ph in potential_headers) for col in header_cols):
                header_idx = row_idx
                # Prefer a header with 'english' or 'hindi' if available later, but this is a good first candidate
                if any("english" in col or "hindi" in col for col in header_cols):
                    break
        
        if header_idx == -1:
            continue
            
        found_tables += 1
        header_row = rows[header_idx]
        header_cols = [c.css('::text').get('').strip() for c in header_row.css('td, th')]
        num_header_cols = len(header_cols)
        
        # 2. Detect English & Hindi column mappings
        english_indices = []
        hindi_indices = []
        paper_name_idx = -1
        shift_idx = -1
        generic_indices = []
        
        for idx, col in enumerate(header_cols):
            col_lower = col.lower()
            if "english" in col_lower:
                english_indices.append(idx)
            if "hindi" in col_lower:
                hindi_indices.append(idx)
            
            if any(k in col_lower for k in ["paper", "subject", "exam", "date"]):
                if paper_name_idx == -1:
                    paper_name_idx = idx
            if "shift" in col_lower:
                shift_idx = idx
            if any(k in col_lower for k in ["click here", "download", "link", "pdf"]):
                generic_indices.append(idx)

        # 3. Strict Decision Logic for English only
        target_indices = []
        if english_indices:
            target_indices = [idx for idx in english_indices if idx not in hindi_indices]
        else:
            target_indices = [idx for idx in generic_indices if idx not in hindi_indices]
        
        target_indices = list(dict.fromkeys(target_indices))

        # 4. Extract URLs
        for j, row in enumerate(rows[header_idx + 1:]):
            cols = row.css('td')
            num_row_cols = len(cols)
            if num_row_cols < 1:
                continue
                
            # Handle shifted rows (e.g. merged first column)
            # If row has fewer columns than header, we assume it's shifted from the left
            col_offset = num_header_cols - num_row_cols
            if col_offset < 0: col_offset = 0
            
            p_idx = paper_name_idx - col_offset if paper_name_idx != -1 else 0
            s_idx = shift_idx - col_offset if shift_idx != -1 else -1
            
            paper_text = cols[p_idx].css('::text').get('').strip() if 0 <= p_idx < num_row_cols else ""
            if not paper_text:
                paper_text = f"T{i}_R{j}"
                
            shift_text = cols[s_idx].css('::text').get('').strip() if 0 <= s_idx < num_row_cols else ""
            
            if not paper_text and not shift_text and not row.css('a'):
                continue

            for t_idx_orig in target_indices:
                t_idx = t_idx_orig - col_offset
                if 0 <= t_idx < num_row_cols:
                    links = cols[t_idx].css('a')
                    for link in links:
                        url = link.attrib.get('href')
                        link_text = link.css('::text').get('').strip()
                        
                        # STRICTOR FILTER: If link text is "Download PDF" and "english" is NOT in the header for this specific col
                        # And we are on the SSC GD page where we know "Download PDF" is Hindi
                        if "hindi" in link_text.lower() or ("Download PDF" in link_text and "english" not in header_cols[t_idx_orig].lower()):
                            continue
                                
                        if url and url.lower().endswith('.pdf'):
                            unique_filename = sanitize_filename(f"T{i}_R{j}_{paper_text}_{shift_text}_English.pdf")
                            if len(unique_filename) > 150:
                                unique_filename = unique_filename[0:140] + ".pdf"
                                    
                            all_links.append({"filename": unique_filename, "url": url})
                            break

    return all_links

# Sidebar UI
with st.sidebar:
    st.image("https://scrapling.readthedocs.io/en/latest/_static/logo.png", width=100)
    st.title("Scrapling PDF Downloader")
    st.write("Extract English PDFs from Adda247 Exam pages effortlessly.")
    
    st.markdown("---")
    st.subheader("Instructions")
    st.write("1. Paste the URL of the Adda247 job page.")
    st.write("2. Click 'Start Download Process'.")
    st.write("3. Files will be saved to your local `downloads` folder.")

# Main UI
st.title("📚 Adda247 Question Papers [English Only]")
st.subheader("Automated English PDF Extractor")

url_input = st.text_input("Adda247 Page URL", "https://www.adda247.com/jobs/rpf-si-previous-year-question-papers/", placeholder="Enter URL here...")

if st.button("Start Download Process"):
    if not url_input.strip():
        st.warning("Please enter a valid URL.")
    else:
        with st.status("Initializing Scraper...", expanded=True) as status:
            st.write("Searching for English PDF links...")
            links = scrape_english_pdfs(url_input)
            
            if not links:
                st.error("No English PDF links found on this page. Please check the URL.")
                status.update(label="Scanning Failed", state="error")
            else:
                st.success(f"Found {len(links)} English PDF links!")
                status.update(label="Scanned Successfully", state="complete")
                
                st.divider()
                st.subheader("Download Progress")
                
                # Download logic
                download_progress = st.progress(0)
                download_status = st.empty()
                
                success_count = 0
                for i, item in enumerate(links):
                    download_status.text(f"Downloading ({i+1}/{len(links)}): {item['filename']}")
                    if download_file(item['url'], item['filename']):
                        success_count += 1
                    download_progress.progress((i + 1) / len(links))
                
                download_status.markdown(f"✅ **Process Complete!** Successfully downloaded **{success_count}** files.")
                
                if success_count > 0:
                    st.toast(f"Successfully downloaded {success_count} files!")
                    st.info(f"All files have been saved to the `{os.path.abspath('downloads')}` directory.")

# Footer
st.markdown("---")
st.markdown("<p style='text-align: center; color: grey;'>Built with Scrapling & Streamlit 🚀</p>", unsafe_allow_html=True)
