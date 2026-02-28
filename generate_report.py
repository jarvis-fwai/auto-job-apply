#!/usr/bin/env python3
"""
Job Hunt Autopilot — HTML Report Generator
Creates a beautiful dashboard showing all jobs, match scores, and tailored resumes.
"""

import json, re
from pathlib import Path
from datetime import datetime

def load_data():
    base = Path(__file__).parent
    with open(base / "profile.json") as f:
        profile = json.load(f)
    with open(base / "search_results.json") as f:
        results = json.load(f)
    meta_path = base / "resume_metadata.json"
    metadata = []
    if meta_path.exists():
        with open(meta_path) as f:
            metadata = json.load(f)
    return profile, results, metadata

def score_color(score):
    if score >= 80: return "#22c55e"
    if score >= 60: return "#eab308"
    return "#ef4444"

def score_label(score):
    if score >= 85: return "Excellent Match"
    if score >= 70: return "Strong Match"
    if score >= 55: return "Good Match"
    return "Partial Match"

def generate_report():
    profile, results, metadata = load_data()
    jobs = results["jobs"]
    
    # Build keyword map from metadata
    kw_map = {}
    for m in metadata:
        key = (m["job"]["title"], m["job"]["company"])
        kw_map[key] = m.get("keywords_matched", [])
    
    # Stats
    total = len(jobs)
    excellent = sum(1 for j in jobs if j.get("match_score", 0) >= 80)
    avg_score = sum(j.get("match_score", 0) for j in jobs) // max(total, 1)
    sources = set(j["source"] for j in jobs)
    
    # Job cards
    job_cards = ""
    for i, job in enumerate(jobs):
        score = job.get("match_score", 0)
        color = score_color(score)
        label = score_label(score)
        desc = job.get("description", "No description available.")
        keywords = kw_map.get((job["title"], job["company"]), [])
        kw_html = "".join(f'<span class="kw">{k}</span>' for k in keywords[:8])
        slug = re.sub(r'[^a-z0-9]+', '-', f"{job['company']}-{job['title']}".lower()).strip('-')
        resume_link = f"resumes/resume-{slug}.html"
        posted = job.get("posted", "Recently")
        
        job_cards += f"""
        <div class="job-card" data-score="{score}">
            <div class="job-header">
                <div>
                    <h3>{job['title']}</h3>
                    <div class="company">{job['company']}</div>
                </div>
                <div class="score-badge" style="background: {color}">
                    <div class="score-num">{score}%</div>
                    <div class="score-label">{label}</div>
                </div>
            </div>
            <div class="job-meta">
                <span>📍 {job['location']}</span>
                <span>💰 {job['salary']}</span>
                <span>📅 {job.get('experience', 'N/A')}</span>
                <span>🕐 {posted}</span>
                <span class="source-tag">{job['source']}</span>
            </div>
            <p class="job-desc">{desc[:250]}{'...' if len(desc) > 250 else ''}</p>
            <div class="keywords">{kw_html}</div>
            <div class="job-actions">
                <a href="{resume_link}" target="_blank" class="btn btn-primary">📄 View Tailored Resume</a>
                <a href="{job['url']}" target="_blank" class="btn btn-secondary">🔗 View Job Listing</a>
                <button class="btn btn-apply" onclick="simulateApply(this, '{job['company']}')">🚀 Auto-Apply (Demo)</button>
            </div>
        </div>"""
    
    html = f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Job Hunt Autopilot — Dashboard</title>
<style>
  :root {{ --bg: #0f172a; --card: #1e293b; --border: #334155; --text: #e2e8f0; --muted: #94a3b8; --accent: #3b82f6; --accent2: #8b5cf6; }}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: var(--bg); color: var(--text); min-height: 100vh; }}
  
  .hero {{ background: linear-gradient(135deg, #1e3a5f 0%, #0f172a 50%, #1a0a2e 100%); padding: 48px 24px 36px; text-align: center; border-bottom: 1px solid var(--border); }}
  .hero h1 {{ font-size: 36px; background: linear-gradient(90deg, #60a5fa, #a78bfa); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 8px; }}
  .hero .subtitle {{ color: var(--muted); font-size: 16px; }}
  .hero .profile-badge {{ display: inline-flex; align-items: center; gap: 12px; background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 12px 24px; margin-top: 20px; }}
  .avatar {{ width: 48px; height: 48px; border-radius: 50%; background: linear-gradient(135deg, var(--accent), var(--accent2)); display: flex; align-items: center; justify-content: center; font-size: 20px; font-weight: 700; color: white; }}
  .profile-info {{ text-align: left; }}
  .profile-info .name {{ font-weight: 700; font-size: 16px; }}
  .profile-info .role {{ color: var(--muted); font-size: 13px; }}
  
  .stats {{ display: flex; justify-content: center; gap: 24px; padding: 24px; flex-wrap: wrap; }}
  .stat {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 20px 32px; text-align: center; min-width: 160px; }}
  .stat .num {{ font-size: 32px; font-weight: 800; }}
  .stat .label {{ color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: 1px; margin-top: 4px; }}
  
  .container {{ max-width: 900px; margin: 0 auto; padding: 24px; }}
  .section-title {{ font-size: 20px; font-weight: 700; margin-bottom: 16px; display: flex; align-items: center; gap: 8px; }}
  
  .job-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 24px; margin-bottom: 16px; transition: all 0.2s; }}
  .job-card:hover {{ border-color: var(--accent); transform: translateY(-2px); box-shadow: 0 8px 24px rgba(0,0,0,0.3); }}
  .job-header {{ display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 12px; }}
  .job-header h3 {{ font-size: 18px; color: #f1f5f9; }}
  .company {{ color: var(--accent); font-size: 14px; margin-top: 2px; }}
  .score-badge {{ border-radius: 10px; padding: 8px 14px; text-align: center; color: white; min-width: 90px; }}
  .score-num {{ font-size: 22px; font-weight: 800; }}
  .score-label {{ font-size: 9px; text-transform: uppercase; letter-spacing: 0.5px; opacity: 0.9; }}
  .job-meta {{ display: flex; flex-wrap: wrap; gap: 12px; font-size: 13px; color: var(--muted); margin-bottom: 12px; }}
  .source-tag {{ background: var(--bg); padding: 2px 8px; border-radius: 4px; font-size: 11px; }}
  .job-desc {{ font-size: 13px; color: #94a3b8; line-height: 1.6; margin-bottom: 12px; }}
  .keywords {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 16px; }}
  .kw {{ background: rgba(59,130,246,0.15); border: 1px solid rgba(59,130,246,0.3); color: #60a5fa; padding: 2px 10px; border-radius: 20px; font-size: 11px; }}
  
  .job-actions {{ display: flex; gap: 8px; flex-wrap: wrap; }}
  .btn {{ padding: 8px 16px; border-radius: 8px; font-size: 13px; text-decoration: none; cursor: pointer; border: none; font-weight: 600; transition: all 0.15s; }}
  .btn-primary {{ background: var(--accent); color: white; }}
  .btn-primary:hover {{ background: #2563eb; }}
  .btn-secondary {{ background: transparent; border: 1px solid var(--border); color: var(--muted); }}
  .btn-secondary:hover {{ border-color: var(--accent); color: var(--accent); }}
  .btn-apply {{ background: linear-gradient(135deg, #22c55e, #16a34a); color: white; }}
  .btn-apply:hover {{ transform: scale(1.02); }}
  .btn-apply.applied {{ background: #334155; color: #94a3b8; cursor: default; }}
  
  .apply-modal {{ display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.7); z-index: 100; align-items: center; justify-content: center; }}
  .apply-modal.show {{ display: flex; }}
  .modal-content {{ background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 32px; max-width: 500px; width: 90%; text-align: center; }}
  .modal-content h3 {{ margin-bottom: 16px; }}
  .progress-bar {{ height: 6px; background: var(--bg); border-radius: 3px; margin: 20px 0; overflow: hidden; }}
  .progress-fill {{ height: 100%; background: linear-gradient(90deg, var(--accent), var(--accent2)); border-radius: 3px; transition: width 0.5s; }}
  .steps {{ text-align: left; margin: 16px 0; }}
  .step {{ padding: 6px 0; font-size: 13px; color: var(--muted); }}
  .step.done {{ color: #22c55e; }}
  .step.active {{ color: var(--text); }}
  
  .footer {{ text-align: center; padding: 32px; color: var(--muted); font-size: 12px; border-top: 1px solid var(--border); margin-top: 32px; }}
  
  @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: translateY(0); }} }}
  .job-card {{ animation: fadeIn 0.3s ease-out backwards; }}
  .job-card:nth-child(2) {{ animation-delay: 0.05s; }}
  .job-card:nth-child(3) {{ animation-delay: 0.1s; }}
  .job-card:nth-child(4) {{ animation-delay: 0.15s; }}
  .job-card:nth-child(5) {{ animation-delay: 0.2s; }}
</style>
</head><body>

<div class="hero">
  <h1>🎯 Job Hunt Autopilot</h1>
  <p class="subtitle">AI-powered job search, resume tailoring & application automation</p>
  <div class="profile-badge">
    <div class="avatar">RS</div>
    <div class="profile-info">
      <div class="name">{profile['name']}</div>
      <div class="role">{profile['current_role']} at {profile['current_company']} · {profile['experience_years']} yrs · {profile['target']['salary_range']}</div>
    </div>
  </div>
</div>

<div class="stats">
  <div class="stat"><div class="num" style="color:#60a5fa">{total}</div><div class="label">Jobs Found</div></div>
  <div class="stat"><div class="num" style="color:#22c55e">{excellent}</div><div class="label">Excellent Matches</div></div>
  <div class="stat"><div class="num" style="color:#a78bfa">{avg_score}%</div><div class="label">Avg Match Score</div></div>
  <div class="stat"><div class="num" style="color:#f59e0b">{len(sources)}</div><div class="label">Sources Searched</div></div>
</div>

<div class="container">
  <div class="section-title">📋 Matched Jobs (sorted by relevance)</div>
  {job_cards}
</div>

<div id="applyModal" class="apply-modal" onclick="closeModal()">
  <div class="modal-content" onclick="event.stopPropagation()">
    <h3>🚀 Auto-Apply Simulation</h3>
    <p id="applyCompany" style="color:var(--accent);margin-bottom:8px"></p>
    <div class="progress-bar"><div class="progress-fill" id="progressFill" style="width:0%"></div></div>
    <div class="steps" id="applySteps"></div>
    <button class="btn btn-secondary" onclick="closeModal()" style="margin-top:16px">Close</button>
  </div>
</div>

<div class="footer">
  Generated {datetime.now().strftime('%B %d, %Y at %I:%M %p')} · Job Hunt Autopilot v1.0 · Powered by AI Agent
</div>

<script>
const steps = [
  "Loading tailored resume...",
  "Filling application form...",
  "Uploading resume PDF...",
  "Adding cover letter...",
  "Reviewing application...",
  "✅ Application submitted! (Demo)"
];

function simulateApply(btn, company) {{
  if (btn.classList.contains('applied')) return;
  const modal = document.getElementById('applyModal');
  document.getElementById('applyCompany').textContent = 'Applying to ' + company;
  const stepsEl = document.getElementById('applySteps');
  const progress = document.getElementById('progressFill');
  stepsEl.innerHTML = steps.map(s => '<div class="step">' + s + '</div>').join('');
  modal.classList.add('show');
  progress.style.width = '0%';
  
  let i = 0;
  const interval = setInterval(() => {{
    if (i < steps.length) {{
      progress.style.width = ((i + 1) / steps.length * 100) + '%';
      const allSteps = stepsEl.querySelectorAll('.step');
      if (i > 0) allSteps[i-1].classList.add('done');
      allSteps[i].classList.add('active');
      i++;
    }} else {{
      clearInterval(interval);
      stepsEl.querySelectorAll('.step').forEach(s => s.classList.add('done'));
      btn.textContent = '✅ Applied (Demo)';
      btn.classList.add('applied');
    }}
  }}, 600);
}}

function closeModal() {{
  document.getElementById('applyModal').classList.remove('show');
}}
</script>
</body></html>"""
    
    out = Path(__file__).parent / "report.html"
    with open(out, "w") as f:
        f.write(html)
    print(f"\n🎉 Report generated: {out}")
    print(f"   Open in browser: file://{out.resolve()}")
    return out

if __name__ == "__main__":
    generate_report()
