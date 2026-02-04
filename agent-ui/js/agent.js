/**
 * Agent UI - JavaScript for Ollama/AI Agents
 * Handles task queue, execution, and results display
 */

// ============ State ============
let taskQueue = [];
let currentTask = null;
let taskIdCounter = 1;

const API_BASE = '';

// ============ Task Types ============
const TASK_TYPES = {
    fetch: {
        name: 'Fetch Trending',
        icon: '🔍',
        params: ['language', 'since', 'min_stars', 'limit']
    },
    analyze: {
        name: 'Analyze Repository',
        icon: '📊',
        params: ['repo_name']
    },
    clone: {
        name: 'Clone Repository',
        icon: '📥',
        params: ['repo_name']
    },
    auto: {
        name: 'Auto-discover',
        icon: '🤖',
        params: ['criteria', 'auto_clone']
    }
};

// ============ API Functions ============

async function checkOllama() {
    try {
        const response = await fetch(`${API_BASE}/api/health`);
        const data = await response.json();

        const dot = document.querySelector('.status-dot');
        const text = document.getElementById('status-text');

        if (data.ollama_available) {
            text.textContent = 'Ollama Connected';
            dot.classList.remove('offline');
        } else {
            text.textContent = 'Ollama Offline (Rule-based)';
            dot.classList.add('offline');
        }

        return data.ollama_available;
    } catch (error) {
        document.getElementById('status-text').textContent = 'Server Offline';
        document.querySelector('.status-dot').classList.add('offline');
        return false;
    }
}

async function fetchTrendingRepos(params = {}) {
    const queryParams = new URLSearchParams();
    if (params.language) queryParams.set('language', params.language);
    if (params.since) queryParams.set('since', params.since);
    if (params.min_stars) queryParams.set('min_stars', params.min_stars);
    queryParams.set('refresh', 'true');

    const response = await fetch(`${API_BASE}/api/trending?${queryParams}`);
    return await response.json();
}

async function analyzeRepo(repoName) {
    const response = await fetch(`${API_BASE}/api/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ repo_name: repoName })
    });
    return await response.json();
}

async function cloneRepo(repoName, repoUrl) {
    const response = await fetch(`${API_BASE}/api/clone`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ repo_name: repoName, repo_url: repoUrl })
    });
    return await response.json();
}

// ============ Task Management ============

function showNewTaskModal() {
    document.getElementById('new-task-modal').classList.remove('hidden');
    updateTaskForm();
}

function closeNewTaskModal() {
    document.getElementById('new-task-modal').classList.add('hidden');
}

function updateTaskForm() {
    const taskType = document.getElementById('task-type').value;
    const paramsDiv = document.getElementById('task-params');

    let html = '';

    if (taskType === 'fetch') {
        html = `
      <div class="form-group">
        <label>Language (optional)</label>
        <select id="param-language">
          <option value="">Any Language</option>
          <option value="python">Python</option>
          <option value="javascript">JavaScript</option>
          <option value="typescript">TypeScript</option>
          <option value="rust">Rust</option>
          <option value="go">Go</option>
        </select>
      </div>
      <div class="form-group">
        <label>Time Period</label>
        <select id="param-since">
          <option value="daily">Today</option>
          <option value="weekly">This Week</option>
          <option value="monthly">This Month</option>
        </select>
      </div>
      <div class="form-group">
        <label>Minimum Stars</label>
        <input type="number" id="param-min-stars" value="100" min="0">
      </div>
      <div class="form-group">
        <label>Max Results</label>
        <input type="number" id="param-limit" value="10" min="1" max="25">
      </div>
    `;
    } else if (taskType === 'analyze' || taskType === 'clone') {
        html = `
      <div class="form-group">
        <label>Repository (owner/name)</label>
        <input type="text" id="param-repo" placeholder="e.g., langchain-ai/langchain">
      </div>
    `;
    } else if (taskType === 'auto') {
        html = `
      <div class="form-group">
        <label>Criteria/Prompt</label>
        <input type="text" id="param-criteria" placeholder="e.g., Find AI agent repos with >500 stars">
      </div>
      <div class="form-group">
        <label>
          <input type="checkbox" id="param-auto-clone" checked>
          Auto-clone matching repos
        </label>
      </div>
    `;
    }

    paramsDiv.innerHTML = html;
}

function createTask() {
    const taskType = document.getElementById('task-type').value;
    const autoExecute = document.getElementById('auto-execute').checked;

    const task = {
        id: taskIdCounter++,
        type: taskType,
        typeName: TASK_TYPES[taskType].name,
        icon: TASK_TYPES[taskType].icon,
        status: 'pending',
        params: {},
        autoExecute,
        createdAt: new Date().toISOString()
    };

    // Collect params based on type
    if (taskType === 'fetch') {
        task.params = {
            language: document.getElementById('param-language')?.value || '',
            since: document.getElementById('param-since')?.value || 'daily',
            min_stars: document.getElementById('param-min-stars')?.value || 0,
            limit: document.getElementById('param-limit')?.value || 10
        };
        task.name = `Fetch ${task.params.language || 'all'} trending`;
    } else if (taskType === 'analyze') {
        task.params = {
            repo_name: document.getElementById('param-repo')?.value || ''
        };
        task.name = `Analyze ${task.params.repo_name}`;
    } else if (taskType === 'clone') {
        task.params = {
            repo_name: document.getElementById('param-repo')?.value || ''
        };
        task.name = `Clone ${task.params.repo_name}`;
    } else if (taskType === 'auto') {
        task.params = {
            criteria: document.getElementById('param-criteria')?.value || '',
            auto_clone: document.getElementById('param-auto-clone')?.checked || false
        };
        task.name = `Auto-discover: ${task.params.criteria.substring(0, 30)}...`;
    }

    taskQueue.push(task);
    renderTaskQueue();
    closeNewTaskModal();
    logEntry(`[Task] Created: ${task.name}`, 'info');

    // Auto-run if no current task
    if (!currentTask) {
        runNextTask();
    }

    showToast('Task created!', 'success');
}

function renderTaskQueue() {
    const container = document.getElementById('task-queue');

    if (taskQueue.length === 0) {
        container.innerHTML = `
      <div class="empty-task" style="padding: 20px;">
        <p class="empty-text">No tasks in queue</p>
      </div>
    `;
        return;
    }

    container.innerHTML = taskQueue.map(task => `
    <div class="task-item ${task.status}" data-task-id="${task.id}">
      <div class="task-item-header">
        <span class="task-type">${task.icon} ${task.typeName}</span>
        <span class="task-status">${task.status}</span>
      </div>
      <div class="task-name">${task.name}</div>
    </div>
  `).join('');
}

async function runNextTask() {
    if (taskQueue.length === 0) {
        currentTask = null;
        renderCurrentTask();
        return;
    }

    const task = taskQueue.find(t => t.status === 'pending');
    if (!task) {
        currentTask = null;
        renderCurrentTask();
        return;
    }

    currentTask = task;
    task.status = 'running';
    renderTaskQueue();
    renderCurrentTask();

    logEntry(`[Task] Starting: ${task.name}`, 'action');

    try {
        await executeTask(task);
        task.status = 'completed';
        logEntry(`[Task] Completed: ${task.name}`, 'success');
    } catch (error) {
        task.status = 'failed';
        task.error = error.message;
        logEntry(`[Task] Failed: ${task.name} - ${error.message}`, 'error');
    }

    renderTaskQueue();
    renderCurrentTask();

    // Run next task
    setTimeout(runNextTask, 1000);
}

async function executeTask(task) {
    switch (task.type) {
        case 'fetch':
            await executeFetchTask(task);
            break;
        case 'analyze':
            await executeAnalyzeTask(task);
            break;
        case 'clone':
            await executeCloneTask(task);
            break;
        case 'auto':
            await executeAutoTask(task);
            break;
    }
}

async function executeFetchTask(task) {
    logEntry(`[Fetch] Getting trending repos...`, 'info');

    const data = await fetchTrendingRepos(task.params);
    const repos = data.repos || [];

    logEntry(`[Fetch] Found ${repos.length} repos`, 'success');

    // Update results panel
    const trendingResults = document.getElementById('trending-results');
    trendingResults.innerHTML = repos.slice(0, 10).map(repo => `
    <div class="result-item">
      <a href="${repo.url}" target="_blank">${repo.name}</a>
      <span style="color: var(--text-muted); font-size: 0.7rem;">
        ⭐ ${repo.total_stars} | ${repo.interest_level || 'medium'}
      </span>
    </div>
  `).join('');

    // Auto-analyze top repos if AI-mode
    if (task.autoExecute && repos.length > 0) {
        const topRepo = repos[0];
        logEntry(`[Auto] Analyzing top repo: ${topRepo.name}`, 'action');

        const analysis = await analyzeRepo(topRepo.name);
        logEntry(`[Analysis] ${topRepo.name}: ${analysis.summary?.category || 'unknown'}`, 'info');

        updateAnalysisResults(topRepo.name, analysis);
    }

    task.result = { repos_found: repos.length, repos };
}

async function executeAnalyzeTask(task) {
    const repoName = task.params.repo_name;
    logEntry(`[Analyze] Analyzing ${repoName}...`, 'info');

    const analysis = await analyzeRepo(repoName);

    logEntry(`[Analysis] Complete: ${analysis.summary?.category || 'unknown'} (${analysis.interest_score * 100}% match)`, 'success');

    updateAnalysisResults(repoName, analysis);
    task.result = analysis;
}

async function executeCloneTask(task) {
    const repoName = task.params.repo_name;
    const repoUrl = `https://github.com/${repoName}`;

    logEntry(`[Clone] Cloning ${repoName}...`, 'info');

    const result = await cloneRepo(repoName, repoUrl);

    if (result.status === 'success') {
        logEntry(`[Clone] Success! Path: ${result.path}`, 'success');
        updateClonedResults(repoName, result);
    } else {
        throw new Error(result.error || 'Clone failed');
    }

    task.result = result;
}

async function executeAutoTask(task) {
    logEntry(`[Auto] Starting AI discovery: ${task.params.criteria}`, 'info');

    // Fetch trending first
    const data = await fetchTrendingRepos({ min_stars: 100 });
    const repos = data.repos || [];

    logEntry(`[Auto] Fetched ${repos.length} repos, analyzing...`, 'info');

    // Filter by criteria (simple keyword match for now)
    const keywords = task.params.criteria.toLowerCase().split(' ');
    const matching = repos.filter(repo => {
        const text = `${repo.name} ${repo.description || ''}`.toLowerCase();
        return keywords.some(kw => text.includes(kw)) &&
            (repo.interest_score || 0.5) >= 0.5;
    });

    logEntry(`[Auto] Found ${matching.length} matching repos`, 'success');

    // Update trending results
    const trendingResults = document.getElementById('trending-results');
    trendingResults.innerHTML = matching.slice(0, 5).map(repo => `
    <div class="result-item">
      <a href="${repo.url}" target="_blank">${repo.name}</a>
      <span style="color: var(--accent-primary); font-size: 0.7rem;">
        ${Math.round((repo.interest_score || 0.5) * 100)}% match
      </span>
    </div>
  `).join('');

    // Auto-clone if enabled
    if (task.params.auto_clone && matching.length > 0) {
        const topMatch = matching[0];
        logEntry(`[Auto-Clone] Cloning top match: ${topMatch.name}`, 'action');

        const result = await cloneRepo(topMatch.name, topMatch.url);
        if (result.status === 'success') {
            logEntry(`[Auto-Clone] Success! ${topMatch.name}`, 'success');
            updateClonedResults(topMatch.name, result);
        }
    }

    task.result = { matching: matching.length, repos: matching };
}

function renderCurrentTask() {
    const container = document.getElementById('current-task');
    const statusEl = document.getElementById('current-task-status');

    if (!currentTask) {
        container.innerHTML = `
      <div class="empty-task">
        <span class="empty-icon">💤</span>
        <h3>No Active Task</h3>
        <p>Create a new task or select from queue</p>
      </div>
    `;
        statusEl.textContent = 'Idle';
        return;
    }

    statusEl.textContent = currentTask.status.toUpperCase();

    container.innerHTML = `
    <div class="task-detail">
      <h3>${currentTask.icon} ${currentTask.name}</h3>
      <div class="task-params">
        ${Object.entries(currentTask.params).map(([key, value]) => `
          <div class="param-item">
            <div class="param-label">${key}</div>
            <div class="param-value">${value || 'any'}</div>
          </div>
        `).join('')}
      </div>
      <p style="color: var(--text-secondary); font-size: 0.8rem;">
        Status: <span style="color: var(--accent-${currentTask.status === 'running' ? 'secondary' : 'primary'})">${currentTask.status}</span>
      </p>
    </div>
  `;
}

// ============ Results Updates ============

function updateAnalysisResults(repoName, analysis) {
    const container = document.getElementById('analysis-results');
    const existing = container.querySelector('.empty-text');
    if (existing) container.innerHTML = '';

    container.innerHTML += `
    <div class="result-item">
      <strong>${repoName}</strong><br>
      <span style="font-size: 0.75rem;">
        ${analysis.summary?.category || 'unknown'} | 
        ${Math.round(analysis.interest_score * 100)}% match
      </span>
    </div>
  `;
}

function updateClonedResults(repoName, result) {
    const container = document.getElementById('cloned-results');
    const existing = container.querySelector('.empty-text');
    if (existing) container.innerHTML = '';

    container.innerHTML += `
    <div class="result-item">
      <strong>${repoName}</strong><br>
      <span style="font-size: 0.75rem; color: var(--accent-primary);">
        ✓ ${result.project_type} | ${result.size_mb}MB
      </span>
    </div>
  `;
}

// ============ Logging ============

function logEntry(message, type = 'info') {
    const log = document.getElementById('output-log');
    const entry = document.createElement('div');
    entry.className = `log-entry ${type}`;

    const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    entry.textContent = `[${time}] ${message}`;

    log.appendChild(entry);
    log.scrollTop = log.scrollHeight;
}

function clearLog() {
    document.getElementById('output-log').innerHTML =
        '<div class="log-entry info">[System] Log cleared.</div>';
}

// ============ Toast ============

function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `<span>${message}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
        toast.remove();
    }, 3000);
}

// ============ Initialize ============

document.addEventListener('DOMContentLoaded', () => {
    checkOllama();
    renderTaskQueue();
    renderCurrentTask();

    // Check Ollama status every 30 seconds
    setInterval(checkOllama, 30000);
});
