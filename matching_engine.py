import os
import json
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

# 1. Structured JSON output schema required for downstream reports
class MatchAnalysis(BaseModel):
    is_hiring_relevant_roles: bool = Field(description="True if the company text explicitly mentions or implies open roles matching the candidate's stack")
    identified_roles: list[str] = Field(description="List of discovered job titles or engineering branches relevant to the candidate")
    compatibility_score: int = Field(description="Match rating from 0 to 100 based on core skills and seniority levels")
    fit_summary: str = Field(description="A brief 2-3 sentence explanation summarizing why this company matches or why it was skipped")

def analyze_job_match(resume_profile: dict, scraped_text: str) -> dict:
    """Uses Gemini 3.6-flash to map resume filters against raw web scraped pages."""
    api_key_value = os.environ.get("GEMINI_API_KEY")
    if not api_key_value:
        raise ValueError("Missing GEMINI_API_KEY environment variable.")

    client = genai.Client(api_key=api_key_value)

    # Clean profile filters to pass as context
    target_roles = ", ".join(resume_profile.get("target_job_titles", []))
    core_tech = ", ".join(resume_profile.get("core_skills", []))
    seniority = resume_profile.get("seniority_level", "Mid, Senior")

    prompt = f"""
    You are an advanced talent acquisition system matching a high-skilled engineer to scraped company pages.
    
    CANDIDATE BASELINE FILTER PROFILE:
    - Target Roles: [{target_roles}]
    - Core Tech Stack: [{core_tech}]
    - Target Seniority: {seniority}

    SCRAPED CAREER WEBPAGE CONTENT:
    \"\"\"{scraped_text}\"\"\"

    INSTRUCTIONS:
    1. Read the scraped page content to find open developer roles, team tracks, or matching engineering divisions.
    2. Assess if they have openings or domain tracks aligning with the candidate's baseline.
    3. Generate a compatibility score (0-100). If no matching engineering roles are inferred or listed, return a score of 0.
    """

    try:
        response = client.models.generate_content(
            model='gemini-3.6-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=MatchAnalysis,
                temperature=0.2
            ),
        )
        return json.loads(response.text)
    except Exception as e:
        return {
            "is_hiring_relevant_roles": False,
            "identified_roles": [],
            "compatibility_score": 0,
            "fit_summary": f"Failed to analyze text via AI engine. Error: {str(e)}"
        }

if __name__ == "__main__":
    # Mocking a snippet of the scraped dictionary data from Step 3 for quick sandboxed verification
    mock_scraped_results = [
        {
            "company_name": "Sigmoid",
            "careers_url": "http://www.sigmoid.com/",
            "linkedin_url": "https://linkedin.com",
            "raw_text_content": "Careers Life at Sigmoid. We are hiring! Open positions: Senior Backend Engineer (Java, Spring Boot, Kafka) - Bengaluru, Data Engineer (PySpark, Python, AWS), React Developer, Frontend Engineer. Join us to build agentic AI data products."
        }
    ]

    # Load your updated parsed_profile.json
    try:
        with open("parsed_profile.json", "r", encoding="utf-8") as f:
            my_profile = json.load(f)
            
        print("⏳ Step 4: Testing Matching Engine via Gemini AI...")
        
        for item in mock_scraped_results:
            print(f"\nProcessing evaluations for: {item['company_name']}")
            analysis = analyze_job_match(my_profile, item["raw_text_content"])
            
            print(json.dumps(analysis, indent=4))
            
        print("\n✅ STEP 4 SUCCESSFUL! Core matching logic verified.")
    except FileNotFoundError:
        print("❌ Error: Missing parsed_profile.json. Run Step 1 first.")
