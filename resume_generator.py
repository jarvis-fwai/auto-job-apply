#!/usr/bin/env python3
"""
Job Hunt Autopilot — Personalized Resume Generator
Tailors Raj's resume for each job description, emphasizing relevant skills.
"""

import json, re
from pathlib import Path
from datetime import datetime

def load_profile():
    with open(Path(__file__).parent / "profile.json") as f:
        return json.load(f)

def extract_keywords(description):
    """Extract important keywords from job description."""
    tech_keywords = {
        "python", "django", "fastapi", "flask", "postgresql", "postgres", "mysql",
        "redis", "docker", "kubernetes", "k8s", "aws", "azure", "gcp", "react",
        "javascript", "typescript", "graphql", "rest", "api", "microservices",
        "celery", "rabbitmq", "kafka", "elasticsearch", "jenkins", "ci/cd",
        "linux", "nginx", "terraform", "ansible", "git", "agile", "scrum",
        "websocket", "grpc", "mongodb", "dynamodb", "sqs", "lambda", "s3",
        "leadership", "mentoring", "architecture", "scalable", "distributed",
        "testing", "tdd", "security", "performance", "monitoring"
    }
    desc_lower = description.lower()
    found = [kw for kw in tech_keywords if kw in desc_lower]
    return found

def tailor_summary(profile, job, keywords):
    """Generate a tailored professional summary."""
    role_type = job["title"].lower()
    
    if "lead" in role_type or "manager" in role_type:
        leadership = "Experienced technical leader with a passion for building high-performing engineering teams. "
    else:
        leadership = ""
    
    # Pick top matching skills to highlight
    all_skills = profile["skills"]["primary"] + profile["skills"]["secondary"]
    matched = [s for s in all_skills if s.lower() in " ".join(keywords)]
    if len(matched) < 3:
        matched = profile["skills"]["primary"][:4]
    
    summary = (
        f"{leadership}Results-driven Software Engineer with {profile['experience_years']}+ years of experience "
        f"specializing in {', '.join(matched[:3])}{'  and ' + matched[3] if len(matched) > 3 else ''}. "
        f"Proven track record of architecting scalable systems and delivering high-impact solutions. "
    )
    
    if job["company"] != "Unknown":
        industry_hooks = {
            "flipkart": "Excited to drive e-commerce platform engineering at scale.",
            "razorpay": "Passionate about building reliable fintech infrastructure.",
            "swiggy": "Eager to optimize real-time delivery systems at massive scale.",
            "phonepe": "Driven to build secure, high-performance digital payment systems.",
            "freshworks": "Enthusiastic about architecting multi-tenant SaaS platforms.",
            "atlassian": "Committed to building developer tools that improve team productivity.",
            "infosys": "Ready to lead enterprise-grade product engineering teams.",
            "zerodha": "Passionate about building low-latency financial trading systems.",
        }
        hook = industry_hooks.get(job["company"].lower().split()[0], 
               f"Excited to contribute to {job['company']}'s engineering excellence.")
        summary += hook
    
    return summary

def tailor_experience(profile, keywords):
    """Reorder and emphasize experience bullets based on job keywords."""
    tailored_exp = []
    for exp in profile["experience"]:
        scored_highlights = []
        for h in exp["highlights"]:
            relevance = sum(1 for kw in keywords if kw in h.lower())
            scored_highlights.append((relevance, h))
        scored_highlights.sort(key=lambda x: x[0], reverse=True)
        tailored_exp.append({
            **exp,
            "highlights": [h for _, h in scored_highlights]
        })
    return tailored_exp

def generate_resume_html(profile, job, keywords):
    """Generate a tailored HTML resume."""
    summary = tailor_summary(profile, job, keywords)
    experience = tailor_experience(profile, keywords)
    
    matched_skills = [s for s in (profile["skills"]["primary"] + profile["skills"]["secondary"]) 
                      if s.lower() in " ".join(keywords)]
    other_skills = [s for s in (profile["skills"]["primary"] + profile["skills"]["secondary"]) 
                    if s not in matched_skills]
    ordered_skills = matched_skills + other_skills
    
    skills_html = "".join(
        f'<span class="skill {"highlight" if s in matched_skills else ""}">{s}</span>'
        for s in ordered_skills
    )
    tools_html = "".join(f'<span class="skill">{s}</span>' for s in profile["skills"]["tools"])
    
    exp_html = ""
    for exp in experience:
        bullets = "".join(f"<li>{h}</li>" for h in exp["highlights"])
        exp_html += f"""
        <div class="exp-block">
            <div class="exp-header">
                <strong>{exp['role']}</strong> — {exp['company']}
                <span class="exp-date">{exp['duration']}</span>
            </div>
            <ul>{bullets}</ul>
        </div>"""
    
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Resume — {profile['name']} — {job['company']}</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: 'Georgia', serif; color: #1a1a1a; max-width: 800px; margin: 40px auto; padding: 40px; line-height: 1.6; }}
  .header {{ text-align: center; border-bottom: 2px solid #2563eb; padding-bottom: 16px; margin-bottom: 24px; }}
  .header h1 {{ font-size: 28px; color: #1e293b; letter-spacing: 1px; }}
  .contact {{ font-size: 13px; color: #64748b; margin-top: 6px; }}
  .contact a {{ color: #2563eb; text-decoration: none; }}
  .section {{ margin-bottom: 22px; }}
  .section h2 {{ font-size: 14px; text-transform: uppercase; letter-spacing: 2px; color: #2563eb; border-bottom: 1px solid #e2e8f0; padding-bottom: 4px; margin-bottom: 10px; }}
  .summary {{ font-size: 14px; color: #334155; font-style: italic; }}
  .skills {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .skill {{ background: #f1f5f9; border: 1px solid #e2e8f0; padding: 3px 10px; border-radius: 4px; font-size: 12px; }}
  .skill.highlight {{ background: #dbeafe; border-color: #2563eb; color: #1e40af; font-weight: 600; }}
  .exp-block {{ margin-bottom: 16px; }}
  .exp-header {{ display: flex; justify-content: space-between; align-items: baseline; }}
  .exp-date {{ font-size: 12px; color: #64748b; }}
  ul {{ margin: 6px 0 0 20px; font-size: 13px; }}
  li {{ margin-bottom: 3px; }}
  .edu {{ font-size: 14px; }}
  .tailored-for {{ text-align: center; font-size: 10px; color: #94a3b8; margin-top: 30px; border-top: 1px solid #e2e8f0; padding-top: 8px; }}
  @media print {{ body {{ margin: 0; padding: 20px; }} }}
</style></head><body>
<div class="header">
  <h1>{profile['name'].upper()}</h1>
  <div class="contact">
    {profile['location']} &bull; {profile['phone']} &bull; 
    <a href="mailto:{profile['email']}">{profile['email']}</a> &bull;
    <a href="https://linkedin.com/in/rajsharma-dev">LinkedIn</a> &bull;
    <a href="https://github.com/rajsharma-dev">GitHub</a>
  </div>
</div>

<div class="section">
  <h2>Professional Summary</h2>
  <p class="summary">{summary}</p>
</div>

<div class="section">
  <h2>Technical Skills</h2>
  <div class="skills">{skills_html}</div>
  <div class="skills" style="margin-top:6px">{tools_html}</div>
</div>

<div class="section">
  <h2>Experience</h2>
  {exp_html}
</div>

<div class="section">
  <h2>Education</h2>
  <p class="edu"><strong>{profile['education']['degree']}</strong> — {profile['education']['university']} ({profile['education']['year']})<br>
  CGPA: {profile['education']['gpa']}</p>
</div>

<div class="tailored-for">Resume tailored for: {job['title']} at {job['company']} | Generated {datetime.now().strftime('%b %d, %Y')}</div>
</body></html>"""

def generate_resume_text(profile, job, keywords):
    """Plain text version of tailored resume."""
    summary = tailor_summary(profile, job, keywords)
    lines = [
        f"{'=' * 60}",
        f"  {profile['name'].upper()}",
        f"  {profile['location']} | {profile['phone']} | {profile['email']}",
        f"{'=' * 60}",
        f"\nPROFESSIONAL SUMMARY",
        f"{'-' * 40}",
        summary,
        f"\nTECHNICAL SKILLS",
        f"{'-' * 40}",
    ]
    all_skills = profile["skills"]["primary"] + profile["skills"]["secondary"] + profile["skills"]["tools"]
    lines.append(", ".join(all_skills))
    
    lines.append(f"\nEXPERIENCE")
    lines.append(f"{'-' * 40}")
    for exp in tailor_experience(profile, keywords):
        lines.append(f"\n{exp['role']} — {exp['company']} ({exp['duration']})")
        for h in exp["highlights"]:
            lines.append(f"  • {h}")
    
    lines.append(f"\nEDUCATION")
    lines.append(f"{'-' * 40}")
    lines.append(f"{profile['education']['degree']} — {profile['education']['university']} ({profile['education']['year']})")
    lines.append(f"\n[Tailored for: {job['title']} at {job['company']}]")
    return "\n".join(lines)

def generate_all_resumes():
    """Generate personalized resumes for all search results."""
    profile = load_profile()
    results_path = Path(__file__).parent / "search_results.json"
    
    if not results_path.exists():
        print("❌ No search results found. Run search.py first!")
        return
    
    with open(results_path) as f:
        data = json.load(f)
    
    resumes_dir = Path(__file__).parent / "resumes"
    resumes_dir.mkdir(exist_ok=True)
    
    resume_data = []
    print(f"\n📝 Generating personalized resumes for {len(data['jobs'])} jobs...\n")
    
    for i, job in enumerate(data["jobs"], 1):
        desc = job.get("description", job["title"])
        keywords = extract_keywords(desc)
        
        # Generate HTML resume
        html = generate_resume_html(profile, job, keywords)
        slug = re.sub(r'[^a-z0-9]+', '-', f"{job['company']}-{job['title']}".lower()).strip('-')
        html_path = resumes_dir / f"resume-{slug}.html"
        with open(html_path, "w") as f:
            f.write(html)
        
        # Text version
        text = generate_resume_text(profile, job, keywords)
        
        resume_data.append({
            "job": job,
            "resume_path": str(html_path),
            "keywords_matched": keywords,
            "tailored_summary": tailor_summary(profile, job, keywords),
        })
        
        print(f"  ✅ {i}. {job['title']} @ {job['company']}")
        print(f"     Keywords: {', '.join(keywords[:6])}")
        print(f"     Saved: {html_path.name}")
    
    # Save resume metadata
    meta_path = Path(__file__).parent / "resume_metadata.json"
    with open(meta_path, "w") as f:
        json.dump(resume_data, f, indent=2)
    
    print(f"\n🎉 Generated {len(resume_data)} tailored resumes in {resumes_dir}/")
    return resume_data

if __name__ == "__main__":
    generate_all_resumes()
