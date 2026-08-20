import asyncio
import re
from urllib.parse import urljoin, urlparse
from playwright.async_api import async_playwright
from excel_reader import load_and_clean_companies

# Common relative paths for career sites to check instantly
GUESS_PATHS = ["/careers", "/jobs", "/careers/", "/jobs/", "/join-us", "/work-with-us", "/openings"]
CAREER_LINK_KEYWORDS = ["career", "job", "join", "work", "opening", "position", "vacancy", "hire", "recruitment", "current"]

async def find_career_url(page, homepage_url: str) -> str:
    """Discovers the deep career page URL using direct guessing or homepage DOM mapping."""
    # Ensure URL ends without trailing slash for clean appending
    base_url = homepage_url.rstrip("/")
    
    # --- LAYER 1: Fast Direct Path Guessing ---
    for path in GUESS_PATHS:
        try:
            test_url = f"{base_url}{path}"
            # Check if this exact path exists without getting stuck
            response = await page.goto(test_url, timeout=6000, wait_until="domcontentloaded")
            if response and response.status < 400:
                # If page is valid and text mentions hiring, we found gold
                page_text = await page.locator("body").inner_text()
                if any(k in page_text.lower() for k in ["job", "career", "opening", "engineer"]):
                    return test_url
        except Exception:
            continue

    # --- LAYER 2: Fallback to Homepage DOM Scanning ---
    try:
        await page.goto(homepage_url, timeout=15000, wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)
        
        links = await page.locator("a").all()
        for link in links:
            try:
                href = await link.get_attribute("href")
                text = await link.inner_text()
                if not href: 
                    continue
                
                combined_text = f"{href.lower()} {text.lower()}"
                if any(keyword in combined_text for keyword in CAREER_LINK_KEYWORDS):
                    absolute_url = urljoin(homepage_url, href)
                    
                    # Intercept third-party tracking portals (Workday, Greenhouse, Lever, etc.)
                    if any(board in absolute_url.lower() for board in ["greenhouse.io", "lever.co", "workday", "smartrecruiters"]):
                        return absolute_url
                    if urlparse(absolute_url).netloc == urlparse(homepage_url).netloc:
                        return absolute_url
            except Exception:
                continue
        return homepage_url
    except Exception:
        return homepage_url

async def scrape_career_content(page, url: str) -> str:
    """Navigates to the targeted deep career URL and pulls clean structural text elements."""
    popup_noise_terms = ["cookie", "privacy policy", "accept all", "manage cookies", "we use cookies", "agree"]
    try:
        await page.goto(url, timeout=25000, wait_until="domcontentloaded")
        
        # Give the page ample breathing room to settle dynamic rendering layouts
        await page.wait_for_timeout(4500) 
        
        body_text = await page.locator("body").inner_text()
        lines = body_text.split("\n")
        
        cleaned_lines = []
        for line in lines:
            line_lower = line.lower()
            if any(term in line_lower for term in popup_noise_terms) and len(line) < 150:
                continue
            cleaned_lines.append(line)
            
        final_text = " ".join(cleaned_lines)
        return re.sub(r'\s+', ' ', final_text).strip()
    except Exception as e:
        return f"ERROR: Could not scrape page text. Details: {str(e)}"

async def process_single_company(browser, company: dict) -> dict:
    """Worker task operating inside an isolated sandboxed context browser tab."""
    name = company["company_name"]
    homepage = company["company_website"]
    row_num = company["row_index"]
    
    if not homepage or homepage == "https://nan" or "linkedin.com" in homepage:
        return None
        
    print(f"⏳ [Excel Row {row_num}] Worker deployed for: {name}")
    
    context = await browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        viewport={"width": 1280, "height": 800}
    )
    page = await context.new_page()
    
    try:
        target_url = await find_career_url(page, homepage)
        
        # Log if we successfully bypassed the simple homepage layer
        if target_url != homepage:
            print(f"   🎯 [Excel Row {row_num}] Targeted Deep Careers URL: {target_url}")
            
        raw_text = await scrape_career_content(page, target_url)
        print(f"✅ [Excel Row {row_num}] Extracted text structural stream for: {name}")
        
        return {
            "company_name": name,
            "careers_url": target_url,
            "linkedin_url": company["linkedin_url"],
            "raw_text_content": raw_text[:25000],
            "row_index": row_num
        }
    finally:
        await context.close()

async def run_crawler_pipeline(companies_list: list, batch_size: int = 5) -> list[dict]:
    """Runs high-speed browser automation batches utilizing localized GPU rendering flags."""
    scraped_data = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--use-gl=desktop",
                "--enable-gpu-rasterization",
                "--enable-zero-copy",
                "--ignore-gpu-blocklist"
            ]
        )
        
        for i in range(0, len(companies_list), batch_size):
            current_batch = companies_list[i:i + batch_size]
            row_start = current_batch[0]['row_index']
            row_end = current_batch[-1]['row_index']
            print(f"\n🚀 Launching parallel batch stream: Excel rows {row_start} to {row_end}...")
            
            tasks = [process_single_company(browser, comp) for comp in current_batch]
            batch_results = await asyncio.gather(*tasks)
            scraped_data.extend([res for res in batch_results if res is not None])
            
        await browser.close()
    return scraped_data
