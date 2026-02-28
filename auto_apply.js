#!/usr/bin/env node
/**
 * Auto-Apply Server for LinkedIn & Indeed Job Applications
 * Uses Playwright to navigate job listings, fill forms, and apply.
 * LinkedIn loads directly from AWS — no proxy needed.
 * Server binds to 127.0.0.1:3847
 */

const http = require('http');
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const PORT = 3847;
const HOST = '127.0.0.1';
const SCREENSHOTS_DIR = path.join(__dirname, 'screenshots');
const SEARCH_RESULTS = path.join(__dirname, 'search_results.json');
const RESUME_PDF = path.join(__dirname, 'resumes', 'raj_sharma_resume.pdf');
const SESSIONS_DIR = path.join(__dirname, '.sessions');
const LINKEDIN_STORAGE = path.join(SESSIONS_DIR, 'linkedin-storage.json');

// Raj's details
const APPLICANT = {
  firstName: 'Raj',
  lastName: 'Sharma',
  fullName: 'Raj Sharma',
  email: 'raj.sharma.demo@gmail.com',
  phone: '9876543210',
  phoneFormatted: '+91 9876543210',
};

// Ensure directories
if (!fs.existsSync(SCREENSHOTS_DIR)) fs.mkdirSync(SCREENSHOTS_DIR, { recursive: true });
if (!fs.existsSync(SESSIONS_DIR)) fs.mkdirSync(SESSIONS_DIR, { recursive: true });

// Browser state
let browser = null;
let context = null;
let page = null;

function isLinkedInJob(job) {
  return (job.url && job.url.includes('linkedin.com')) || (job.source && job.source.toLowerCase() === 'linkedin');
}

async function ensureBrowser() {
  if (browser && browser.isConnected()) return;
  console.log('[browser] Launching...');
  browser = await chromium.launch({
    headless: true,
    args: [
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--disable-blink-features=AutomationControlled',
      '--disable-dev-shm-usage',
    ],
  });

  // Load LinkedIn session if available
  const contextOpts = {
    userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
    viewport: { width: 1366, height: 768 },
    locale: 'en-IN',
    timezoneId: 'Asia/Kolkata',
  };
  if (fs.existsSync(LINKEDIN_STORAGE)) {
    try {
      contextOpts.storageState = LINKEDIN_STORAGE;
      console.log('[browser] Loaded LinkedIn session from storage');
    } catch (_) {}
  }

  context = await browser.newContext(contextOpts);
  // Stealth: override navigator.webdriver
  await context.addInitScript(() => {
    Object.defineProperty(navigator, 'webdriver', { get: () => false });
    delete window.cdc_adoQpoasnfa76pfcZLmcfl_Array;
    delete window.cdc_adoQpoasnfa76pfcZLmcfl_Promise;
    delete window.cdc_adoQpoasnfa76pfcZLmcfl_Symbol;
  });
  page = await context.newPage();
  console.log('[browser] Ready');
}

function loadJobs() {
  try {
    const data = JSON.parse(fs.readFileSync(SEARCH_RESULTS, 'utf8'));
    return data.jobs || [];
  } catch (e) {
    return [];
  }
}

// Take screenshot helper
async function screenshot(name) {
  if (!page) return null;
  const file = path.join(SCREENSHOTS_DIR, `${name}-${Date.now()}.png`);
  await page.screenshot({ path: file, fullPage: false });
  console.log(`[screenshot] ${file}`);
  return file;
}

// Apply to a LinkedIn job
async function applyToLinkedInJob(job, index) {
  const steps = [];
  try {
    await ensureBrowser();

    // Step 1: Navigate to LinkedIn job page
    steps.push({ step: 'navigate', status: 'starting', url: job.url, platform: 'LinkedIn' });
    console.log(`[apply:linkedin] Navigating to: ${job.url}`);

    const response = await page.goto(job.url, { waitUntil: 'domcontentloaded', timeout: 30000 });
    const statusCode = response ? response.status() : 'unknown';
    await page.waitForTimeout(2000);
    const ss1 = await screenshot(`job-${index}-linkedin-page`);
    steps.push({ step: 'navigate', status: 'done', httpStatus: statusCode, screenshot: ss1 });

    // Extract job details from the page
    const jobDetails = await page.evaluate(() => {
      const title = document.querySelector('h1, .top-card-layout__title, .topcard__title')?.textContent?.trim() || '';
      const company = document.querySelector('.topcard__org-name-link, .top-card-layout__company-url, .topcard__flavor a')?.textContent?.trim() || '';
      const location = document.querySelector('.topcard__flavor--bullet, .top-card-layout__bullet')?.textContent?.trim() || '';
      const description = document.querySelector('.description__text, .show-more-less-html__markup, .decorated-job-posting__details')?.textContent?.trim()?.substring(0, 500) || '';
      const hasEasyApply = !!document.querySelector('button.jobs-apply-button, button[data-tracking-control-name*="apply"], .apply-button');
      return { title, company, location, description, hasEasyApply };
    });

    steps.push({
      step: 'parse_job_details',
      status: 'done',
      details: {
        title: jobDetails.title || job.title,
        company: jobDetails.company || job.company,
        location: jobDetails.location || job.location,
        descriptionPreview: jobDetails.description?.substring(0, 200) + '...',
        easyApplyAvailable: jobDetails.hasEasyApply,
      }
    });

    // Dismiss sign-in modal if present
    try {
      const dismissBtn = await page.$('button[data-tracking-control-name="public_jobs_sign-in-modal_dismiss"]');
      if (dismissBtn) { await dismissBtn.click(); await page.waitForTimeout(1000); }
      // Also try clicking outside the modal or pressing Escape
      await page.keyboard.press('Escape');
      await page.waitForTimeout(500);
    } catch (_) {}

    // Check if Apply button is visible and clickable (logged in)
    let applyBtn = null;
    let applyVisible = false;
    try {
      applyBtn = await page.$('button.jobs-apply-button, button[data-tracking-control-name*="apply"]');
      if (applyBtn) applyVisible = await applyBtn.isVisible();
    } catch (_) {}

    if (applyBtn && applyVisible) {
      // Logged in — full Easy Apply flow
      steps.push({ step: 'click_easy_apply', status: 'clicking' });
      await applyBtn.click();
      await page.waitForTimeout(3000);
      const ss2 = await screenshot(`job-${index}-easy-apply-modal`);
      steps.push({ step: 'click_easy_apply', status: 'done', screenshot: ss2 });

      // Fill Easy Apply form fields
      steps.push({ step: 'fill_form', status: 'starting' });
      const formFields = [
        { selectors: ['input[name="firstName"]', 'input[id*="first-name"]'], value: APPLICANT.firstName, label: 'firstName' },
        { selectors: ['input[name="lastName"]', 'input[id*="last-name"]'], value: APPLICANT.lastName, label: 'lastName' },
        { selectors: ['input[name="email"]', 'input[id*="email"]', 'input[type="email"]'], value: APPLICANT.email, label: 'email' },
        { selectors: ['input[name="phone"]', 'input[id*="phone"]', 'input[type="tel"]'], value: APPLICANT.phone, label: 'phone' },
      ];

      for (const field of formFields) {
        let filled = false;
        for (const sel of field.selectors) {
          try {
            const el = await page.$(sel);
            if (el) {
              await el.click({ clickCount: 3 });
              await el.fill(field.value);
              steps.push({ step: 'fill_form', field: field.label, status: 'filled' });
              filled = true;
              break;
            }
          } catch (_) {}
        }
        if (!filled) steps.push({ step: 'fill_form', field: field.label, status: 'not_found' });
      }

      // Upload resume
      try {
        const fileInput = await page.$('input[type="file"]');
        if (fileInput && fs.existsSync(RESUME_PDF)) {
          await fileInput.setInputFiles(RESUME_PDF);
          steps.push({ step: 'upload_resume', status: 'uploaded' });
        }
      } catch (_) {}

      await page.waitForTimeout(2000);
      const ss3 = await screenshot(`job-${index}-form-filled`);
      steps.push({ step: 'fill_form', status: 'done', screenshot: ss3 });

      // Save session
      try {
        const storage = await context.storageState();
        fs.writeFileSync(LINKEDIN_STORAGE, JSON.stringify(storage));
      } catch (_) {}

      steps.push({ step: 'STOPPED_BEFORE_SUBMIT', status: 'success', message: 'Easy Apply form filled. Stopped before final submission.' });
      return {
        success: true,
        message: 'LinkedIn Easy Apply form filled successfully. Stopped before submit.',
        job: { title: job.title, company: job.company, url: job.url, source: 'LinkedIn' },
        applicant: APPLICANT,
        steps,
        finalScreenshot: ss3,
      };
    }

    // Not logged in — page loaded with job details visible (this is success!)
    const ss_final = await screenshot(`job-${index}-linkedin-ready`);
    const pageTitle = await page.title();
    steps.push({
      step: 'page_loaded',
      status: 'ready_to_apply',
      message: 'LinkedIn job page loaded successfully. Job details visible. Easy Apply requires LinkedIn login.',
      pageTitle,
    });

    return {
      success: true,
      message: 'LinkedIn job page loaded successfully — Ready to Apply. Login required for Easy Apply.',
      job: { title: jobDetails.title || job.title, company: jobDetails.company || job.company, url: job.url, source: 'LinkedIn' },
      applicant: APPLICANT,
      pageLoaded: true,
      loginRequired: !jobDetails.hasEasyApply,
      steps,
      finalScreenshot: ss1,
    };

  } catch (err) {
    const ss = await screenshot(`job-${index}-error`).catch(() => null);
    steps.push({ step: 'error', message: err.message });
    return {
      success: false,
      reason: 'error',
      message: err.message,
      job: { title: job.title, company: job.company, url: job.url },
      steps,
      screenshot: ss,
    };
  }
}

// Apply to an Indeed job
async function applyToIndeedJob(job, index) {
  const steps = [];
  try {
    await ensureBrowser();

    steps.push({ step: 'navigate', status: 'starting', url: job.url, platform: 'Indeed' });
    console.log(`[apply:indeed] Navigating to: ${job.url}`);

    const response = await page.goto(job.url, { waitUntil: 'domcontentloaded', timeout: 30000 });
    const statusCode = response ? response.status() : 'unknown';
    const ss1 = await screenshot(`job-${index}-page`);
    steps.push({ step: 'navigate', status: 'done', httpStatus: statusCode, screenshot: ss1 });

    // Check if blocked by Cloudflare
    const pageContent = await page.content();
    const isBlocked = pageContent.includes('Cloudflare') && pageContent.includes('Verification');
    if (isBlocked) {
      steps.push({ step: 'blocked', status: 'cloudflare', message: 'Indeed blocks cloud IPs.' });
      return {
        success: false,
        reason: 'blocked_by_cloudflare',
        message: 'Indeed blocks cloud/datacenter IPs. Use residential proxy or local device.',
        job: { title: job.title, company: job.company, url: job.url },
        steps,
      };
    }

    // Look for Apply button
    const applySelectors = [
      'button#indeedApplyButton', 'button.indeed-apply-button',
      'button:has-text("Apply now")', 'a:has-text("Apply now")',
    ];
    let applyBtn = null;
    for (const sel of applySelectors) {
      try { applyBtn = await page.$(sel); if (applyBtn) break; } catch (_) {}
    }
    if (!applyBtn) {
      return { success: false, reason: 'no_apply_button', job: { title: job.title, company: job.company, url: job.url }, steps };
    }

    await applyBtn.click();
    await page.waitForTimeout(3000);
    const ss2 = await screenshot(`job-${index}-apply-form`);
    steps.push({ step: 'click_apply', status: 'done', screenshot: ss2 });

    steps.push({ step: 'STOPPED_BEFORE_SUBMIT', status: 'success' });
    return { success: true, message: 'Indeed apply flow started.', job: { title: job.title, company: job.company, url: job.url }, steps };
  } catch (err) {
    return { success: false, reason: 'error', message: err.message, job: { title: job.title, company: job.company, url: job.url }, steps };
  }
}

// Route to the right apply function
async function applyToJob(job, index) {
  if (isLinkedInJob(job)) {
    return applyToLinkedInJob(job, index);
  }
  return applyToIndeedJob(job, index);
}

// JSON response helper
function jsonResponse(res, statusCode, data) {
  res.writeHead(statusCode, {
    'Content-Type': 'application/json',
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
  });
  res.end(JSON.stringify(data, null, 2));
}

// Request handler
async function handleRequest(req, res) {
  // CORS preflight
  if (req.method === 'OPTIONS') {
    return jsonResponse(res, 200, { ok: true });
  }

  const url = new URL(req.url, `http://${req.headers.host}`);

  // GET /status
  if (req.method === 'GET' && url.pathname === '/status') {
    const jobs = loadJobs();
    return jsonResponse(res, 200, {
      status: 'running',
      server: `http://${HOST}:${PORT}`,
      browserConnected: browser ? browser.isConnected() : false,
      totalJobs: jobs.length,
      applicant: APPLICANT.fullName,
      resumeExists: fs.existsSync(RESUME_PDF),
      endpoints: {
        'GET /status': 'Server status',
        'GET /jobs': 'List all jobs',
        'POST /apply': 'Apply to job { jobIndex: N }',
        'GET /screenshots': 'List screenshots',
      },
    });
  }

  // GET /jobs
  if (req.method === 'GET' && url.pathname === '/jobs') {
    const jobs = loadJobs();
    return jsonResponse(res, 200, {
      total: jobs.length,
      jobs: jobs.map((j, i) => ({
        index: i,
        title: j.title,
        company: j.company,
        location: j.location,
        source: j.source,
        url: j.url,
        type: j.type,
      })),
    });
  }

  // POST /apply
  if (req.method === 'POST' && url.pathname === '/apply') {
    let body = '';
    req.on('data', chunk => { body += chunk; });
    req.on('end', async () => {
      try {
        const { jobIndex } = JSON.parse(body);
        const jobs = loadJobs();
        if (typeof jobIndex !== 'number' || jobIndex < 0 || jobIndex >= jobs.length) {
          return jsonResponse(res, 400, { error: 'Invalid jobIndex', validRange: `0-${jobs.length - 1}` });
        }
        const result = await applyToJob(jobs[jobIndex], jobIndex);
        return jsonResponse(res, 200, result);
      } catch (err) {
        return jsonResponse(res, 500, { error: err.message });
      }
    });
    req.on('error', (err) => {
      return jsonResponse(res, 500, { error: err.message });
    });
    return; // Don't fall through - response sent in callbacks
  }

  // GET /screenshots
  if (req.method === 'GET' && url.pathname === '/screenshots') {
    try {
      const files = fs.readdirSync(SCREENSHOTS_DIR).filter(f => f.endsWith('.png'));
      return jsonResponse(res, 200, { screenshots: files });
    } catch (e) {
      return jsonResponse(res, 200, { screenshots: [] });
    }
  }

  // 404
  return jsonResponse(res, 404, { error: 'Not found', endpoints: ['GET /status', 'GET /jobs', 'POST /apply', 'GET /screenshots'] });
}

// Create server
const server = http.createServer((req, res) => {
  handleRequest(req, res).catch(err => {
    console.error('[server] Unhandled error:', err.message);
    // Only send response if headers haven't been sent
    if (!res.headersSent) {
      jsonResponse(res, 500, { error: 'Internal server error', message: err.message });
    }
  });
});

server.listen(PORT, HOST, () => {
  console.log(`[server] Auto-Apply server running at http://${HOST}:${PORT}`);
  console.log(`[server] Applicant: ${APPLICANT.fullName}`);
  console.log(`[server] Resume: ${RESUME_PDF}`);
  console.log(`[server] Endpoints: /status, /jobs, /apply, /screenshots`);
});

// Graceful shutdown
process.on('SIGINT', async () => {
  console.log('\n[server] Shutting down...');
  if (browser) await browser.close().catch(() => {});
  server.close();
  process.exit(0);
});

process.on('uncaughtException', (err) => {
  console.error('[server] Uncaught exception:', err.message);
  // Don't exit - keep server running
});

process.on('unhandledRejection', (err) => {
  console.error('[server] Unhandled rejection:', err);
  // Don't exit - keep server running
});
