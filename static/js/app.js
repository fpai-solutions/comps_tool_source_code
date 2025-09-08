// FPAI Comps Tool JavaScript
let form, spinner, submitText, errorMsg, resultsSection, summaryCards, compsTable, recommendationsList, downloadPdfBtn, downloadCsvBtn;
let currentRunId = null;
let priceChart = null;
let ppsfChart = null;

// Initialize DOM elements when page loads
function initializeElements() {
    form = document.getElementById('analysisForm');
    spinner = document.getElementById('loadingSpinner');
    submitText = document.getElementById('submitText');
    errorMsg = document.getElementById('errorMsg');
    resultsSection = document.getElementById('resultsSection');
    summaryCards = document.getElementById('summaryCards');
    compsTable = document.getElementById('compsTable');
    recommendationsList = document.getElementById('recommendationsList');
    downloadPdfBtn = document.getElementById('downloadPdfBtn');
    downloadCsvBtn = document.getElementById('downloadCsvBtn');
    
    // Debug element initialization
    console.log('Element initialization check:', {
        form: !!form,
        spinner: !!spinner,
        submitText: !!submitText,
        errorMsg: !!errorMsg,
        resultsSection: !!resultsSection,
        summaryCards: !!summaryCards,
        compsTable: !!compsTable,
        recommendationsList: !!recommendationsList,
        downloadPdfBtn: !!downloadPdfBtn,
        downloadCsvBtn: !!downloadCsvBtn
    });
}

function setFormDisabled(disabled) {
    if (!form) return;
    Array.from(form.elements).forEach(el => el.disabled = disabled);
    if (disabled) {
        if (submitText) submitText.style.display = 'none';
        if (spinner) spinner.style.display = 'inline-block';
    } else {
        if (submitText) submitText.style.display = 'inline';
        if (spinner) spinner.style.display = 'none';
    }
}

function showProgress() {
    const progressContainer = document.getElementById('progressContainer');
    if (progressContainer) progressContainer.style.display = 'block';
    if (resultsSection) resultsSection.style.display = 'none';
}

function hideProgress() {
    const progressContainer = document.getElementById('progressContainer');
    if (progressContainer) progressContainer.style.display = 'none';
}

function updateProgress(emoji, message, subtitle) {
    const loadingEmoji = document.querySelector('.loading-emoji');
    const loadingMessage = document.querySelector('.loading-message');
    const loadingSubtitle = document.getElementById('progressSubtitle');
    
    if (loadingEmoji) loadingEmoji.textContent = emoji;
    if (loadingMessage) loadingMessage.textContent = message;
    if (subtitle && loadingSubtitle) {
        loadingSubtitle.textContent = subtitle;
    }
}

function displayResults(data) {
    console.log('displayResults called with data:', data);
    
    // Simple test - just show a basic message first
    if (resultsSection) {
        resultsSection.innerHTML = '<div class="alert alert-success">Analysis completed! Check console for details.</div>';
        resultsSection.style.display = 'block';
        resultsSection.style.visibility = 'visible';
        resultsSection.style.opacity = '1';
    }
    
    // Try to display the actual results
    try {
        displaySummaryCards(data);
        displayCharts(data.charts_data);
        displayCompsTable(data.listing, data.comps);
        displayRecommendations(data.recommendations, data.comps);
    } catch (error) {
        console.error('Error displaying results:', error);
        if (resultsSection) {
            resultsSection.innerHTML = '<div class="alert alert-danger">Error displaying results: ' + error.message + '</div>';
        }
    }
}

function displaySummaryCards(data) {
    if (!summaryCards) return;
    
    const metrics = data.metrics || {};
    const listing = data.listing || {};
    const listingPrice = listing.price || 0;
    const avgCompPrice = metrics.avg_comp_price || 0;
    const priceDiffPct = metrics.price_diff_pct || 0;
    const compsCount = metrics.comps_count || 0;
    
    summaryCards.innerHTML = `
        <div class="summary-card">
            <h5>Current Price</h5>
            <p class="price-highlight">$${listingPrice.toLocaleString()}</p>
        </div>
        <div class="summary-card">
            <h5>Avg Comp Price</h5>
            <p class="price-highlight">$${Math.round(avgCompPrice).toLocaleString()}</p>
        </div>
        <div class="summary-card">
            <h5>Price Difference</h5>
            <p class="metric-value ${priceDiffPct > 0 ? 'text-danger' : 'text-success'}">
                ${priceDiffPct > 0 ? '+' : ''}${priceDiffPct.toFixed(1)}%
            </p>
            <p class="metric-label">vs Market Average</p>
        </div>
        <div class="summary-card">
            <h5>Comps Found</h5>
            <p class="metric-value">${compsCount}</p>
            <p class="metric-label">Properties Analyzed</p>
        </div>
    `;
}

function displayCharts(chartsData) {
    console.log('Displaying charts with data:', chartsData);
    
    // Destroy existing charts
    if (priceChart) priceChart.destroy();
    if (ppsfChart) ppsfChart.destroy();
    
    // Ensure we have valid chart data
    const priceData = chartsData?.price_comparison || { labels: ['Listing'], data: [0] };
    const ppsfData = chartsData?.ppsf_comparison || { labels: ['Listing'], data: [0] };
    
    console.log('Price data:', priceData);
    console.log('PPSF data:', ppsfData);
    
    // Check if chart elements exist
    const priceChartEl = document.getElementById('priceChart');
    const ppsfChartEl = document.getElementById('ppsfChart');
    console.log('Chart elements:', { priceChartEl, ppsfChartEl });
    
    if (!priceChartEl || !ppsfChartEl) {
        console.error('Chart elements not found!');
        return;
    }
    
    // Price comparison chart
    const priceCtx = document.getElementById('priceChart').getContext('2d');
    priceChart = new Chart(priceCtx, {
        type: 'bar',
        data: {
            labels: priceData.labels,
            datasets: [{
                label: 'Price ($)',
                data: priceData.data,
                backgroundColor: [
                    'rgba(0, 123, 255, 0.8)',
                    ...priceData.labels.slice(1).map(() => 'rgba(108, 117, 125, 0.6)')
                ],
                borderColor: [
                    'rgba(0, 123, 255, 1)',
                    ...priceData.labels.slice(1).map(() => 'rgba(108, 117, 125, 1)')
                ],
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return '$' + value.toLocaleString();
                        }
                    }
                }
            },
            plugins: {
                legend: {
                    display: false
                }
            }
        }
    });
    
    // PPSF comparison chart
    const ppsfCtx = document.getElementById('ppsfChart').getContext('2d');
    ppsfChart = new Chart(ppsfCtx, {
        type: 'bar',
        data: {
            labels: ppsfData.labels,
            datasets: [{
                label: 'Price per Sqft ($)',
                data: ppsfData.data,
                backgroundColor: [
                    'rgba(40, 167, 69, 0.8)',
                    ...ppsfData.labels.slice(1).map(() => 'rgba(108, 117, 125, 0.6)')
                ],
                borderColor: [
                    'rgba(40, 167, 69, 1)',
                    ...ppsfData.labels.slice(1).map(() => 'rgba(108, 117, 125, 1)')
                ],
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return '$' + value.toLocaleString();
                        }
                    }
                }
            },
            plugins: {
                legend: {
                    display: false
                }
            }
        }
    });
}

function displayCompsTable(listing, comps) {
    console.log('Displaying comps table with:', { listing, comps });
    
    if (!compsTable) {
        console.error('compsTable element not found!');
        return;
    }
    
    const tbody = compsTable.querySelector('tbody');
    if (!tbody) {
        console.error('tbody element not found!');
        return;
    }
    
    tbody.innerHTML = '';
    
    // Safely get listing values
    const listingPrice = listing?.price || 0;
    const listingBeds = listing?.beds || 'N/A';
    const listingBaths = listing?.baths || 'N/A';
    const listingSqft = listing?.sqft || 'N/A';
    const listingPpsf = listing?.ppsf || 0;
    const listingAddress = listing?.address || 'Current Property';
    
    // Add listing row
    const listingRow = `
        <tr style="background-color: #f8f9fa;">
            <td><strong>Listing</strong></td>
            <td><strong>$${listingPrice.toLocaleString()}</strong></td>
            <td><strong>${listingBeds}</strong></td>
            <td><strong>${listingBaths}</strong></td>
            <td><strong>${listingSqft}</strong></td>
            <td><strong>$${listingPpsf.toLocaleString()}</strong></td>
            <td><strong>${listingAddress}</strong></td>
        </tr>
    `;
    tbody.insertAdjacentHTML('beforeend', listingRow);
    
    // Add comp rows
    comps.forEach((comp, index) => {
        const compPrice = comp?.price || 0;
        const compBeds = comp?.beds || 'N/A';
        const compBaths = comp?.baths || 'N/A';
        const compSqft = comp?.sqft || 'N/A';
        const compPpsf = comp?.ppsf || 0;
        const compAddress = comp?.address || 'N/A';
        
        const compRow = `
            <tr>
                <td>Comp ${index + 1}</td>
                <td>$${compPrice.toLocaleString()}</td>
                <td>${compBeds}</td>
                <td>${compBaths}</td>
                <td>${compSqft}</td>
                <td>$${compPpsf.toLocaleString()}</td>
                <td>${compAddress}</td>
            </tr>
        `;
        tbody.insertAdjacentHTML('beforeend', compRow);
    });
}

function displayRecommendations(recommendations, comps = []) {
    console.log('Displaying recommendations with:', { recommendations, comps });
    
    if (!recommendationsList) {
        console.error('recommendationsList element not found!');
        return;
    }
    
    recommendationsList.innerHTML = '';
    
    // Display the narrative analysis
    if (recommendations && recommendations.length > 0) {
        const analysisText = recommendations[0]; // Get the narrative analysis
        const analysisItem = `
            <div class="recommendation-item">
                <div style="line-height: 1.8; font-size: 16px; color: #2d3748;">
                    ${analysisText.replace(/\n/g, '<br>')}
                </div>
            </div>
        `;
        recommendationsList.insertAdjacentHTML('beforeend', analysisItem);
    }
    
    // Add competitor links section if we have comps
    if (comps && comps.length > 0) {
        const competitorSection = `
            <div class="recommendation-item" style="margin-top: 20px;">
                <h5 style="margin-bottom: 15px; color: #007bff;">Competitor Properties</h5>
                <div class="competitor-links">
                    ${comps.map((comp, index) => `
                        <div class="competitor-link-item" style="margin-bottom: 10px;">
                            <a href="https://www.redfin.com/search?location=${encodeURIComponent(comp.address)}" 
                               target="_blank" 
                               class="btn btn-outline-primary btn-sm"
                               style="text-decoration: none; margin-right: 10px;">
                                Comp ${index + 1}: ${comp.address}
                            </a>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
        recommendationsList.insertAdjacentHTML('beforeend', competitorSection);
    }
}

async function runAnalysis() {
    setFormDisabled(true);
    if (errorMsg) errorMsg.classList.add('d-none');
    
    showProgress();
    updateProgress('🏠', 'Analyzing property...', 'Gathering listing details and market data.');
    
    try {
        const formData = {
            mode: document.getElementById('mode').value,
            listing_url: document.getElementById('listing_url').value,
            filters: {
                zip: '',
                radius_miles: 1,
                beds: '',
                baths: '',
                sqft_min: '',
                sqft_max: ''
            }
        };
        
        console.log('Sending request to /analyze...');
        
        // Create an AbortController for timeout
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 600000); // 10 minute timeout
        
        const response = await fetch('/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(formData),
            signal: controller.signal
        });
        
        clearTimeout(timeoutId);
        
        console.log('Response received:', response.status, response.statusText);
        
        if (!response.ok) {
            const errorText = await response.text();
            console.error('Response error:', errorText);
            throw new Error(`Failed to run analysis: ${response.status} ${response.statusText}`);
        }
        
        const data = await response.json();
        console.log('Data received:', data);
        console.log('Data structure check:', {
            success: data.success,
            hasRunId: !!data.run_id,
            hasSummary: !!data.summary,
            hasRecommendations: !!data.recommendations,
            hasChartsData: !!data.charts_data,
            hasMetrics: !!data.metrics,
            hasListing: !!data.listing,
            hasComps: !!data.comps
        });
        
        if (!data.success) {
            throw new Error(data.error || 'Analysis failed.');
        }
        
        currentRunId = data.run_id;
        console.log('About to display results...');
        displayResults(data);
        console.log('Results displayed');
        
        // Hide progress after a short delay
        setTimeout(() => {
            hideProgress();
        }, 2000);
        
    } catch (err) {
        hideProgress();
        console.error('Analysis error:', err);
        
        let errorMessage = err.message;
        if (err.name === 'AbortError') {
            errorMessage = 'Analysis timed out. Please try again.';
        } else if (err.message.includes('Failed to fetch')) {
            errorMessage = 'Network error. Please check your connection and try again.';
        }
        
        if (errorMsg) {
            errorMsg.textContent = errorMessage;
            errorMsg.classList.remove('d-none');
        }
    } finally {
        setFormDisabled(false);
    }
}

// Set up event listeners
function setupEventListeners() {
    if (form) {
        form.onsubmit = async (e) => {
            e.preventDefault();
            await runAnalysis();
        };
    }

    if (downloadPdfBtn) {
        downloadPdfBtn.onclick = () => {
            if (currentRunId) {
                window.open(`/export/pdf?run_id=${currentRunId}`, '_blank');
            }
        };
    }

    if (downloadCsvBtn) {
        downloadCsvBtn.onclick = () => {
            if (currentRunId) {
                window.open(`/export/csv?run_id=${currentRunId}`, '_blank');
            }
        };
    }
}

// Initialize everything when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    console.log('FPAI Comps Tool initializing...');
    initializeElements();
    setupEventListeners();
    console.log('FPAI Comps Tool initialized successfully');
});
