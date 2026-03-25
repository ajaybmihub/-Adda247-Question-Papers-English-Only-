import os
import re
from scrapling.fetchers import Fetcher
import requests

def sanitize_filename(name):
    return re.sub(r'[\\/*?:"<>|]', "_", name).strip()

def download_file(url, filename, folder="downloads"):
    if not os.path.exists(folder):
        os.makedirs(folder)
    
    filepath = os.path.join(folder, filename)
    if os.path.exists(filepath):
        print(f"Skipping {filename}, already exists.")
        return

    print(f"Downloading {filename} from {url}...")
    try:
        header = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        r = requests.get(url, headers=header, stream=True, timeout=30, verify=False)
        r.raise_for_status()
        with open(filepath, 'wb') as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
        print(f"Saved to {filepath}")
    except Exception as e:
        print(f"Error downloading {url}: {e}")

def main():
    target_url = 'https://www.adda247.com/jobs/rpf-si-previous-year-question-papers/'
    print(f"Fetching {target_url}...")
    
    # Using Fetcher for static retrieval (curl-impersonate)
    page = Fetcher.get(target_url, verify=False)
    print(f"Status: {page.status}")

    tables = page.css('table')
    downloads_count = 0
    
    for i, table in enumerate(tables):
        rows = table.css('tr')
        if not rows:
            continue
            
        print(f"\nProcessing Table {i}...")
        
        # Find which row acts as a header
        header_idx = -1
        for row_idx, row in enumerate(rows):
            header_cols = [c.css('::text').get('').strip() for c in row.css('td, th')]
            if any(h in ["Paper", "Shift", "Click Here", "PDF (Hindi)", "PDF (English)", "Previous Year Question Papers"] for h in header_cols):
                header_idx = row_idx
                break
        
        if header_idx == -1:
            print("  Could not find header row for this table. Skipping.")
            continue
            
        header_cols = [c.css('::text').get('').strip() for c in rows[header_idx].css('td, th')]
        print(f"  Header: {header_cols}")
        
        # Detect column indices
        hindi_idx = -1
        english_idx = -1
        paper_name_idx = -1
        shift_idx = -1
        generic_click_idx = -1
        
        for idx, col in enumerate(header_cols):
            if "Hindi" in col:
                hindi_idx = idx
            elif "English" in col:
                english_idx = idx
            elif "Paper" in col or "Subject" in col:
                paper_name_idx = idx
            elif "Shift" in col:
                shift_idx = idx
            elif "Click Here" in col:
                generic_click_idx = idx

        if paper_name_idx == -1:
            # Maybe the first column is the paper name
            paper_name_idx = 0 if len(header_cols) > 0 else -1

        # Iterate over data rows
        for row in rows[header_idx + 1:]:
            cols = row.css('td')
            if len(cols) < 2:
                continue
                
            paper_text = cols[paper_name_idx].css('::text').get('').strip() if paper_name_idx != -1 and paper_name_idx < len(cols) else f"Table{i}_Paper"
            shift_text = cols[shift_idx].css('::text').get('').strip() if shift_idx != -1 and shift_idx < len(cols) else ""
            
            base_name = sanitize_filename(f"{paper_text}_{shift_text}")
            
            # Download Hindi
            if hindi_idx != -1 and hindi_idx < len(cols):
                links = cols[hindi_idx].css('a')
                if links:
                    url = links[0].attrib.get('href')
                    if url and url.endswith('.pdf'):
                        filename = f"{base_name}_Hindi.pdf"
                        download_file(url, filename)
                        downloads_count += 1
            
            # Download English
            if english_idx != -1 and english_idx < len(cols):
                links = cols[english_idx].css('a')
                if links:
                    url = links[0].attrib.get('href')
                    if url and url.endswith('.pdf'):
                        filename = f"{base_name}_English.pdf"
                        download_file(url, filename)
                        downloads_count += 1
                        
            # Handle Generic Click Here (Table 1 type)
            if generic_click_idx != -1 and generic_click_idx < len(cols) and hindi_idx == -1 and english_idx == -1:
                links = cols[generic_click_idx].css('a')
                if links:
                    url = links[0].attrib.get('href')
                    if url and url.endswith('.pdf'):
                        filename = f"{base_name}.pdf"
                        download_file(url, filename)
                        downloads_count += 1

    print(f"\nTotal downloads attempted: {downloads_count}")

if __name__ == "__main__":
    main()
