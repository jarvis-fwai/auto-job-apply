#!/bin/bash
# Job Hunt Autopilot — Full Demo Runner
set -e
cd "$(dirname "$0")"

echo "╔══════════════════════════════════════════════════╗"
echo "║       🎯 JOB HUNT AUTOPILOT — Demo Mode         ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""

# Step 1: Search
echo "━━━ Step 1: Searching job boards ━━━"
python3 search.py "$@"

# Step 2: Generate resumes
echo ""
echo "━━━ Step 2: Generating tailored resumes ━━━"
python3 resume_generator.py

# Step 3: Build report
echo ""
echo "━━━ Step 3: Building dashboard report ━━━"
python3 generate_report.py

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║  ✅ Demo complete! Open report.html in browser   ║"
echo "╚══════════════════════════════════════════════════╝"
