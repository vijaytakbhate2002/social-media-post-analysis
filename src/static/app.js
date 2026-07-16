/**
 * app.js — EngageIQ Frontend Logic
 *
 * Responsibilities:
 *  - Collect URL input and call POST /api/analyze
 *  - Animate loading step indicators
 *  - Render word cloud image, Chart.js frequency bar + sentiment donut
 *  - Render markdown LLM analysis via marked.js
 *  - Handle errors gracefully with user-friendly messages
 */

'use strict';

// ── Chart instances (kept so they can be destroyed on re-run) ──────────────
let freqChart = null;
let sentimentChart = null;

// ── Loading step simulation ────────────────────────────────────────────────
const STEP_DELAYS = {
  fetch: 0,
  nlp:   3000,
  llm:   7000,
};

let stepTimers = [];

function startLoadingSteps() {
  const steps = {
    fetch: document.getElementById('step-fetch'),
    nlp:   document.getElementById('step-nlp'),
    llm:   document.getElementById('step-llm'),
  };

  // Reset all steps
  Object.values(steps).forEach(el => {
    el.className = 'step';
  });
  steps.fetch.classList.add('active');

  stepTimers.push(setTimeout(() => {
    steps.fetch.classList.remove('active');
    steps.fetch.classList.add('done');
    steps.nlp.classList.add('active');
  }, STEP_DELAYS.nlp));

  stepTimers.push(setTimeout(() => {
    steps.nlp.classList.remove('active');
    steps.nlp.classList.add('done');
    steps.llm.classList.add('active');
  }, STEP_DELAYS.llm));
}

function clearStepTimers() {
  stepTimers.forEach(clearTimeout);
  stepTimers = [];
}

// ── UI state helpers ───────────────────────────────────────────────────────
function showSection(id) {
  ['hero-section', 'loading-section', 'results-section'].forEach(s => {
    document.getElementById(s).style.display = s === id ? '' : 'none';
  });
}

function showError(message) {
  const banner = document.getElementById('error-banner');
  document.getElementById('error-text').textContent = message;
  banner.style.display = 'flex';
}

function hideError() {
  document.getElementById('error-banner').style.display = 'none';
}

function setAnalyzeButtonState(loading) {
  const btn = document.getElementById('analyze-btn');
  const text = btn.querySelector('.btn-text');
  btn.disabled = loading;
  text.textContent = loading ? 'Analyzing…' : 'Generate Analysis';
}

// ── Chart helpers ──────────────────────────────────────────────────────────
function buildFrequencyChart(topWords) {
  if (freqChart) {
    freqChart.destroy();
    freqChart = null;
  }

  const ctx = document.getElementById('freq-chart').getContext('2d');
  const labels = topWords.slice(0, 15).map(w => w.word);
  const values = topWords.slice(0, 15).map(w => w.count);

  freqChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: 'Frequency',
        data: values,
        backgroundColor: labels.map((_, i) => {
          const alpha = 1 - (i / labels.length) * 0.5;
          return `rgba(124, 58, 237, ${alpha})`;
        }),
        borderColor: 'rgba(219, 39, 119, 0.5)',
        borderWidth: 1,
        borderRadius: 6,
        borderSkipped: false,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      indexAxis: 'y',
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: 'rgba(15, 15, 26, 0.95)',
          borderColor: 'rgba(124, 58, 237, 0.4)',
          borderWidth: 1,
          titleColor: '#f1f0ff',
          bodyColor: '#a09ec5',
        },
      },
      scales: {
        x: {
          grid:  { color: 'rgba(255,255,255,0.05)' },
          ticks: { color: '#5c5a7e', font: { size: 11 } },
        },
        y: {
          grid:  { display: false },
          ticks: { color: '#a09ec5', font: { size: 12, weight: '500' } },
        },
      },
    },
  });
}

function buildSentimentChart(sentiment) {
  if (sentimentChart) {
    sentimentChart.destroy();
    sentimentChart = null;
  }

  const ctx = document.getElementById('sentiment-chart').getContext('2d');

  sentimentChart = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: [
        `Positive (${sentiment.positive_pct}%)`,
        `Neutral (${sentiment.neutral_pct}%)`,
        `Negative (${sentiment.negative_pct}%)`,
      ],
      datasets: [{
        data: [sentiment.positive, sentiment.neutral, sentiment.negative],
        backgroundColor: ['#10b981', '#6366f1', '#f43f5e'],
        borderColor:     ['#0d9467', '#4f52d9', '#d93852'],
        borderWidth: 2,
        hoverOffset: 8,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '65%',
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: 'rgba(15, 15, 26, 0.95)',
          borderColor: 'rgba(124, 58, 237, 0.4)',
          borderWidth: 1,
          titleColor: '#f1f0ff',
          bodyColor: '#a09ec5',
        },
      },
    },
  });

  // Build legend manually for better styling
  const legend = document.getElementById('sentiment-legend');
  const colors  = ['#10b981', '#6366f1', '#f43f5e'];
  const labels  = ['Positive', 'Neutral', 'Negative'];
  const counts  = [sentiment.positive, sentiment.neutral, sentiment.negative];
  const pcts    = [sentiment.positive_pct, sentiment.neutral_pct, sentiment.negative_pct];

  legend.innerHTML = labels.map((label, i) => `
    <div class="legend-item">
      <div class="legend-dot" style="background:${colors[i]};"></div>
      <span>${label}: <strong>${pcts[i]}%</strong> (${counts[i]})</span>
    </div>
  `).join('');
}

// ── Render results ─────────────────────────────────────────────────────────
function renderResults(data) {
  // Platform badge
  const badge = document.getElementById('platform-badge');
  badge.textContent = data.platform;
  badge.style.display = 'inline-block';

  // Stats bar
  document.getElementById('stat-platform-val').textContent  = data.platform;
  document.getElementById('stat-comments-val').textContent  = data.comment_count.toLocaleString();
  document.getElementById('stat-tokens-val').textContent    = data.nlp.total_tokens_analyzed.toLocaleString();
  document.getElementById('stat-model-val').textContent     = data.llm.model_used;

  // Post title
  if (data.post_title) {
    document.getElementById('post-title-text').textContent = data.post_title;
    document.getElementById('post-title-bar').style.display = '';
  } else {
    document.getElementById('post-title-bar').style.display = 'none';
  }

  // Word cloud
  const img = document.getElementById('wordcloud-img');
  img.src = `data:image/png;base64,${data.nlp.wordcloud_image}`;

  // Charts
  buildFrequencyChart(data.nlp.top_words);
  buildSentimentChart(data.nlp.sentiment);

  // LLM markdown
  document.getElementById('llm-model-badge').textContent = `powered by ${data.llm.model_used}`;
  document.getElementById('llm-content').innerHTML = marked.parse(data.llm.analysis_markdown);

  // Show results
  showSection('results-section');
}

// ── Main analysis trigger ──────────────────────────────────────────────────
async function runAnalysis() {
  const urlInput = document.getElementById('post-url');
  const url = urlInput.value.trim();

  if (!url) {
    showError('Please enter a valid YouTube or Reddit URL.');
    return;
  }

  hideError();
  setAnalyzeButtonState(true);
  showSection('loading-section');
  startLoadingSteps();

  try {
    const response = await fetch('/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url }),
    });

    const data = await response.json();

    if (!response.ok) {
      // API returned an error response
      const message = data.detail || data.error || 'An unexpected error occurred.';
      showSection('hero-section');
      showError(message);
      return;
    }

    clearStepTimers();
    renderResults(data);

  } catch (err) {
    showSection('hero-section');
    showError('Could not connect to the server. Make sure the app is running.');
    console.error(err);
  } finally {
    setAnalyzeButtonState(false);
    clearStepTimers();
  }
}

// ── Reset UI to initial state ──────────────────────────────────────────────
function resetUI() {
  showSection('hero-section');
  hideError();

  document.getElementById('post-url').value = '';
  document.getElementById('platform-badge').style.display = 'none';

  if (freqChart) { freqChart.destroy(); freqChart = null; }
  if (sentimentChart) { sentimentChart.destroy(); sentimentChart = null; }
}

// ── Keyboard shortcut: Enter to analyze ───────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('post-url').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') runAnalysis();
  });
});
