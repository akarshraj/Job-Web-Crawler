import os
import pandas as pd

def load_and_clean_companies(file_path: str) -> list[dict]:
    """
    Loads the company tracker excel sheet, sanitizes URLs, 
    handles missing records, and skips duplicate company names (keeping only the first).
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Excel file not found at: {file_path}")
    
    print(f"⏳ Reading dataset from '{file_path}'...")
    # Load the sheet using pandas
    df = pd.read_excel(file_path)
    
    # Define exact column mapping based on your layout
    col_company = "Company Name"
    col_website = "Company Website"
    col_linkedin = "Linkedin URL"
    
    # Validate that necessary columns exist
    required_cols = [col_company, col_website, col_linkedin]
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise KeyError(f"Missing required columns in Excel: {missing_cols}. Please verify headers.")
        
    cleaned_companies = []
    seen_companies = set()  # <-- ADDED: Set to keep track of unique company names
    
    # Iterate through records and clean data
    for index, row in df.iterrows():
        # Strip trailing/leading whitespaces and convert NaN to None
        company_name = str(row[col_company]).strip() if pd.notna(row[col_company]) else None
        website_url = str(row[col_website]).strip() if pd.notna(row[col_website]) else None
        linkedin_url = str(row[col_linkedin]).strip() if pd.notna(row[col_linkedin]) else None
        
        # Skip completely empty rows or rows missing a company name
        if not company_name or company_name.lower() == "nan":
            continue
            
        # <-- ADDED: Deduplication Logic
        # Convert to lower-case to catch variations like "Sigmoid" vs "sigmoid"
        company_key = company_name.lower()
        if company_key in seen_companies:
            continue  # Skip this row entirely since we already processed the 1st instance
            
        seen_companies.add(company_key)  # Mark this company as seen
        
        # Simple URL sanitization (Prepend https:// if missing)
        if website_url and not website_url.startswith(("http://", "https://")):
            website_url = "https://" + website_url
            
        cleaned_companies.append({
            "row_index": index + 2, # Match 1-based Excel row numbering
            "company_name": company_name,
            "company_website": website_url,
            "linkedin_url": linkedin_url
        })
        
    return cleaned_companies

if __name__ == "__main__":
    EXCEL_FILE = "bengaluru_records.xlsx"
    
    try:
        companies = load_and_clean_companies(EXCEL_FILE)
        
        print(f"\n✅ STEP 2 SUCCESSFUL! Loaded {len(companies)} UNIQUE company records.")
        print("-" * 60)
        
        # Preview the first 3 cleaned records
        for comp in companies[:3]:
            print(f"Row {comp['row_index']} | {comp['company_name']}")
            print(f"  🌐 Website: {comp['company_website']}")
            print(f"  💼 Contact: {comp['linkedin_url']}")
            print("-" * 60)
            
    except Exception as e:
        print(f"\n❌ Step 2 Failed: {e}")
