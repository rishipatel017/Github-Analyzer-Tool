// Application State
const state = {
    jobId: null,
    status: 'idle',
    results: null,
    pollInterval: null,
    startTime: null,
    recentAnalyses: JSON.parse(localStorage.getItem('recentAnalyses') || '[]')
};

// API Configuration
const API_BASE_URL = 'http://localhost:8000/api';

// DOM Elements
const elements = {
    form: document.getElementById('analysisForm'),
    repoUrl: document.getElementById('repoUrl'),
    analyzeBtn: document.getElementById('analyzeBtn'),
    progressSection: document.getElementById('progressSection'),
    resultsSection: document.getElementById('resultsSection'),
    progressBar: document.getElementById('progressBar'),
    progressText: document.getElementById('progressText'),
    progressPercent: document.getElementById('progressPercent'),
    jobId: document.getElementById('jobId'),
    status: document.getElementById('status'),
    elapsed: document.getElementById('elapsed'),
    resultsContent: document.getElementById('resultsContent'),
    recentAnalyses: document.getElementById('recentAnalyses')
};

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadRecentAnalyses();
    setupEventListeners();
});

// Event Listeners
function setupEventListeners() {
    elements.form.addEventListener('submit', handleFormSubmit);
}

// Form Submission
async function handleFormSubmit(e) {
    e.preventDefault();
    
    const url = elements.repoUrl.value.trim();
    const modules = getSelectedModules();
    
    if (!url) {
        showError('Please enter a valid GitHub repository URL');
        return;
    }
    
    if (!modules.length) {
        showError('Please select at least one analysis module');
        return;
    }
    
    await startAnalysis(url, modules);
}

// Get Selected Modules
function getSelectedModules() {
    const checkboxes = document.querySelectorAll('input[name="modules"]:checked');
    return Array.from(checkboxes).map(cb => cb.value);
}

// Start Analysis
async function startAnalysis(url, modules) {
    try {
        // Update UI
        setAnalyzingState(true);
        showProgress();
        
        // Start analysis
        const response = await fetch(`${API_BASE_URL}/analyze`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ url, modules })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        state.jobId = data.job_id;
        state.startTime = Date.now();
        
        // Update progress display
        elements.jobId.textContent = data.job_id.substring(0, 8) + '...';
        elements.status.textContent = data.status;
        
        // Start polling for results
        startPolling();
        
    } catch (error) {
        console.error('Error starting analysis:', error);
        showError('Failed to start analysis: ' + error.message);
        setAnalyzingState(false);
        hideProgress();
    }
}

// Poll for Results
function startPolling() {
    state.pollInterval = setInterval(async () => {
        try {
            const response = await fetch(`${API_BASE_URL}/status/${state.jobId}`);
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            updateProgress(data);
            
            if (data.status === 'completed') {
                clearInterval(state.pollInterval);
                await fetchResults();
            } else if (data.status === 'failed') {
                clearInterval(state.pollInterval);
                showError('Analysis failed: ' + (data.message || 'Unknown error'));
                setAnalyzingState(false);
                hideProgress();
            }
            
        } catch (error) {
            console.error('Error polling status:', error);
            clearInterval(state.pollInterval);
            showError('Error checking analysis status');
            setAnalyzingState(false);
            hideProgress();
        }
    }, 2000);
    
    // Update elapsed time
    setInterval(updateElapsedTime, 1000);
}

// Update Progress Display
function updateProgress(data) {
    elements.status.textContent = data.status;
    
    // Update progress bar based on status
    const progressMap = {
        'pending': 10,
        'processing': 50,
        'completed': 100,
        'failed': 0
    };
    
    const progress = progressMap[data.status] || 0;
    elements.progressBar.style.width = `${progress}%`;
    elements.progressPercent.textContent = `${progress}%`;
    
    // Update progress text
    const textMap = {
        'pending': 'Initializing analysis...',
        'processing': 'Analyzing repository...',
        'completed': 'Analysis complete!',
        'failed': 'Analysis failed'
    };
    
    elements.progressText.textContent = textMap[data.status] || 'Processing...';
}

// Update Elapsed Time
function updateElapsedTime() {
    if (!state.startTime) return;
    
    const elapsed = Math.floor((Date.now() - state.startTime) / 1000);
    const minutes = Math.floor(elapsed / 60);
    const seconds = elapsed % 60;
    
    if (minutes > 0) {
        elements.elapsed.textContent = `${minutes}m ${seconds}s`;
    } else {
        elements.elapsed.textContent = `${seconds}s`;
    }
}

// Fetch Results
async function fetchResults() {
    try {
        const response = await fetch(`${API_BASE_URL}/result/${state.jobId}`);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const results = await response.json();
        state.results = results;
        
        displayResults(results);
        saveToRecentAnalyses(results);
        
        setAnalyzingState(false);
        hideProgress();
        showResults();
        
    } catch (error) {
        console.error('Error fetching results:', error);
        showError('Failed to fetch results: ' + error.message);
        setAnalyzingState(false);
        hideProgress();
    }
}

// Display Results
function displayResults(results) {
    const html = `
        ${renderRepositoryInfo(results.repository)}
        ${results.security ? renderSecurityAnalysis(results.security) : ''}
        ${results.activity ? renderActivityAnalysis(results.activity) : ''}
    `;
    
    elements.resultsContent.innerHTML = html;
}

// Render Repository Information
function renderRepositoryInfo(repo) {
    if (!repo || !repo.name) return '';
    
    return `
        <div class="border-l-4 border-purple-500 pl-4">
            <h4 class="text-lg font-semibold mb-3">📊 Repository Information</h4>
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <div class="bg-gray-50 p-4 rounded-lg">
                    <div class="text-2xl font-bold text-purple-600">${repo.stars || 0}</div>
                    <div class="text-sm text-gray-600">Stars</div>
                </div>
                <div class="bg-gray-50 p-4 rounded-lg">
                    <div class="text-2xl font-bold text-blue-600">${repo.forks || 0}</div>
                    <div class="text-sm text-gray-600">Forks</div>
                </div>
                <div class="bg-gray-50 p-4 rounded-lg">
                    <div class="text-2xl font-bold text-green-600">${repo.open_issues || 0}</div>
                    <div class="text-sm text-gray-600">Open Issues</div>
                </div>
                <div class="bg-gray-50 p-4 rounded-lg">
                    <div class="text-2xl font-bold text-orange-600">${repo.language || 'Unknown'}</div>
                    <div class="text-sm text-gray-600">Primary Language</div>
                </div>
            </div>
            
            <div class="mt-4 p-4 bg-gray-50 rounded-lg">
                <h5 class="font-semibold mb-2">Description</h5>
                <p class="text-gray-700">${repo.description || 'No description available'}</p>
                
                <div class="mt-3 grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                    <div>
                        <span class="font-semibold">Created:</span> ${formatDate(repo.created_at)}
                    </div>
                    <div>
                        <span class="font-semibold">Last Updated:</span> ${formatDate(repo.updated_at)}
                    </div>
                    <div>
                        <span class="font-semibold">Size:</span> ${formatFileSize(repo.size)}
                    </div>
                    <div>
                        <span class="font-semibold">License:</span> ${repo.license?.name || 'No license'}
                    </div>
                </div>
            </div>
        </div>
    `;
}

// Render Security Analysis
function renderSecurityAnalysis(security) {
    if (!security) return '';
    
    const riskColors = {
        'low': 'green',
        'medium': 'yellow',
        'high': 'orange',
        'critical': 'red'
    };
    
    const riskColor = riskColors[security.risk_level] || 'gray';
    
    return `
        <div class="border-l-4 border-red-500 pl-4">
            <h4 class="text-lg font-semibold mb-3">🔒 Security Analysis</h4>
            
            <div class="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                <div class="bg-gray-50 p-4 rounded-lg">
                    <div class="text-2xl font-bold text-red-600">${security.secrets_count || 0}</div>
                    <div class="text-sm text-gray-600">Secrets Found</div>
                </div>
                <div class="bg-gray-50 p-4 rounded-lg">
                    <div class="text-2xl font-bold text-${riskColor}-600">${security.security_score || 0}</div>
                    <div class="text-sm text-gray-600">Security Score</div>
                </div>
                <div class="bg-gray-50 p-4 rounded-lg">
                    <div class="text-2xl font-bold text-${riskColor}-600 capitalize">${security.risk_level || 'unknown'}</div>
                    <div class="text-sm text-gray-600">Risk Level</div>
                </div>
            </div>
            
            ${security.secrets_found && security.secrets_found.length > 0 ? `
                <div class="mb-4">
                    <h5 class="font-semibold mb-2 text-red-600">⚠️ Potential Secrets Found:</h5>
                    <div class="space-y-2">
                        ${security.secrets_found.slice(0, 5).map(secret => `
                            <div class="bg-red-50 border border-red-200 p-3 rounded text-sm">
                                <div class="font-semibold">${secret.type}</div>
                                <div class="text-gray-600">File: ${secret.file}:${secret.line}</div>
                                <div class="text-gray-500 font-mono text-xs">${secret.match}</div>
                            </div>
                        `).join('')}
                        ${security.secrets_found.length > 5 ? `<p class="text-sm text-gray-500">... and ${security.secrets_found.length - 5} more</p>` : ''}
                    </div>
                </div>
            ` : ''}
            
            ${security.recommendations && security.recommendations.length > 0 ? `
                <div>
                    <h5 class="font-semibold mb-2">💡 Security Recommendations:</h5>
                    <ul class="list-disc list-inside space-y-1">
                        ${security.recommendations.map(rec => `<li class="text-sm">${rec}</li>`).join('')}
                    </ul>
                </div>
            ` : ''}
        </div>
    `;
}

// Render Activity Analysis
function renderActivityAnalysis(activity) {
    if (!activity) return '';
    
    return `
        <div class="border-l-4 border-green-500 pl-4">
            <h4 class="text-lg font-semibold mb-3">📈 Activity Analysis</h4>
            
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                <div class="bg-gray-50 p-4 rounded-lg">
                    <div class="text-2xl font-bold text-green-600">${activity.bus_factor?.bus_factor || 0}</div>
                    <div class="text-sm text-gray-600">Bus Factor</div>
                </div>
                <div class="bg-gray-50 p-4 rounded-lg">
                    <div class="text-2xl font-bold text-blue-600 capitalize">${activity.community_health?.health_status || 'unknown'}</div>
                    <div class="text-sm text-gray-600">Community Health</div>
                </div>
            </div>
            
            ${activity.activity_metrics ? `
                <div class="mb-4">
                    <h5 class="font-semibold mb-2">Activity Metrics</h5>
                    <div class="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
                        <div class="text-center">
                            <div class="font-bold">${activity.activity_metrics.total_commits || 0}</div>
                            <div class="text-gray-600">Total Commits</div>
                        </div>
                        <div class="text-center">
                            <div class="font-bold">${activity.activity_metrics.total_contributors || 0}</div>
                            <div class="text-gray-600">Contributors</div>
                        </div>
                        <div class="text-center">
                            <div class="font-bold">${activity.activity_metrics.total_issues || 0}</div>
                            <div class="text-gray-600">Issues</div>
                        </div>
                        <div class="text-center">
                            <div class="font-bold capitalize">${activity.activity_metrics.activity_level || 'unknown'}</div>
                            <div class="text-gray-600">Activity Level</div>
                        </div>
                    </div>
                </div>
            ` : ''}
            
            ${activity.community_health?.strengths && activity.community_health.strengths.length > 0 ? `
                <div class="mb-4">
                    <h5 class="font-semibold mb-2 text-green-600">✅ Strengths:</h5>
                    <ul class="list-disc list-inside space-y-1">
                        ${activity.community_health.strengths.map(strength => `<li class="text-sm">${strength}</li>`).join('')}
                    </ul>
                </div>
            ` : ''}
            
            ${activity.community_health?.concerns && activity.community_health.concerns.length > 0 ? `
                <div>
                    <h5 class="font-semibold mb-2 text-orange-600">⚠️ Concerns:</h5>
                    <ul class="list-disc list-inside space-y-1">
                        ${activity.community_health.concerns.map(concern => `<li class="text-sm">${concern}</li>`).join('')}
                    </ul>
                </div>
            ` : ''}
        </div>
    `;
}

// UI State Management
function setAnalyzingState(isAnalyzing) {
    elements.analyzeBtn.disabled = isAnalyzing;
    elements.repoUrl.disabled = isAnalyzing;
    
    if (isAnalyzing) {
        elements.analyzeBtn.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Analyzing...';
        elements.analyzeBtn.classList.add('opacity-50');
    } else {
        elements.analyzeBtn.innerHTML = '<i class="fas fa-play mr-2"></i>Start Analysis';
        elements.analyzeBtn.classList.remove('opacity-50');
    }
}

function showProgress() {
    elements.progressSection.classList.remove('hidden');
    elements.resultsSection.classList.add('hidden');
}

function hideProgress() {
    elements.progressSection.classList.add('hidden');
}

function showResults() {
    elements.resultsSection.classList.remove('hidden');
}

function showError(message) {
    // Create toast notification
    const toast = document.createElement('div');
    toast.className = 'fixed top-4 right-4 bg-red-500 text-white px-6 py-3 rounded-lg shadow-lg z-50';
    toast.innerHTML = `
        <div class="flex items-center">
            <i class="fas fa-exclamation-circle mr-2"></i>
            <span>${message}</span>
        </div>
    `;
    
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.remove();
    }, 5000);
}

// Recent Analyses Management
function saveToRecentAnalyses(results) {
    const analysis = {
        id: results.job_id,
        repository: results.repository.full_name || results.repository.name,
        timestamp: new Date().toISOString(),
        url: elements.repoUrl.value
    };
    
    state.recentAnalyses.unshift(analysis);
    state.recentAnalyses = state.recentAnalyses.slice(0, 10); // Keep only last 10
    
    localStorage.setItem('recentAnalyses', JSON.stringify(state.recentAnalyses));
    loadRecentAnalyses();
}

function loadRecentAnalyses() {
    if (state.recentAnalyses.length === 0) {
        elements.recentAnalyses.innerHTML = '<p class="text-gray-500 text-center py-4">No recent analyses</p>';
        return;
    }
    
    const html = state.recentAnalyses.map(analysis => `
        <div class="flex items-center justify-between p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition cursor-pointer"
             onclick="loadRecentAnalysis('${analysis.id}', '${analysis.url}')">
            <div>
                <div class="font-semibold">${analysis.repository}</div>
                <div class="text-sm text-gray-600">${formatDate(analysis.timestamp)}</div>
            </div>
            <i class="fas fa-arrow-right text-gray-400"></i>
        </div>
    `).join('');
    
    elements.recentAnalyses.innerHTML = html;
}

function loadRecentAnalysis(jobId, url) {
    elements.repoUrl.value = url;
    // In a real implementation, you might want to fetch the cached results
    // For now, just populate the URL
}

// Utility Functions
function formatDate(dateString) {
    if (!dateString) return 'Unknown';
    
    try {
        const date = new Date(dateString);
        return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
    } catch {
        return 'Invalid date';
    }
}

function formatFileSize(sizeInKB) {
    if (!sizeInKB) return '0 KB';
    
    const sizeInMB = sizeInKB / 1024;
    if (sizeInMB > 1) {
        return sizeInMB.toFixed(1) + ' MB';
    }
    return sizeInKB + ' KB';
}

// Export and Share Functions
function exportResults() {
    if (!state.results) {
        showError('No results to export');
        return;
    }
    
    const dataStr = JSON.stringify(state.results, null, 2);
    const dataBlob = new Blob([dataStr], { type: 'application/json' });
    
    const link = document.createElement('a');
    link.href = URL.createObjectURL(dataBlob);
    link.download = `analysis-${state.results.repository.full_name || 'results'}-${Date.now()}.json`;
    link.click();
}

function shareResults() {
    if (!state.results) {
        showError('No results to share');
        return;
    }
    
    const shareUrl = `${window.location.origin}?job=${state.jobId}`;
    
    if (navigator.share) {
        navigator.share({
            title: 'GitHub Repository Analysis',
            text: `Check out this analysis of ${state.results.repository.full_name}`,
            url: shareUrl
        });
    } else {
        // Fallback: copy to clipboard
        navigator.clipboard.writeText(shareUrl).then(() => {
            showError('Share link copied to clipboard!');
        });
    }
}

// Modal Functions
function showDocs() {
    document.getElementById('docsModal').classList.remove('hidden');
}

function showAbout() {
    document.getElementById('aboutModal').classList.remove('hidden');
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.add('hidden');
}

// Reset Form
function resetForm() {
    elements.form.reset();
    state.jobId = null;
    state.results = null;
    state.status = 'idle';
    
    if (state.pollInterval) {
        clearInterval(state.pollInterval);
        state.pollInterval = null;
    }
    
    hideProgress();
    elements.resultsSection.classList.add('hidden');
    setAnalyzingState(false);
}

// Close modals when clicking outside
document.addEventListener('click', (e) => {
    if (e.target.classList.contains('fixed') && e.target.classList.contains('inset-0')) {
        e.target.classList.add('hidden');
    }
});
