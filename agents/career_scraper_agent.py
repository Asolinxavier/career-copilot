import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from openai import OpenAI
import os
import json
from dotenv import load_dotenv
import re

load_dotenv()

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)
MODEL = "llama-3.1-8b-instant"

# ── Target company career pages ─────────────────────────────
# Add any company career page URL here
CAREER_PAGES = [
    {"company": "Freshworks", "url": "https://careers.freshworks.com/jobs",     "type": "static"},
    {"company": "Unstop",     "url": "https://unstop.com/jobs",                 "type": "static"},
    {"company": "Thoughtworks", "url": "https://www.thoughtworks.com/careers/jobs", "type": "static"},
    {"company": "Chargebee",    "url": "https://www.chargebee.com/careers/",        "type": "static"},
    {"company": "Browserstack", "url": "https://www.browserstack.com/careers",      "type": "static"},
    {"company": "Postman",      "url": "https://www.postman.com/company/careers/",  "type": "static"},
    {"company": "Clevertap",    "url": "https://clevertap.com/careers/",            "type": "static"},
    {"company": "Sharechat",    "url": "https://sharechat.com/careers",             "type": "static"},
    {"company": "Darwinbox",    "url": "https://darwinbox.com/careers",             "type": "static"},
    {"company": "Setu",         "url": "https://setu.co/careers",                   "type": "static"},
]

def scrape_job_details(url: str) -> dict:
    details = {"salary": "", "description": "", "location": ""}
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        res  = requests.get(url, headers=headers, timeout=8)
        soup = BeautifulSoup(res.text, "html.parser")

        # Remove buttons and nav elements before extracting text
        for tag in soup.find_all(["button", "nav", "header", "footer", "script", "style"]):
            tag.decompose()

        # Salary
        for pattern in ["salary", "ctc", "compensation", "pay", "lpa", "lakh"]:
            tag = soup.find(class_=lambda c: c and pattern in str(c).lower())
            if tag:
                details["salary"] = tag.get_text(strip=True)[:80]
                break

        # Location
        for pattern in ["location", "city", "office"]:
            tag = soup.find(class_=lambda c: c and pattern in str(c).lower())
            if tag:
                details["location"] = tag.get_text(strip=True)[:100]
                break

        # Description — look for substantial text blocks
        for pattern in ["description", "responsibilities", "about-role", "job-detail", "content"]:
            tag = soup.find(class_=lambda c: c and pattern in str(c).lower())
            if tag:
                text = tag.get_text(strip=True)
                if len(text) > 100:   # only use if substantial
                    details["description"] = text[:500]
                    break

    except Exception as e:
        print(f"[scraper] Detail fetch failed: {e}")

    return details

COMPANY_SELECTORS = {
    "Freshworks": {
        "card":     lambda soup: soup.find_all("li", class_=lambda c: c and "opening" in str(c).lower()) or
                                 soup.find_all("div", attrs={"data-hook": "job-item"}),
        "title":    ["h4", "h3", "h2", ".job-title"],
        "location": [".job-location", ".location", "[data-hook='job-location']"],
        "salary":   [],   # Freshworks doesn't publish salary
    },
    "Meesho": {
        "card":     lambda soup: soup.find_all("div", class_=lambda c: c and "JobCard" in str(c)),
        "title":    ["h3", "h2", ".job-title"],
        "location": [".location", ".city"],
        "salary":   [".salary", ".compensation"],
    },
}

# ── Static page scraper (BeautifulSoup) ─────────────────────
def scrape_static(url: str, company: str) -> list[dict]:
    jobs = []
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }
        res  = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(res.text, "html.parser")

        # Try company-specific selectors first
        selectors = COMPANY_SELECTORS.get(company, {})
        if selectors:
            card_fn   = selectors.get("card")
            job_cards = card_fn(soup) if card_fn else []
        else:
            job_cards = []

        # Fall back to generic selectors
        if not job_cards:
            job_cards = (
                soup.find_all("li",  class_=lambda c: c and any(k in str(c).lower() for k in ["job", "position", "opening", "role"])) or
                soup.find_all("div", class_=lambda c: c and any(k in str(c).lower() for k in ["job", "position", "opening", "role"])) or
                soup.find_all("tr",  class_=lambda c: c and "job" in str(c).lower())
            )

        for card in job_cards[:10]:
            # Title
            title_tag = card.find("h2") or card.find("h3") or card.find("h4") or card.find("a")
            title     = title_tag.get_text(strip=True) if title_tag else ""

            # Link
            link_tag = card.find("a", href=True)
            link     = link_tag["href"] if link_tag else url
            if link.startswith("/"):
                from urllib.parse import urlparse
                base = urlparse(url)
                link = f"{base.scheme}://{base.netloc}{link}"

            # Location
            location_tag = (
                card.find(class_=lambda c: c and "location" in str(c).lower()) or
                card.find(class_=lambda c: c and "city" in str(c).lower()) or
                card.find("span", class_=lambda c: c and "loc" in str(c).lower())
            )
            location = location_tag.get_text(strip=True) if location_tag else ""

            # Salary
            salary_tag = card.find(class_=lambda c: c and any(k in str(c).lower() for k in ["salary", "pay", "compensation", "ctc"]))
            salary     = salary_tag.get_text(strip=True) if salary_tag else ""

            # Description — fetch job detail page only if no description in card
            desc = ""
            if title and len(title) > 3:
                if link.startswith("http") and link != url:
                    details  = scrape_job_details(link)
                    location = location or details.get("location", "")
                    salary   = salary   or details.get("salary",   "")
                    desc     = details.get("description", "")

                    # Filter out button text from description
                    junk = ["i'm interested", "apply now", "save job", "share", "login"]
                    if desc and any(j in desc.lower() for j in junk):
                        desc = ""
                # ❌ Skip non-job cards
                JUNK_TITLES = [
                    "show more", "load more", "see more", "view more",
                    "apply now", "i'm interested", "save job", "sign in",
                    "login", "register", "next", "previous", "filter"
                ]

                if not title or len(title) < 4:
                    continue
                if any(junk in title.lower() for junk in JUNK_TITLES):
                    continue

                # ❌ Skip invalid URLs
                if not link.startswith("http"):
                    continue
                # Skip filter labels and UI elements
                INVALID_TITLES = [
                    "function", "country", "location", "department", "filter",
                    "category", "team", "level", "type", "sort", "search",
                    "all jobs", "view all", "load more", "show more"
                ]

                if title.lower() in INVALID_TITLES:
                    continue

                if len(title) < 6:  # too short to be a real job title
                    continue

                if len(title) > 120:  # too long — probably grabbed a paragraph
                    continue

                jobs.append({
                    "company":     company,
                    "title":       title,
                    "location":    location if location else "India",
                    "salary":      salary   if salary and salary != "0" else "Not listed",
                    "description": desc[:400] if desc else "",
                    "url":         link,
                    "source":      "career_page"
                })

    except Exception as e:
        print(f"[scraper] Failed {company}: {e}")

    return jobs


# ── JS-rendered page scraper (Playwright) ───────────────────
def scrape_js(url: str, company: str) -> list[dict]:
    jobs = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page    = browser.new_page()
            page.goto(url, timeout=20000)
            page.wait_for_timeout(3000)  # wait for JS to render

            html  = page.content()
            browser.close()

        soup      = BeautifulSoup(html, "html.parser")
        job_cards = (
            soup.find_all("div", class_=lambda c: c and "job" in str(c).lower()) or
            soup.find_all("li",  class_=lambda c: c and "position" in str(c).lower())
        )

        for card in job_cards[:15]:
            title_tag = card.find("h2") or card.find("h3") or card.find("a")
            title     = title_tag.get_text(strip=True) if title_tag else ""
            link_tag  = card.find("a", href=True)
            link      = link_tag["href"] if link_tag else url

            if link.startswith("/"):
                from urllib.parse import urlparse
                base = urlparse(url)
                link = f"{base.scheme}://{base.netloc}{link}"

            if title and len(title) > 3:
                jobs.append({
                    "company":  company,
                    "title":    title,
                    "location": "See listing",
                    "url":      link,
                    "source":   "career_page"
                })

    except Exception as e:
        print(f"[scraper] JS render failed {company}: {e}")

    return jobs


# ── AI Matcher ───────────────────────────────────────────────
def match_jobs_to_profile(jobs: list[dict], candidate_profile: dict) -> str:
    if not jobs:
        return "_No jobs scraped from career pages._"

    # ── Tech filter — must go BEFORE building jobs_text ──
    TECH_KEYWORDS = [
        "engineer", "developer", "architect", "devops", "backend",
        "frontend", "fullstack", "full stack", "full-stack", "software",
        "python", "java", "data scientist", "ml ", "machine learning",
        "cloud", "sre", "platform", "infrastructure", "mobile",
        "android", "ios", "react", "node", "django", "flask",
        "api", "microservice", "kubernetes", "docker", "tech lead",
        "engineering manager", "product engineer", "staff engineer",
        "data engineer", "ai engineer", "llm", "golang", "scala"
    ]
    NON_TECH_KEYWORDS = [
        "sales", "marketing", "hr ", "human resource", "accountant",
        "finance", "legal", "copywriter", "content writer", "social media",
        "data entry", "virtual assistant", "support specialist",
        "customer", "operations", "labeling", "video editor",
        "business development", "account executive", "account manager",
        "inside sales", "product manager", "program manager"
    ]

    tech_jobs = [
        j for j in jobs
        if any(kw in j["title"].lower() for kw in TECH_KEYWORDS)
        and not any(kw in j["title"].lower() for kw in NON_TECH_KEYWORDS)
    ]

    print(f"[matcher] Tech jobs after filter: {len(tech_jobs)} / {len(jobs)}")
    print(f"[matcher] Titles: {[j['title'] for j in tech_jobs]}")

    if not tech_jobs:
        return "_No relevant tech jobs found right now. Try again later._"

    jobs = tech_jobs  # ← use filtered list from here on

    skills    = ", ".join(candidate_profile.get("skills", []))
    job_title = candidate_profile.get("current_role", "")
    exp       = candidate_profile.get("experience", "")

    jobs_text = "\n".join([          # ← this line stays as is
        f"INDEX {i} | {j['title']} | {j['company']} | {j.get('location','N/A')}"
        for i, j in enumerate(jobs)
    ])

    prompt = f"""
            Candidate Skills: {skills}
            Current Role: {job_title}
            Experience: {exp}

            Available Jobs (use exact INDEX numbers):
            {jobs_text}

            STRICT RULES:
            - ONLY recommend software engineering, backend, fullstack, devops, or data engineering roles
            - REJECT: customer service, operations, writing, data labeling, sales, marketing, HR
            - REJECT: jobs restricted to USA only, Americas only, Europe only
            - PREFER: India, Worldwide, Remote (open to all) locations
            - match_reason must mention specific matching skills e.g. "Python + Docker match their microservices stack"
            - If a job doesn't clearly match the candidate's technical skills, give it score below 50
            - Return TOP 5 only if score >= 60, otherwise return fewer

            Return ONLY JSON array:
            [
            {{
                "rank": 1,
                "index": 0,
                "match_reason": "specific technical skill match",
                "match_score": 85
            }}
            ]
            """
    try:
        res     = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
        )
        raw     = res.choices[0].message.content.strip()
        raw     = raw.replace("```json", "").replace("```", "").strip()
        start   = raw.find("[")
        end     = raw.rfind("]") + 1
        ranked  = json.loads(raw[start:end])
        # Deduplicate by URL
        seen_urls = set()
        deduped   = []
        for r in ranked:
            idx = r.get("index", 0)
            if idx >= len(jobs):
                continue
            url = jobs[idx].get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                deduped.append(r)

        # Build markdown
        md  = "### 🏢 Jobs From Company Career Pages\n\n"
        md += "_Scraped directly · Matched by AI · Showing real JD details_\n\n"

        for rank_num, r in enumerate(deduped, 1):
            job   = jobs[r["index"]]
            score = r.get("match_score", "N/A")
            badge = "🟢" if isinstance(score, int) and score >= 75 else \
                    "🟡" if isinstance(score, int) and score >= 50 else "🔴"

            md += f"**{rank_num}. {job['title']}**  {badge} {score}% match\n\n"
            md += f"| Field | Details |\n|---|---|\n"
            md += f"| 🏢 Company | {job['company']} |\n"
            md += f"| 📍 Location | {job.get('location', 'N/A')} |\n"
            md += f"| 💰 Salary | {job.get('salary', 'Not listed')} |\n"
            md += f"| ✅ Why you fit | {r['match_reason']} |\n\n"

            desc = job.get("description", "")
            if desc and len(desc) > 50:
                md += f"**Job Summary:**\n_{desc[:300]}..._\n\n"

            md += f"[🔗 View Full JD & Apply]({job['url']})\n\n---\n\n"
        return md
    
    except Exception as e:
        print(f"[scraper] AI matching failed: {e}")
        # Fallback — show all with details
        md = "### 🏢 Scraped Jobs\n\n"
        TECH_KEYWORDS = [
            "engineer", "developer", "architect", "devops", "backend",
            "frontend", "fullstack", "full stack", "full-stack", "software",
            "python", "java", "data scientist", "ml ", "machine learning",
            "cloud", "sre", "platform", "infrastructure", "security engineer",
            "mobile", "android", "ios", "react", "node", "django", "flask",
            "api", "microservice", "kubernetes", "docker", "golang", "rust",
            "scala", "spark", "data engineer", "ai engineer", "llm", "tech lead",
            "engineering manager", "product engineer", "staff engineer"
        ]

        NON_TECH_KEYWORDS = [
            "sales", "marketing", "hr ", "human resource", "accountant",
            "finance", "legal", "copywriter", "content writer", "social media",
            "data entry", "virtual assistant", "support specialist", "customer",
            "operations", "labeling", "video editor", "designer", "recruiter",
            "business development", "account executive", "account manager"
        ]

        tech_jobs = [
            j for j in jobs
            if any(kw in j["title"].lower() for kw in TECH_KEYWORDS)
            and not any(kw in j["title"].lower() for kw in NON_TECH_KEYWORDS)
        ]

        print(f"[matcher] Tech jobs after filter: {len(tech_jobs)} / {len(jobs)}")
        print(f"[matcher] Titles: {[j['title'] for j in tech_jobs]}")

        if not tech_jobs:
            return "_No relevant tech jobs found right now. Try again later._"

        jobs = tech_jobs
        for job in jobs[:8]:
            md += f"**{job['title']}** — {job['company']}\n\n"
            md += f"| 📍 Location | 💰 Salary |\n"
            md += f"|---|---|\n"
            md += f"| {job.get('location','N/A')} | {job.get('salary','Not listed')} |\n\n"
            desc = job.get("description", "")
            if desc:
                md += f"_{desc[:200]}_\n\n"
            md += f"[Apply]({job['url']})\n\n---\n\n"
        return md


def scrape_and_match(candidate_profile: dict) -> str:
    print("[scraper] Starting career page scraping...")
    all_jobs = []

    for page in CAREER_PAGES:
        print(f"[scraper] Scraping {page['company']}...")
        if page["type"] == "js":
            jobs = scrape_js(page["url"], page["company"])
        else:
            jobs = scrape_static(page["url"], page["company"])
        print(f"[scraper] Found {len(jobs)} jobs at {page['company']}")
        all_jobs.extend(jobs)

    print(f"[scraper] Total scraped: {len(all_jobs)}")

    # Always enrich with JSearch regardless of scrape count
    print("[scraper] Enriching with LinkedIn/Indeed jobs...")
    all_jobs.extend(fetch_jsearch_jobs(candidate_profile))

    print(f"[scraper] Total combined jobs: {len(all_jobs)}")
    return match_jobs_to_profile(all_jobs, candidate_profile)



def strip_html(text: str) -> str:
    """Remove HTML tags and clean up whitespace."""
    text = re.sub(r'<[^>]+>', ' ', text)       # remove HTML tags
    text = re.sub(r'&nbsp;', ' ', text)         # decode &nbsp;
    text = re.sub(r'&amp;', '&', text)          # decode &amp;
    text = re.sub(r'&lt;', '<', text)           # decode &lt;
    text = re.sub(r'&gt;', '>', text)           # decode &gt;
    text = re.sub(r'\s+', ' ', text)            # collapse whitespace
    return text.strip()

def fetch_jsearch_jobs(candidate_profile: dict) -> list[dict]:
    """Fetch remote tech jobs from Remotive — free, no API key needed."""
    try:
        skills    = candidate_profile.get("skills", [])[:2]
        job_title = candidate_profile.get("current_role", "software engineer")

        all_jobs = []
        seen_companies = {}   # track jobs per company
        seen_titles    = set()
        # Search multiple terms to get more results
        search_terms = [
            job_title,
            "backend engineer",
            "python developer", 
            "software engineer india",
            "full stack developer",
        ] + skills[:2]

        for term in search_terms[:5]:  # ← increased from 2 to 5
            res = requests.get(
                "https://remotive.com/api/remote-jobs",
                params={"search": term, "limit": 30},
                timeout=10
            )
        
            jobs = res.json().get("jobs", [])
            print(f"[scraper] Remotive '{term}': {len(jobs)} jobs")

            ALLOWED_CATEGORIES = [
                "software development",
                "data and analytics",
                "quality assurance",
                "devops / sysadmin",
                "artificial intelligence",
                "mobile"
            ]

            BLOCKED_TITLES = [
                "sales", "marketing", "hr ", "video editor", "copywriter",
                "writer", "assistant", "analyst canada", "analyst united",
                "data labeling", "data rater", "office assistant"
            ]

            for j in jobs:
                category = j.get("category", "").lower()
                title    = j.get("title", "").lower()

                # Block by category
                if not any(ac in category for ac in ALLOWED_CATEGORIES):
                    continue

                # Block by title keywords
                if any(kw in title for kw in BLOCKED_TITLES):
                    continue

                # Block Brazil/location restricted
                location = j.get("candidate_required_location") or "Worldwide"
                skip_locations = [
                    "brazil", "são paulo", "belo horizonte", "florianópolis",
                    "campinas", "porto alegre", "usa only", "us only",
                    "americas only", "europe only", "canada only",
                    "usa, canada", "usa timezones", "germany", "israel"
                ]
                if any(loc in location.lower() for loc in skip_locations):
                    continue

                # Max 2 per company
                company = j.get("company_name", "N/A")
                if seen_companies.get(company, 0) >= 2:
                    continue

                # Deduplicate
                if title in seen_titles:
                    continue

                seen_titles.add(title)
                seen_companies[company] = seen_companies.get(company, 0) + 1

                clean_desc = strip_html(j.get("description", ""))[:400]
                all_jobs.append({
                    "company":     company,
                    "title":       j.get("title", ""),
                    "location":    location,
                    "salary":      j.get("salary") or "Not listed",
                    "description": clean_desc,
                    "url":         j.get("url", ""),
                    "source":      "Remotive (Remote)"
                })

                print(f"[scraper] Remotive filtered: {len(all_jobs)} jobs")
                return all_jobs

    except Exception as e:
        print(f"[scraper] Remotive failed: {e}")
        return []