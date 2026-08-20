import os
import json
import asyncio
import time
from excel_reader import load_and_clean_companies
from career_crawler import run_crawler_pipeline
from report_generator import generate_excel_report
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

# 1. Structure the multi-company response model using Pydantic arrays
class SingleCompanyMatch(BaseModel):
    company_name: str
    is_hiring_relevant_roles: bool
    identified_roles: list[str]
    compatibility_score: int
    fit_summary: str

class BulkMatchResponse(BaseModel):
    matches: list[SingleCompanyMatch]

def analyze_bulk_matches(resume_profile: dict, companies_batch: list[dict]) -> list[dict]:
    """
    Sends a block of companies to Gemini. Includes an automatic exponential backoff 
    retry system to handle temporary 503 UNAVAILABLE server spikes.
    """
    api_key_value = os.environ.get("GEMINI_API_KEY")
    if not api_key_value:
        raise ValueError("Missing GEMINI_API_KEY environment variable.")

    client = genai.Client(api_key=api_key_value)

    target_roles = ", ".join(resume_profile.get("target_job_titles", []))
    core_tech = ", ".join(resume_profile.get("core_skills", []))
    seniority = resume_profile.get("seniority_level", "Mid, Senior")

    # Build a combined text stream segmenting each target company cleanly
    company_payloads_text = ""
    for idx, comp in enumerate(companies_batch, start=1):
        company_payloads_text += f"\n--- COMPANY #{idx}: {comp['company_name']} ---\n"
        company_payloads_text += f"SCRAPED CONTENT:\n{comp['raw_text_content']}\n"

    prompt = f"""
    You are an enterprise talent tracking assistant mapping an engineer profile to a batch of scraped career pages.
    
    CANDIDATE ENGINE RULES PROFILE:
    - Target Roles: [{target_roles}]
    - Core Technical Stack: [{core_tech}]
    - Target Seniority: {seniority}

    COMPANIES TO EVALUATE:
    {company_payloads_text}

    INSTRUCTIONS:
    Evaluate each company separately and map them directly to the provided list schema array.
    If a company's web text consists of general marketing text or failed scrape notifications, give a compatibility_score of 0 and note it in the fit_summary.
    """

    # --- Robust Exponential Backoff Retry Loop ---
    max_retries = 3
    initial_delay = 4.0  # Seconds to wait on first failure
    
    for attempt in range(max_retries + 1):
        try:
            response = client.models.generate_content(
                model='gemini-3.5-flash-lite',
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=BulkMatchResponse,
                    temperature=0.1
                ),
            )
            parsed_data = json.loads(response.text)
            return parsed_data.get("matches", [])
            
        except Exception as e:
            error_str = str(e)
            # If it's a 503 or overloaded error, wait and try again
            if "503" in error_str or "UNAVAILABLE" in error_str or "Overloaded" in error_str:
                if attempt < max_retries:
                    sleep_time = initial_delay * (2 ** attempt)  # 4s, then 8s, then 16s
                    print(f"   ⚠️ Gemini server is busy (503). Retrying batch in {sleep_time} seconds (Attempt {attempt + 1}/{max_retries})...")
                    time.sleep(sleep_time)
                    continue
            
            # If it's a different error or we ran out of retries, print failure and break
            print(f"⚠️ Bulk AI Match request encountered a permanent error: {e}")
            break

    # Fallback return to keep the rest of the execution moving safely if all retries fail
    return [
        {
            "company_name": c["company_name"],
            "is_hiring_relevant_roles": False,
            "identified_roles": [],
            "compatibility_score": 0,
            "fit_summary": "Skipped because the AI server was temporarily unavailable after multiple retries."
        } for c in companies_batch
    ]

async def main():
    print("=" * 60)
    print(" 🚀 ACCELERATED SINGLE-SHOT MULTI-BATCH PIPELINE ")
    print("=" * 60)

    RESUME_PROFILE_PATH = "parsed_profile.json"
    EXCEL_INPUT_FILE = "bengaluru_records.xlsx"
    OUTPUT_REPORT_FILE = "Final_Job_Match_Report.xlsx"
    
    if not os.path.exists(RESUME_PROFILE_PATH):
        print(f"❌ Error: Anchor profile not found at '{RESUME_PROFILE_PATH}'.")
        return
        
    with open(RESUME_PROFILE_PATH, "r", encoding="utf-8") as f:
        resume_profile = json.load(f)

    try:
        companies_list = load_and_clean_companies(EXCEL_INPUT_FILE)
        print(f"✅ Loaded {len(companies_list)} unique companies.\n")
    except Exception as e:
        print(f"❌ Error: {e}")
        return

    print("⏳ Step 3: Launching Parallel GPU Browser Crawler...")
    crawled_results = await run_crawler_pipeline(companies_list)
    print(f"✅ Web scrapers successfully retrieved layouts for {len(crawled_results)} pages.\n")

    print("⏳ Step 4: Activating Multi-Shot AI Engine (5-in-1 Bulk Batching)...")
    final_pipeline_records = []
    
    # Process evaluations in chunks of 10 to protect your daily free tokens
    bulk_chunk_size = 5
    
    for i in range(0, len(crawled_results), bulk_chunk_size):
        batch_chunk = crawled_results[i:i + bulk_chunk_size]
        print(f"   🚀 Submitting bulk AI processing block: Items {i+1} to {min(i + bulk_chunk_size, len(crawled_results))}...")
        
        # Fire off the single bulk API call
        ai_bulk_evaluations = analyze_bulk_matches(resume_profile, batch_chunk)
        
        # Map back web URLs and structural trackers to the AI results
        for scraped_comp in batch_chunk:
            # Find the corresponding AI assessment item by company name matching
            ai_evaluation = next(
                (item for item in ai_bulk_evaluations if item["company_name"].lower() == scraped_comp["company_name"].lower()), 
                None
            )
            
            if ai_evaluation:
                enriched_record = {
                    "company_name": scraped_comp["company_name"],
                    "careers_url": scraped_comp["careers_url"],
                    "linkedin_url": scraped_comp["linkedin_url"],
                    "compatibility_score": ai_evaluation.get("compatibility_score", 0),
                    "identified_roles": ai_evaluation.get("identified_roles", []),
                    "fit_summary": ai_evaluation.get("fit_summary", "No detail populated.")
                }
            else:
                enriched_record = {
                    "company_name": scraped_comp["company_name"],
                    "careers_url": scraped_comp["careers_url"],
                    "linkedin_url": scraped_comp["linkedin_url"],
                    "compatibility_score": 0,
                    "identified_roles": [],
                    "fit_summary": "Skipped during collection consolidation framework."
                }
            final_pipeline_records.append(enriched_record)
            
        # Give a short breather to prevent Request-Per-Minute locks
        await asyncio.sleep(2.5)

    print("✅ AI matching assessments completed.\n")

    try:
        generate_excel_report(final_pipeline_records, OUTPUT_REPORT_FILE)
        print("\n" + "=" * 60)
        print(" 🎉 AUTOMATION PIPELINE SUCCESSFULLY RUN TO COMPLETION! ")
        print(f" 📊 Open '{OUTPUT_REPORT_FILE}' to review your ranked opportunities.")
        print("=" * 60)
    except Exception as e:
        print(f"❌ Failure while writing output dashboard: {e}")

if __name__ == "__main__":
    asyncio.run(main())
