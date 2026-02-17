// ========================================
// Semantic Search - Frontend Application
// ========================================

const API_BASE = '';  // Same origin
let currentQuery = '';

// ========================================
// DOM Elements
// ========================================

const searchInput = document.getElementById('searchInput');
const searchButton = document.getElementById('searchButton');
const resultsGrid = document.getElementById('resultsGrid');
const resultsHeader = document.getElementById('resultsHeader');
const searchQuery = document.getElementById('searchQuery');
const loadingState = document.getElementById('loadingState');
const emptyState = document.getElementById('emptyState');
const statsBar = document.getElementById('statsBar');
const totalReviews = document.getElementById('totalReviews');
const searchTime = document.getElementById('searchTime');
const resultsCount = document.getElementById('resultsCount');
const suggestionTags = document.querySelectorAll('.suggestion-tag');

// ========================================
// Initialization
// ========================================

document.addEventListener('DOMContentLoaded', () => {
    loadStats();
    loadRandomReviews();
    setupEventListeners();
});

// ========================================
// Event Listeners
// ========================================

function setupEventListeners() {
    // Search button
    searchButton.addEventListener('click', performSearch);
    
    // Enter key in search input
    searchInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            performSearch();
        }
    });
    
    // Suggestion tags
    suggestionTags.forEach(tag => {
        tag.addEventListener('click', () => {
            const query = tag.getAttribute('data-query');
            searchInput.value = query;
            performSearch();
        });
    });
}

// ========================================
// API Calls
// ========================================

async function loadStats() {
    try {
        const response = await fetch(`${API_BASE}/api/stats`);
        const data = await response.json();
        
        if (data.success) {
            totalReviews.textContent = formatNumber(data.total_reviews);
        }
    } catch (error) {
        console.error('Error loading stats:', error);
        totalReviews.textContent = 'N/A';
    }
}

async function loadRandomReviews() {
    try {
        const response = await fetch(`${API_BASE}/api/random?limit=12`);
        const data = await response.json();
        
        if (data.success && data.results.length > 0) {
            displayResults(data.results, false);
            resultsCount.textContent = data.count;
            searchTime.textContent = '-';
        }
    } catch (error) {
        console.error('Error loading random reviews:', error);
    }
}

async function performSearch() {
    const query = searchInput.value.trim();
    
    if (!query) {
        alert('Veuillez entrer une requête de recherche');
        return;
    }
    
    currentQuery = query;
    
    // Show loading state
    showLoading();
    
    const startTime = performance.now();
    
    try {
        const response = await fetch(`${API_BASE}/api/search`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                query: query,
                top_k: 12
            })
        });
        
        const data = await response.json();
        const endTime = performance.now();
        const duration = ((endTime - startTime) / 1000).toFixed(2);
        
        if (data.success) {
            // Update stats
            searchTime.textContent = `${duration}s`;
            resultsCount.textContent = data.count;
            
            // Update results header
            searchQuery.textContent = query;
            resultsHeader.style.display = 'block';
            
            // Display results
            displayResults(data.results, true);
        } else {
            throw new Error(data.error || 'Search failed');
        }
    } catch (error) {
        console.error('Search error:', error);
        alert('Erreur lors de la recherche: ' + error.message);
        hideLoading();
    }
}

// ========================================
// UI Display Functions
// ========================================

function showLoading() {
    loadingState.style.display = 'block';
    emptyState.style.display = 'none';
    resultsGrid.style.display = 'none';
    resultsHeader.style.display = 'none';
}

function hideLoading() {
    loadingState.style.display = 'none';
}

function displayResults(results, isSearchResult) {
    hideLoading();
    emptyState.style.display = 'none';
    
    if (results.length === 0) {
        resultsGrid.innerHTML = `
            <div class="empty-state">
                <h3 class="empty-title">Aucun résultat trouvé</h3>
                <p class="empty-text">Essayez une autre requête ou utilisez les suggestions.</p>
            </div>
        `;
        resultsGrid.style.display = 'block';
        return;
    }
    
    resultsGrid.innerHTML = '';
    resultsGrid.style.display = 'grid';
    
    results.forEach((item, index) => {
        const card = createReviewCard(item, isSearchResult);
        resultsGrid.appendChild(card);
    });
}

function createReviewCard(item, showSimilarity) {
    const card = document.createElement('div');
    card.className = 'review-card';
    
    // Rating stars
    const stars = createStars(item.rating);
    
    // Similarity badge (only for search results)
    const similarityBadge = showSimilarity && item.similarity !== undefined
        ? `<div class="similarity-badge">${(item.similarity * 100).toFixed(1)}% similaire</div>`
        : '';
    
    // Price
    const priceDisplay = item.price 
        ? `<div class="meta-item">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"></circle>
                <text x="12" y="16" text-anchor="middle" font-size="12" fill="currentColor" stroke="none">$</text>
            </svg>
            ${formatPrice(item.price)}
           </div>`
        : '';
    
    card.innerHTML = `
        <div class="review-card-header">
            <div class="review-rating">
                ${stars}
            </div>
            ${similarityBadge}
        </div>
        
        <div class="review-product">
            <div class="product-name">${escapeHtml(item.product)}</div>
            <div class="product-meta">
                <div class="meta-item">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M20 7h-4V4c0-1.1-.9-2-2-2h-4c-1.1 0-2 .9-2 2v3H4c-1.1 0-2 .9-2 2v11c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V9c0-1.1-.9-2-2-2z"></path>
                    </svg>
                    ${escapeHtml(item.brand || 'Unknown')}
                </div>
                ${priceDisplay}
            </div>
        </div>
        
        <div class="review-text">
            ${escapeHtml(truncateText(item.review, 200))}
        </div>
        
        <div class="review-footer">
            <div class="review-id">ID: ${item.id}</div>
            <div class="review-votes">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"></path>
                </svg>
                ${item.votes || 0} votes
            </div>
        </div>
    `;
    
    return card;
}

// ========================================
// Helper Functions
// ========================================

function createStars(rating) {
    const maxStars = 5;
    const filledStars = Math.floor(rating);
    let starsHtml = '';
    
    for (let i = 1; i <= maxStars; i++) {
        if (i <= filledStars) {
            starsHtml += `
                <svg class="star filled" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>
                </svg>
            `;
        } else {
            starsHtml += `
                <svg class="star empty" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>
                </svg>
            `;
        }
    }
    
    return starsHtml;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function truncateText(text, maxLength) {
    if (text.length <= maxLength) return text;
    return text.substr(0, maxLength) + '...';
}

function formatPrice(price) {
    return `$${price.toFixed(2)}`;
}

function formatNumber(num) {
    return num.toLocaleString('fr-FR');
}

// ========================================
// Keyboard Shortcuts
// ========================================

document.addEventListener('keydown', (e) => {
    // Focus search input with '/' key
    if (e.key === '/' && document.activeElement !== searchInput) {
        e.preventDefault();
        searchInput.focus();
    }
    
    // Clear search with 'Escape'
    if (e.key === 'Escape' && document.activeElement === searchInput) {
        searchInput.value = '';
        searchInput.blur();
    }
});