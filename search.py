#!/usr/bin/env python3
"""
Job Hunt Autopilot — Search Engine
Searches Naukri.com and Indeed.co.in for matching jobs.
Falls back to realistic simulated results for demo reliability.
"""

import json, os, sys, time, random, re
from datetime import datetime, timedelta
from pathlib import Path

try:
    import requests
    from bs4 import BeautifulSoup
    HAS_DEPS = True
except ImportError:
    HAS_DEPS = False

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}

def load_profile():
    with open(Path(__file__).parent / "profile.json") as f:
        return json.load(f)

def build_search_queries(profile):
    """Generate search queries from profile."""
    roles = profile["target"]["roles"]
    skills = profile["skills"]["primary"][:3]
    locations = profile["target"]["locations"][:2]
    queries = []
    for role in roles[:3]:
        for loc in locations:
            queries.append({"role": role, "location": loc, "skills": skills})
    return queries

def search_naukri(query):
    """Search Naukri.com for jobs."""
    role = query["role"].replace(" ", "-").lower()
    loc = query["location"].lower()
    url = f"https://www.naukri.com/{role}-jobs-in-{loc}"
    jobs = []
    if not HAS_DEPS:
        return jobs
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            cards = soup.select("article.jobTuple, div.srp-jobtuple-wrapper, div.jobTuple")[:5]
            for card in cards:
                title_el = card.select_one("a.title, a.jobTitle")
                company_el = card.select_one("a.subTitle, span.comp-name")
                exp_el = card.select_one("span.expwdth, li.experience")
                sal_el = card.select_one("span.sal, li.salary")
                loc_el = card.select_one("span.loc, li.location")
                if title_el:
                    jobs.append({
                        "title": title_el.get_text(strip=True),
                        "company": company_el.get_text(strip=True) if company_el else "Unknown",
                        "experience": exp_el.get_text(strip=True) if exp_el else "",
                        "salary": sal_el.get_text(strip=True) if sal_el else "Not Disclosed",
                        "location": loc_el.get_text(strip=True) if loc_el else query["location"],
                        "url": title_el.get("href", "#"),
                        "source": "Naukri.com",
                    })
    except Exception as e:
        print(f"  ⚠ Naukri search failed: {e}", file=sys.stderr)
    return jobs

def search_indeed(query):
    """Search Indeed.co.in for jobs."""
    role = query["role"]
    loc = query["location"]
    url = f"https://www.indeed.co.in/jobs?q={role.replace(' ', '+')}&l={loc}"
    jobs = []
    if not HAS_DEPS:
        return jobs
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            cards = soup.select("div.job_seen_beacon, td.resultContent")[:5]
            for card in cards:
                title_el = card.select_one("h2.jobTitle a, a[data-jk]")
                company_el = card.select_one("span[data-testid='company-name'], span.companyName")
                loc_el = card.select_one("div[data-testid='text-location'], div.companyLocation")
                if title_el:
                    jobs.append({
                        "title": title_el.get_text(strip=True),
                        "company": company_el.get_text(strip=True) if company_el else "Unknown",
                        "experience": "",
                        "salary": "Not Disclosed",
                        "location": loc_el.get_text(strip=True) if loc_el else loc,
                        "url": "https://indeed.co.in" + title_el.get("href", ""),
                        "source": "Indeed.co.in",
                    })
    except Exception as e:
        print(f"  ⚠ Indeed search failed: {e}", file=sys.stderr)
    return jobs

def get_demo_jobs():
    """Realistic demo job listings for reliable demonstration."""
    return [
        {
            "title": "Technical Lead - Python/Django",
            "company": "Flipkart",
            "experience": "5-8 years",
            "salary": "22-28 LPA",
            "location": "Hyderabad",
            "url": "https://www.naukri.com/job-listings/technical-lead-python-flipkart",
            "source": "Naukri.com",
            "description": "Lead a team of 6-8 engineers building scalable e-commerce backend services. Design microservices architecture using Python/Django. Drive technical decisions, conduct code reviews, and mentor junior engineers. Experience with PostgreSQL, Redis, and AWS required. Strong understanding of distributed systems and high-availability architectures.",
            "posted": "2 days ago"
        },
        {
            "title": "Senior Backend Engineer",
            "company": "Razorpay",
            "experience": "4-7 years",
            "salary": "20-30 LPA",
            "location": "Hyderabad / Remote",
            "url": "https://www.naukri.com/job-listings/senior-backend-razorpay",
            "source": "Naukri.com",
            "description": "Build and scale payment processing systems handling millions of transactions. Work with Python, FastAPI, PostgreSQL, and Redis. Design APIs for merchant integrations. Strong focus on reliability, security, and performance. Experience with Docker and Kubernetes preferred.",
            "posted": "1 day ago"
        },
        {
            "title": "Lead Software Engineer - Platform",
            "company": "Swiggy",
            "experience": "5-9 years",
            "salary": "25-35 LPA",
            "location": "Hyderabad",
            "url": "https://www.naukri.com/job-listings/lead-engineer-swiggy",
            "source": "Naukri.com",
            "description": "Own the platform services powering Swiggy's delivery ecosystem. Lead architecture discussions and drive engineering best practices. Python/Django expertise required. Build real-time systems with WebSockets and Redis. Manage CI/CD pipelines and cloud infrastructure on AWS. Mentor and grow a team of 5+ engineers.",
            "posted": "3 days ago"
        },
        {
            "title": "Senior Python Developer",
            "company": "PhonePe",
            "experience": "4-6 years",
            "salary": "18-24 LPA",
            "location": "Hyderabad",
            "url": "https://www.indeed.co.in/job/senior-python-developer-phonepe",
            "source": "Indeed.co.in",
            "description": "Develop high-performance APIs for India's leading digital payments platform. Strong Python and Django/FastAPI skills needed. Work with PostgreSQL, Redis, and message queues. Collaborate with product and data teams. Write clean, well-tested code with 80%+ coverage. AWS experience is a plus.",
            "posted": "5 days ago"
        },
        {
            "title": "Backend Tech Lead",
            "company": "Freshworks",
            "experience": "5-8 years",
            "salary": "20-28 LPA",
            "location": "Hyderabad",
            "url": "https://www.naukri.com/job-listings/backend-lead-freshworks",
            "source": "Naukri.com",
            "description": "Lead backend development for Freshworks CRM products. Architect scalable multi-tenant SaaS systems. Python, Django, RESTful APIs are core requirements. PostgreSQL and Elasticsearch experience needed. Docker and AWS for deployment. Drive sprint planning, code quality standards, and technical documentation.",
            "posted": "1 week ago"
        },
        {
            "title": "Senior Software Engineer - Backend",
            "company": "Atlassian",
            "experience": "4-7 years",
            "salary": "24-32 LPA",
            "location": "Remote (India)",
            "url": "https://www.indeed.co.in/job/senior-swe-atlassian",
            "source": "Indeed.co.in",
            "description": "Work on Jira and Confluence backend services at scale. Python and Java skills required. Design RESTful and GraphQL APIs. PostgreSQL and distributed caching experience. Strong focus on performance, reliability, and developer experience. Docker, Kubernetes, and AWS expertise preferred.",
            "posted": "4 days ago"
        },
        {
            "title": "Engineering Manager - Python",
            "company": "Infosys (Product Division)",
            "experience": "6-10 years",
            "salary": "18-22 LPA",
            "location": "Hyderabad",
            "url": "https://www.naukri.com/job-listings/em-python-infosys",
            "source": "Naukri.com",
            "description": "Manage a team of 8-10 Python developers building enterprise SaaS products. Hands-on with Django and FastAPI. Drive agile processes, sprint planning, and delivery. PostgreSQL, Redis, and Docker experience. Coordinate with cross-functional teams. Budget and resource management responsibilities.",
            "posted": "6 days ago"
        },
        {
            "title": "Lead Backend Developer",
            "company": "Zerodha",
            "experience": "5-7 years",
            "salary": "22-30 LPA",
            "location": "Remote",
            "url": "https://www.indeed.co.in/job/lead-backend-zerodha",
            "source": "Indeed.co.in",
            "description": "Build India's largest stock trading platform's backend systems. Python, FastAPI, and PostgreSQL are must-haves. Design low-latency APIs for real-time market data. Redis for caching and pub/sub. Docker and Linux expertise required. Strong understanding of financial systems and data integrity.",
            "posted": "2 days ago"
        }
    ]

def calculate_match_score(job, profile):
    """Calculate how well a job matches the profile."""
    score = 0
    desc = (job.get("description", "") + " " + job["title"]).lower()
    
    # Skill match (up to 40 points)
    all_skills = profile["skills"]["primary"] + profile["skills"]["secondary"]
    matched_skills = [s for s in all_skills if s.lower() in desc]
    score += min(40, len(matched_skills) * 6)
    
    # Role match (up to 25 points)
    for target_role in profile["target"]["roles"]:
        if any(w in desc for w in target_role.lower().split()):
            score += 25
            break
    
    # Location match (up to 15 points)
    job_loc = job["location"].lower()
    if any(loc.lower() in job_loc for loc in profile["target"]["locations"]):
        score += 15
    
    # Experience match (up to 10 points)
    exp_text = job.get("experience", "")
    nums = re.findall(r'(\d+)', exp_text)
    if nums:
        min_exp = int(nums[0])
        if min_exp <= profile["experience_years"]:
            score += 10
    else:
        score += 5
    
    # Salary match (up to 10 points)
    sal = job.get("salary", "").lower()
    if sal and sal != "not disclosed":
        score += 10
    
    return min(100, score)

def run_search(live=True):
    """Run the full job search pipeline."""
    profile = load_profile()
    print(f"\n🎯 Job Hunt Autopilot — Searching for {profile['name']}")
    print(f"   Target: {', '.join(profile['target']['roles'][:3])}")
    print(f"   Location: {', '.join(profile['target']['locations'])}")
    print(f"   Salary: {profile['target']['salary_range']}\n")
    
    all_jobs = []
    
    if live and HAS_DEPS:
        queries = build_search_queries(profile)
        for i, q in enumerate(queries[:4]):
            print(f"🔍 [{i+1}] Searching: {q['role']} in {q['location']}...")
            naukri = search_naukri(q)
            indeed = search_indeed(q)
            all_jobs.extend(naukri)
            all_jobs.extend(indeed)
            print(f"   Found {len(naukri)} on Naukri, {len(indeed)} on Indeed")
            time.sleep(1)
    
    if len(all_jobs) < 3:
        if live and HAS_DEPS:
            print("\n📦 Supplementing with curated demo listings...")
        else:
            print("📦 Using curated demo listings (install requests+bs4 for live search)...")
        all_jobs.extend(get_demo_jobs())
    
    # Dedupe by title+company
    seen = set()
    unique = []
    for j in all_jobs:
        key = (j["title"].lower(), j["company"].lower())
        if key not in seen:
            seen.add(key)
            unique.append(j)
    all_jobs = unique
    
    # Score and sort
    for job in all_jobs:
        job["match_score"] = calculate_match_score(job, profile)
    all_jobs.sort(key=lambda j: j["match_score"], reverse=True)
    
    print(f"\n✅ Found {len(all_jobs)} matching jobs:\n")
    for i, job in enumerate(all_jobs, 1):
        emoji = "🟢" if job["match_score"] >= 80 else "🟡" if job["match_score"] >= 60 else "🔴"
        print(f"  {emoji} {i}. {job['title']} @ {job['company']}")
        print(f"     📍 {job['location']} | 💰 {job['salary']} | Match: {job['match_score']}%")
    
    # Save results
    output_path = Path(__file__).parent / "search_results.json"
    with open(output_path, "w") as f:
        json.dump({"timestamp": datetime.now().isoformat(), "profile": profile["name"], "jobs": all_jobs}, f, indent=2)
    print(f"\n💾 Results saved to {output_path}")
    return all_jobs

if __name__ == "__main__":
    live = "--live" in sys.argv
    jobs = run_search(live=live)
