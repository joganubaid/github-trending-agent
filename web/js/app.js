/**
 * GitHub Trending Agent - Developer UI JavaScript
 * Handles UI interactions, API calls, and state management
 */

// ============ State ============
let allRepos = [];
let filteredRepos = [];
let currentRepo = null;
let availableFilters = {};

// ============ API Functions ============

const API_BASE = '';  // Same origin

async function fetchTrending(withRefresh = false) {
  showLoading(true);

  // Build query params from filters
  const params = new URLSearchParams();

  const language = document.getElementById('filter-language').value;
  const since = document.getElementById('filter-since').value;
  const spoken = document.getElementById('filter-spoken').value;
  const stars = document.getElementById('filter-stars').value;
  const sort = document.getElementById('filter-sort').value;
  const topic = document.getElementById('filter-topic').value;

  if (language) params.set('language', language);
  if (since) params.set('since', since);
  if (spoken) params.set('spoken_lang', spoken);
  if (stars) params.set('min_stars', stars);
  if (sort) params.set('sort', sort);
  if (topic) params.set('topic', topic);
  if (withRefresh) params.set('refresh', 'true');

  try {
    const response = await fetch(`${API_BASE}/api/trending?${params}`);
    const data = await response.json();
    allRepos = data.repos || [];
    updateStats(data);
    filterReposLocal();
    showLoading(false);
    showToast(`Loaded ${allRepos.length} repos!`, 'success');
  } catch (error) {
    console.error('Error fetching trending:', error);
    showLoading(false);
    showToast('Failed to load repos. Is the server running?', 'error');
  }
}

async function refreshTrending() {
  await fetchTrending(true);
  showToast('Refreshed from GitHub!', 'success');
}

async function applyFilters() {
  // When filter changes, re-fetch with new params
  await fetchTrending(true);
}

function clearFilters() {
  document.getElementById('filter-language').value = '';
  document.getElementById('filter-since').value = 'daily';
  document.getElementById('filter-spoken').value = '';
  document.getElementById('filter-stars').value = '0';
  document.getElementById('filter-sort').value = 'stars';
  document.getElementById('filter-topic').value = '';
  document.getElementById('filter-interest').value = 'all';
  document.getElementById('search-input').value = '';
  document.getElementById('hide-cloned').checked = false;
  document.getElementById('hide-enterprise').checked = false;
  fetchTrending(true);
}

async function loadAvailableFilters() {
  try {
    const response = await fetch(`${API_BASE}/api/filters`);
    availableFilters = await response.json();
    populateLanguageFilter(availableFilters.languages || []);
  } catch (error) {
    console.error('Error loading filters:', error);
  }
}

async function cloneRepo(repoName, repoUrl) {
  showToast(`Cloning ${repoName}...`, 'info');
  try {
    const response = await fetch(`${API_BASE}/api/clone`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ repo_name: repoName, repo_url: repoUrl })
    });

    const result = await response.json();

    if (response.ok) {
      showCloneResult(result);
      // Update the repo's cloned status
      const repo = allRepos.find(r => r.name === repoName);
      if (repo) repo.is_cloned = true;
      filterReposLocal();
      showToast(`Successfully cloned ${repoName}!`, 'success');
    } else {
      showToast(`Clone failed: ${result.detail}`, 'error');
    }
  } catch (error) {
    console.error('Clone error:', error);
    showToast('Clone failed', 'error');
  }
}

async function markNotInterested(repoName) {
  try {
    await fetch(`${API_BASE}/api/not-interested`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ repo_name: repoName })
    });

    // Remove from display
    allRepos = allRepos.filter(r => r.name !== repoName);
    filterReposLocal();
    showToast('Marked as not interested', 'success');
  } catch (error) {
    console.error('Error:', error);
  }
}

async function checkHealth() {
  try {
    const response = await fetch(`${API_BASE}/api/health`);
    const data = await response.json();

    const badge = document.getElementById('status-badge');
    const dot = badge.querySelector('.status-dot');
    const text = document.getElementById('status-text');

    if (data.ollama_available) {
      text.textContent = 'AI Ready (Ollama)';
      dot.classList.remove('offline');
    } else {
      text.textContent = 'Rule-based Mode';
      dot.classList.add('offline');
    }
  } catch (error) {
    const text = document.getElementById('status-text');
    text.textContent = 'Server Offline';
    document.querySelector('.status-dot').classList.add('offline');
  }
}

// ============ UI Functions ============

function updateStats(data) {
  document.getElementById('stat-total').textContent = data.total_count || 0;
  document.getElementById('stat-filtered').textContent = data.filtered_count || 0;
  document.getElementById('stat-cloned').textContent =
    allRepos.filter(r => r.is_cloned).length;

  if (data.updated_at) {
    const date = new Date(data.updated_at);
    document.getElementById('stat-updated').textContent =
      date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  }
}

function populateLanguageFilter(languages) {
  const select = document.getElementById('filter-language');

  // Keep first option
  select.innerHTML = '<option value="">All Languages</option>';

  // Add popular languages first
  const popular = ['python', 'javascript', 'typescript', 'rust', 'go', 'java'];

  popular.forEach(lang => {
    const option = document.createElement('option');
    option.value = lang;
    option.textContent = lang.charAt(0).toUpperCase() + lang.slice(1);
    select.appendChild(option);
  });

  // Add separator
  const separator = document.createElement('option');
  separator.disabled = true;
  separator.textContent = '──────────';
  select.appendChild(separator);

  // Add remaining languages
  languages.filter(l => !popular.includes(l)).sort().forEach(lang => {
    const option = document.createElement('option');
    option.value = lang;
    option.textContent = lang.charAt(0).toUpperCase() + lang.slice(1);
    select.appendChild(option);
  });
}

function filterReposLocal() {
  const interestFilter = document.getElementById('filter-interest').value;
  const searchQuery = document.getElementById('search-input').value.toLowerCase();
  const hideCloned = document.getElementById('hide-cloned').checked;
  const hideEnterprise = document.getElementById('hide-enterprise').checked;

  filteredRepos = allRepos.filter(repo => {
    // Interest filter
    if (interestFilter !== 'all' && repo.interest_level !== interestFilter) {
      return false;
    }

    // Search filter
    if (searchQuery) {
      const searchText = `${repo.name} ${repo.description || ''}`.toLowerCase();
      if (!searchText.includes(searchQuery)) {
        return false;
      }
    }

    // Hide cloned
    if (hideCloned && repo.is_cloned) {
      return false;
    }

    // Hide enterprise
    if (hideEnterprise && repo.summary?.is_enterprise) {
      return false;
    }

    return true;
  });

  renderRepos();
}

function renderRepos() {
  const grid = document.getElementById('repo-grid');
  const emptyState = document.getElementById('empty-state');

  if (filteredRepos.length === 0) {
    grid.classList.add('hidden');
    emptyState.classList.remove('hidden');
    return;
  }

  grid.classList.remove('hidden');
  emptyState.classList.add('hidden');

  grid.innerHTML = filteredRepos.map(repo => createRepoCard(repo)).join('');
}

function createRepoCard(repo) {
  const summary = repo.summary || {};
  const tags = summary.interest_tags || [];
  const interestClass = `interest-${repo.interest_level || 'medium'}`;
  const clonedClass = repo.is_cloned ? 'cloned' : '';
  const langColor = repo.language_color || getLanguageColor(repo.language);

  return `
    <div class="repo-card ${clonedClass}" data-repo="${repo.name}">
      <div class="card-header">
        <a href="${repo.url}" target="_blank" class="repo-name">${repo.name}</a>
        <span class="interest-badge ${interestClass}">
          ${repo.interest_level === 'high' ? '🟢' : repo.interest_level === 'medium' ? '🟡' : '🔴'}
          ${Math.round((repo.interest_score || 0.5) * 100)}%
        </span>
      </div>
      
      <p class="repo-description">${repo.description || 'No description available'}</p>
      
      ${summary.summary ? `
        <div class="repo-summary">
          <div class="summary-label">✨ AI Summary</div>
          ${summary.summary}
        </div>
      ` : ''}
      
      <div class="repo-meta">
        <span class="meta-item">
          <span class="language-dot" style="background: ${langColor}"></span>
          ${repo.language || 'Unknown'}
        </span>
        <span class="meta-item">⭐ ${formatNumber(repo.total_stars)}</span>
        <span class="meta-item">🔥 ${repo.stars_today}</span>
        <span class="meta-item">🍴 ${formatNumber(repo.forks)}</span>
      </div>
      
      ${tags.length > 0 ? `
        <div class="repo-tags">
          ${tags.slice(0, 5).map(tag => `<span class="tag">${tag}</span>`).join('')}
          ${summary.category ? `<span class="tag tag-category">${summary.category}</span>` : ''}
        </div>
      ` : ''}
      
      ${summary.is_enterprise ? `
        <div class="enterprise-badge">🏢 Enterprise</div>
      ` : ''}
      
      <div class="card-actions">
        ${repo.is_cloned ? `
          <button class="btn btn-sm btn-success" disabled>✓ Cloned</button>
        ` : `
          <button class="btn btn-sm btn-primary" onclick="cloneRepo('${repo.name}', '${repo.url}')">
            📥 Clone
          </button>
        `}
        <button class="btn btn-sm btn-secondary" onclick="showSummary('${repo.name}')">
          📄 Details
        </button>
        <button class="btn btn-sm btn-danger" onclick="markNotInterested('${repo.name}')">
          🚫
        </button>
      </div>
    </div>
  `;
}

function showLoading(show) {
  const loading = document.getElementById('loading-state');
  const grid = document.getElementById('repo-grid');
  const empty = document.getElementById('empty-state');

  if (show) {
    loading.classList.remove('hidden');
    grid.classList.add('hidden');
    empty.classList.add('hidden');
  } else {
    loading.classList.add('hidden');
  }
}

function showCloneResult(result) {
  const modal = document.getElementById('clone-modal');
  const content = document.getElementById('clone-result');

  content.innerHTML = `
    <div style="text-align: center; padding: 20px;">
      <div style="font-size: 3rem; margin-bottom: 16px;">
        ${result.status === 'success' ? '✅' : '❌'}
      </div>
      <h3 style="margin-bottom: 8px;">${result.repo_name}</h3>
      <p style="color: var(--text-secondary); margin-bottom: 16px;">
        ${result.status === 'success' ? 'Cloned successfully!' : result.error}
      </p>
      ${result.status === 'success' ? `
        <div style="background: var(--bg-tertiary); padding: 12px; border-radius: 8px; text-align: left;">
          <div><strong>Path:</strong> ${result.path}</div>
          <div><strong>Type:</strong> ${result.project_type}</div>
          <div><strong>Size:</strong> ${result.size_mb} MB</div>
        </div>
      ` : ''}
    </div>
  `;

  modal.classList.remove('hidden');
}

function closeModal() {
  document.getElementById('clone-modal').classList.add('hidden');
}

function showSummary(repoName) {
  const repo = allRepos.find(r => r.name === repoName);
  if (!repo) return;

  currentRepo = repo;
  const summary = repo.summary || {};

  document.getElementById('summary-title').textContent = repo.name;
  document.getElementById('summary-content').innerHTML = `
    <div style="margin-bottom: 20px;">
      <h4 style="color: var(--accent-primary); margin-bottom: 8px;">📝 Description</h4>
      <p>${repo.description || 'No description'}</p>
    </div>
    
    ${summary.summary ? `
      <div style="margin-bottom: 20px;">
        <h4 style="color: var(--accent-purple); margin-bottom: 8px;">✨ AI Analysis</h4>
        <p>${summary.summary}</p>
      </div>
    ` : ''}
    
    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px;">
      <div style="background: var(--bg-tertiary); padding: 12px; border-radius: 8px;">
        <strong>Category:</strong> ${summary.category || 'Unknown'}
      </div>
      <div style="background: var(--bg-tertiary); padding: 12px; border-radius: 8px;">
        <strong>Complexity:</strong> ${summary.complexity || 'Unknown'}
      </div>
      <div style="background: var(--bg-tertiary); padding: 12px; border-radius: 8px;">
        <strong>Language:</strong> ${repo.language || 'Unknown'}
      </div>
      <div style="background: var(--bg-tertiary); padding: 12px; border-radius: 8px;">
        <strong>Stars:</strong> ⭐ ${formatNumber(repo.total_stars)}
      </div>
    </div>
    
    ${summary.use_case ? `
      <div style="margin-bottom: 20px;">
        <h4 style="color: var(--accent-success); margin-bottom: 8px;">💡 Use Case</h4>
        <p>${summary.use_case}</p>
      </div>
    ` : ''}
    
    ${repo.built_by && repo.built_by.length > 0 ? `
      <div style="margin-bottom: 20px;">
        <h4 style="margin-bottom: 8px;">👥 Built By</h4>
        <div style="display: flex; gap: 8px;">
          ${repo.built_by.map(c => `
            <img src="${c.avatar}" alt="${c.username}" 
                 style="width: 32px; height: 32px; border-radius: 50%;" 
                 title="${c.username}">
          `).join('')}
        </div>
      </div>
    ` : ''}
    
    ${summary.is_enterprise ? `
      <div style="background: rgba(210, 153, 34, 0.2); color: var(--accent-warning); padding: 12px; border-radius: 8px;">
        ⚠️ This appears to be an enterprise/framework update
      </div>
    ` : ''}
  `;

  // Update clone button
  const cloneBtn = document.getElementById('clone-from-summary');
  if (repo.is_cloned) {
    cloneBtn.innerHTML = '<span class="btn-icon">✓</span> Already Cloned';
    cloneBtn.disabled = true;
    cloneBtn.classList.remove('btn-primary');
    cloneBtn.classList.add('btn-success');
  } else {
    cloneBtn.innerHTML = '<span class="btn-icon">📥</span> Clone This Repo';
    cloneBtn.disabled = false;
    cloneBtn.classList.add('btn-primary');
    cloneBtn.classList.remove('btn-success');
  }

  document.getElementById('summary-modal').classList.remove('hidden');
}

function closeSummaryModal() {
  document.getElementById('summary-modal').classList.add('hidden');
  currentRepo = null;
}

function cloneFromSummary() {
  if (currentRepo) {
    closeSummaryModal();
    cloneRepo(currentRepo.name, currentRepo.url);
  }
}

// ============ Utilities ============

function formatNumber(num) {
  if (!num) return '0';
  const n = parseInt(String(num).replace(/,/g, ''));
  if (n >= 1000) {
    return (n / 1000).toFixed(1) + 'k';
  }
  return n.toString();
}

function getLanguageColor(language) {
  const colors = {
    'Python': '#3572A5',
    'JavaScript': '#f1e05a',
    'TypeScript': '#2b7489',
    'Rust': '#dea584',
    'Go': '#00ADD8',
    'Java': '#b07219',
    'C++': '#f34b7d',
    'Ruby': '#701516',
    'PHP': '#4F5D95',
    'Swift': '#ffac45',
    'Kotlin': '#A97BFF',
    'default': '#8b949e'
  };
  return colors[language] || colors.default;
}

function showToast(message, type = 'info') {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;

  const icons = {
    success: '✅',
    error: '❌',
    info: 'ℹ️',
    warning: '⚠️'
  };

  toast.innerHTML = `
    <span>${icons[type] || 'ℹ️'}</span>
    <span>${message}</span>
  `;

  container.appendChild(toast);

  // Auto-remove after 4 seconds
  setTimeout(() => {
    toast.style.animation = 'slideIn 0.3s ease reverse';
    setTimeout(() => toast.remove(), 300);
  }, 4000);
}

// ============ Initialize ============

document.addEventListener('DOMContentLoaded', () => {
  checkHealth();
  loadAvailableFilters();
  fetchTrending();

  // Auto-refresh every 5 minutes
  setInterval(() => fetchTrending(false), 5 * 60 * 1000);
});

// Close modals on Escape key
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    closeModal();
    closeSummaryModal();
  }
});
