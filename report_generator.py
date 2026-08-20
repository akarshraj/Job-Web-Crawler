import os
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

def generate_excel_report(match_results: list[dict], output_filename: str = "Job_Match_Report.xlsx"):
    """
    Takes processed match results, saves them into a new Excel sheet,
    sorts by compatibility, and applies premium corporate formatting.
    """
    if not match_results:
        print("⚠️ No match results provided to generate a report.")
        return

    print(f"⏳ Step 5: Structuring data and saving to {output_filename}...")
    
    # 1. Convert list of dicts to a Pandas DataFrame
    df = pd.DataFrame(match_results)
    
    # Ensure columns are ordered logically
    column_order = [
        "company_name", "compatibility_score", "identified_roles", 
        "fit_summary", "careers_url", "linkedin_url"
    ]
    df = df[column_order]
    
    # Clean up display formats
    df["identified_roles"] = df["identified_roles"].apply(lambda x: ", ".join(x) if isinstance(x, list) else x)
    
    # Sort by compatibility score in descending order (highest match first)
    df = df.sort_values(by="compatibility_score", ascending=False)
    
    # Rename headers for the spreadsheet interface
    df.columns = [
        "Company Name", "Match Score (%)", "Identified Roles", 
        "AI Fit Summary", "Careers Page Link", "HR / LinkedIn Contact"
    ]
    
    # Save raw data to Excel using the openpyxl engine
    df.to_excel(output_filename, index=False, sheet_name="Match Matrix")
    
    # 2. Open the workbook with openpyxl to apply premium styles
    wb = load_workbook(output_filename)
    ws = wb["Match Matrix"]
    
    # --- Define Styling Themes ---
    navy_header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
    white_bold_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    regular_font = Font(name="Segoe UI", size=10)
    bold_font = Font(name="Segoe UI", size=10, bold=True)
    
    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )
    
    # Format Header Row
    ws.row_dimensions[1].height = 26
    for col_idx in range(1, ws.max_column + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = navy_header_fill
        cell.font = white_bold_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border

    # Format Data Rows
    for row_idx, row in enumerate(ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=1, max_col=ws.max_column), start=2):
        ws.row_dimensions[row_idx].height = 22 # Give rows some breathing room
        
        # Pull score cell value for target color highlighting
        score_cell = ws.cell(row=row_idx, column=2)
        score = int(score_cell.value) if score_cell.value is not None else 0
        
        # Determine highlighting based on hot/warm/cold scores
        if score >= 75:
            score_fill = PatternFill(start_color="D8E4BC", end_color="D8E4BC", fill_type="solid")
        elif score >= 40:
            score_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
        else:
            score_fill = PatternFill(fill_type=None)
            
        score_cell.fill = score_fill
        score_cell.font = bold_font
        score_cell.alignment = Alignment(horizontal="center", vertical="center")

        for col_idx, cell in enumerate(row, start=1):
            cell.border = thin_border
            if col_idx != 2: # Keep standard text rules for other columns
                cell.font = regular_font
                if col_idx in (5, 6): # Left align long web URLs
                    cell.alignment = Alignment(horizontal="left", vertical="center")
                else:
                    cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

    # 3. FIXED: Safe Column Auto-Fit Engine using absolute column positioning
    for col_idx in range(1, ws.max_column + 1):
        max_len = 0
        col_letter = get_column_letter(col_idx)
        
        for row_idx in range(2, ws.max_row + 1):  # Start from row 2 to skip headers
            cell_value = ws.cell(row=row_idx, column=col_idx).value
            val_to_check = str(cell_value or '')
            if len(val_to_check) > max_len:
                max_len = len(val_to_check)
        
        # Set dynamic widths depending on specific column content types
        if col_letter in ['D', 'C']: # Fit summary & Roles wrap text nicely
            ws.column_dimensions[col_letter].width = 45
        else:
            ws.column_dimensions[col_letter].width = max(max_len + 3, 15)
            
    # Save the polished dashboard
    wb.save(output_filename)
    print(f"✅ Sheet styling complete! Saved perfectly as '{output_filename}'")

if __name__ == "__main__":
    mock_pipeline_data = [
        {
            "company_name": "Sigmoid",
            "compatibility_score": 85,
            "identified_roles": ["Senior Backend Engineer", "Data Engineer"],
            "fit_summary": "Excellent alignment with stack. Core job matches technical experience requirements using Java, Spring Boot, PySpark, and distributed microservices infrastructure seamlessly.",
            "careers_url": "http://sigmoid.com",
            "linkedin_url": "https://linkedin.com"
        },
        {
            "company_name": "ANSR",
            "compatibility_score": 20,
            "identified_roles": ["Frontend Developer"],
            "fit_summary": "Low technical relevance. The current landing portal only specifies UI/UX or alternative functional divisions that do not tightly focus on distributed Java backend frameworks.",
            "careers_url": "http://ansr.com",
            "linkedin_url": "https://linkedin.com"
        }
    ]
    
    generate_excel_report(mock_pipeline_data)
