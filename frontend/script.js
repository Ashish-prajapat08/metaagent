// Configuration
const API_URL = 'http://localhost:8000';

// Example prompts
const EXAMPLES = [
    "Create an appointment booking bot that checks availability via API and sends SMS confirmation",
    "Build a FAQ support bot that searches our knowledge base and answers customer questions",
    "Make a restaurant reservation bot that checks table availability and collects party size",
    "Create a support ticket bot that helps users report issues and tracks their tickets"
];

// Store generated agent
let currentAgent = null;

/**
 * Load example prompt
 */
function loadExample(index) {
    const prompt = EXAMPLES[index];
    document.getElementById('prompt').value = prompt;
}

/**
 * Generate agent from prompt
 */
async function generateAgent() {
    const prompt = document.getElementById('prompt').value.trim();
    const useApi = document.getElementById('useApi').checked;

    // Validation
    if (!prompt) {
        showError('Please enter a prompt');
        return;
    }

    // Hide error
    hideError();

    // Show loading state
    showLoading();

    // Disable button
    const btn = document.querySelector('.btn-primary');
    btn.disabled = true;
    document.getElementById('generateBtnText').innerHTML = '<span class="spinner-small"></span> Generating...';

    try {
        // Call API
        const response = await fetch(`${API_URL}/generate`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                prompt: prompt,
                use_api: useApi
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to generate agent');
        }

        const agent = await response.json();
        currentAgent = agent;

        // Display output
        displayOutput(agent);

    } catch (error) {
        console.error('Error:', error);
        showError(error.message || 'Failed to generate agent. Is the server running?');
        hideLoading();
    } finally {
        // Re-enable button
        btn.disabled = false;
        document.getElementById('generateBtnText').textContent = '✨ Generate Agent';
    }
}

/**
 * Show loading state
 */
function showLoading() {
    document.getElementById('emptyState').style.display = 'none';
    document.getElementById('loadingState').style.display = 'flex';
    document.getElementById('outputContent').style.display = 'none';
}

/**
 * Hide loading state
 */
function hideLoading() {
    document.getElementById('loadingState').style.display = 'none';
}

/**
 * Display generated agent output
 */
function displayOutput(agent) {
    hideLoading();
    
    document.getElementById('emptyState').style.display = 'none';
    document.getElementById('outputContent').style.display = 'block';

    // Display summary
    const summaryHTML = `
        <div class="summary-item">
            <span class="summary-label">Agent Name</span>
            <span class="summary-value">${agent.agent_name || 'N/A'}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Intent</span>
            <span class="summary-value">${agent.intent || 'N/A'}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Functions</span>
            <span class="summary-value">${agent.functions?.length || 0}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Flow Steps</span>
            <span class="summary-value">${agent.conversation_flow?.length || 0}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Persona</span>
            <span class="summary-value">${agent.persona || 'N/A'}</span>
        </div>
        <div class="summary-item">
            <span class="summary-label">Language</span>
            <span class="summary-value">${agent.language || 'English'}</span>
        </div>
    `;
    document.getElementById('summaryGrid').innerHTML = summaryHTML;

    // Display JSON
    const jsonString = JSON.stringify(agent, null, 2);
    document.getElementById('jsonOutput').textContent = jsonString;
}

/**
 * Copy JSON to clipboard
 */
async function copyJSON() {
    if (!currentAgent) return;

    const jsonString = JSON.stringify(currentAgent, null, 2);
    
    try {
        await navigator.clipboard.writeText(jsonString);
        
        // Update button text
        const btn = document.getElementById('copyBtnText');
        const originalText = btn.textContent;
        btn.textContent = '✓ Copied!';
        btn.style.color = '#48bb78';
        
        setTimeout(() => {
            btn.textContent = originalText;
            btn.style.color = '';
        }, 2000);
    } catch (error) {
        showError('Failed to copy to clipboard');
    }
}

/**
 * Download JSON file
 */
function downloadJSON() {
    if (!currentAgent) return;

    const jsonString = JSON.stringify(currentAgent, null, 2);
    const blob = new Blob([jsonString], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    
    const link = document.createElement('a');
    link.href = url;
    link.download = `${currentAgent.agent_name?.replace(/\s+/g, '_') || 'agent'}.json`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    URL.revokeObjectURL(url);
}

/**
 * Clear all inputs and outputs
 */
function clearAll() {
    // Clear input
    document.getElementById('prompt').value = '';
    document.getElementById('useApi').checked = false;
    
    // Clear output
    currentAgent = null;
    hideError();
    document.getElementById('emptyState').style.display = 'flex';
    document.getElementById('loadingState').style.display = 'none';
    document.getElementById('outputContent').style.display = 'none';
}

/**
 * Show error message
 */
function showError(message) {
    const errorBox = document.getElementById('errorBox');
    errorBox.textContent = `⚠️ ${message}`;
    errorBox.style.display = 'block';
}

/**
 * Hide error message
 */
function hideError() {
    document.getElementById('errorBox').style.display = 'none';
}

/**
 * Check server health on page load
 */
async function checkServerHealth() {
    try {
        const response = await fetch(`${API_URL}/health`);
        if (response.ok) {
            console.log('✅ Server is healthy');
        }
    } catch (error) {
        console.warn('⚠️ Server not reachable. Make sure to run: python simple_server.py');
    }
}

// Check server health when page loads
window.addEventListener('load', checkServerHealth);

// Add CSS for small spinner
const style = document.createElement('style');
style.textContent = `
    .spinner-small {
        display: inline-block;
        width: 14px;
        height: 14px;
        border: 2px solid rgba(255, 255, 255, 0.3);
        border-top-color: white;
        border-radius: 50%;
        animation: spin 0.6s linear infinite;
    }
`;
document.head.appendChild(style);