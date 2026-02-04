import { formatDistanceToNow } from 'date-fns';

const HISTORY_FILE = 'C:/github-trending-workspace/history.json';

let allHistory = [];
let filteredHistory = [];

// Load history data
async function loadHistory() {
  try {
    const response = await fetch(HISTORY_FILE);
    allHistory = await response.json();
    filteredHistory = allHistory;
    renderDashboard();
  } catch (error) {
    console.error('Failed to load history:', error);
    document.getElementById('history-container').innerHTML = `
      <div class="bg-yellow-50 border border-yellow-200 rounded-lg p-6 text-center">
        <p class="text-yellow-800">
          No history found. Run the agent to start tracking deployments!
        </p>
      </div>
    `;
  }
}

// Calculate stats
function calculateStats() {
  const total = allHistory.length;
  const successful = allHistory.filter(e => e.status === 'success').length;
  const failed = allHistory.filter(e => e.status === 'error').length;
  const pending = allHistory.filter(e => e.status === 'pending').length;
  const successRate = total > 0 ? ((successful / total) * 100).toFixed(1) : 0;

  return { total, successful, failed, pending, successRate };
}

// Render stats cards
function renderStats() {
  const stats = calculateStats();
  const statsGrid = document.getElementById('stats-grid');

  statsGrid.innerHTML = `
    <div class="stat-card">
      <div class="flex items-center justify-between">
        <div>
          <p class="text-sm text-gray-500">Total Deployments</p>
          <p class="text-3xl font-bold text-gray-900 mt-1">${stats.total}</p>
        </div>
        <div class="text-4xl">📊</div>
      </div>
    </div>

    <div class="stat-card">
      <div class="flex items-center justify-between">
        <div>
          <p class="text-sm text-gray-500">Successful</p>
          <p class="text-3xl font-bold text-success mt-1">${stats.successful}</p>
        </div>
        <div class="text-4xl">✅</div>
      </div>
    </div>

    <div class="stat-card">
      <div class="flex items-center justify-between">
        <div>
          <p class="text-sm text-gray-500">Failed</p>
          <p class="text-3xl font-bold text-error mt-1">${stats.failed}</p>
        </div>
        <div class="text-4xl">❌</div>
      </div>
    </div>

    <div class="stat-card">
      <div class="flex items-center justify-between">
        <div>
          <p class="text-sm text-gray-500">Success Rate</p>
          <p class="text-3xl font-bold text-primary mt-1">${stats.successRate}%</p>
        </div>
        <div class="text-4xl">📈</div>
      </div>
    </div>
  `;
}

// Render history entries
function renderHistory() {
  const container = document.getElementById('history-container');

  if (filteredHistory.length === 0) {
    container.innerHTML = `
      <div class="bg-gray-50 border border-gray-200 rounded-lg p-6 text-center">
        <p class="text-gray-500">No results match your filters</p>
      </div>
    `;
    return;
  }

  container.innerHTML = filteredHistory.map(entry => {
    const statusClass = entry.status === 'success' ? 'success-card' : 
                       entry.status === 'error' ? 'error-card' : 'pending-card';
    const badgeClass = `badge badge-${entry.status}`;
    const timeAgo = formatDistanceToNow(new Date(entry.timestamp), { addSuffix: true });

    return `
      <div class="history-card ${statusClass}">
        <div class="flex items-start justify-between mb-4">
          <div class="flex-1">
            <div class="flex items-center gap-3">
              <h3 class="text-lg font-semibold text-gray-900">${entry.repoName}</h3>
              <span class="${badgeClass}">${entry.status.toUpperCase()}</span>
              <span class="badge bg-gray-100 text-gray-700">${entry.method}</span>
            </div>
            <p class="text-sm text-gray-500 mt-1">${timeAgo}</p>
          </div>
          ${entry.port ? `<div class="text-sm font-medium text-gray-700">Port: ${entry.port}</div>` : ''}
        </div>

        ${entry.errors.length > 0 ? `
          <div class="bg-red-50 border border-red-200 rounded-lg p-4 mb-4">
            <h4 class="font-medium text-red-900 mb-2">Errors:</h4>
            ${entry.errors.map(err => `
              <div class="mb-3">
                <p class="text-sm text-red-800"><strong>${err.phase}:</strong> ${err.message}</p>
                <p class="text-xs text-red-600 mt-1">💡 ${err.suggestion}</p>
              </div>
            `).join('')}
          </div>
        ` : ''}

        ${entry.logs.length > 0 ? `
          <details class="mt-4">
            <summary class="cursor-pointer text-sm font-medium text-gray-700 hover:text-primary">
              View Logs (${entry.logs.length} entries)
            </summary>
            <div class="mt-3 bg-gray-50 rounded-lg p-4 max-h-64 overflow-y-auto">
              ${entry.logs.map(log => `
                <div class="text-xs font-mono mb-2">
                  <span class="text-gray-500">[${log.phase}]</span>
                  <span class="text-gray-700">${log.message}</span>
                </div>
              `).join('')}
            </div>
          </details>
        ` : ''}
      </div>
    `;
  }).join('');
}

// Filter history
window.filterHistory = function() {
  const status = document.getElementById('status-filter').value;
  const search = document.getElementById('search-input').value.toLowerCase();

  filteredHistory = allHistory.filter(entry => {
    const matchesStatus = status === 'all' || entry.status === status;
    const matchesSearch = !search || entry.repoName.toLowerCase().includes(search);
    return matchesStatus && matchesSearch;
  });

  renderHistory();
};

// Refresh data
window.refreshData = function() {
  loadHistory();
};

// Run agent
window.runAgent = function() {
  alert('To run the agent, use:\ncd C:\\github-trending-agent\\mcp-server\nnpm start\n\nOr ask Claude to run it for you!');
};

// Render dashboard
function renderDashboard() {
  renderStats();
  renderHistory();
}

// Initialize
loadHistory();

// Auto-refresh every 30 seconds
setInterval(loadHistory, 30000);
