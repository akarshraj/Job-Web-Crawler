import os
import json
from pypdf import PdfReader
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

# 1. Fixed Schema: Provide clean descriptions telling the AI what to look for
class ResumeProfile(BaseModel):
    candidate_name: str = Field(description="Full name of the candidate found in the resume")
    experience_years: float = Field(description="Total years of professional software engineering experience as a decimal or integer")
    seniority_level: str = Field(description="Seniority tier based on experience, e.g., Senior, Mid, Junior")
    target_job_titles: list[str] = Field(description="List of 3-5 standardized target job roles matching their technical stack")
    core_skills: list[str] = Field(description="Top technical skills, backend languages, and frontend frameworks extracted")
    preferred_domains: list[str] = Field(description="Industry domains they have worked in, e.g., Fintech, Healthcare")

def extract_text_from_pdf(pdf_path: str) -> str:
    """Reads a local PDF file and extracts all raw text."""
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"Resume file not found at: {pdf_path}")
        
    reader = PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text

def parse_resume_with_gemini(resume_text: str) -> str:
    """Sends the resume text to Gemini to extract structured JSON data."""
    
    # FIX: Retrieve the real API key value from your system's environment variables
    # Alternatively, replace os.environ.get(...) with your actual "AIzaSy..." string if you prefer not using env variables.
    api_key_value = os.environ.get("GEMINI_API_KEY")
    
    if not api_key_value:
        raise ValueError("Missing API Key! Please set the GEMINI_API_KEY environment variable or paste your key string directly in the code.")

    client = genai.Client(api_key=api_key_value)
    
    prompt = f"""
    You are an expert technical recruiter. Analyze the following resume text and 
    extract the profile matching the requested schema. Ensure the target job titles
    are highly relevant roles they should apply for.
    
    Resume Text:
    {resume_text}
    """
    
    response = client.models.generate_content(
        model='gemini-3.6-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ResumeProfile,
            temperature=0.1
        ),
    )
    return response.text

if __name__ == "__main__":
    # Ensure this matches the exact filename of the PDF in your folder
    RESUME_PATH = "Akarsh_Raj_Resume.pdf" 
    OUTPUT_JSON_PATH = "parsed_profile.json"
    
    print("⏳ Step 1: Extracting text from PDF...")
    try:
        raw_text = extract_text_from_pdf(RESUME_PATH)
        
        print("⏳ Step 1: Processing profile with Gemini AI...")
        json_profile_str = parse_resume_with_gemini(raw_text)
        
        profile_data = json.loads(json_profile_str)
        with open(OUTPUT_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(profile_data, f, indent=4)
            
        print(f"\n✅ STEP 1 SUCCESSFUL! Profile saved to '{OUTPUT_JSON_PATH}'")
        print(json.dumps(profile_data, indent=4))
        
    except Exception as e:
        print(f"\n❌ An error occurred: {e}")
