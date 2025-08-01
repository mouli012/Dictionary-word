const wordInput = document.getElementById('wordInput');
const prefixInput = document.getElementById('prefixInput');
const lookupForm = document.getElementById('lookupForm');
const resultDiv = document.getElementById('result');
const suggestionsList = document.getElementById('suggestionsList');


/**
 * Renders the result of the word lookup.
 * @param {object} data - The data from the API.
 */
function renderResult(data) {
    if (data.found) {
        resultDiv.innerHTML = `<b>${sanitizeHTML(data.word)}</b>: <br>${sanitizeHTML(data.definition)}`;
    } else if (data.suggestion) {
        resultDiv.innerHTML = `Word not found. Did you mean <b>${sanitizeHTML(data.suggestion)}</b>?<br>${sanitizeHTML(data.definition)}`;
    } else {
        resultDiv.innerHTML = `Word not found and no suggestions available.`;
    }
}


/**
 * Simple sanitizer to prevent XSS by escaping HTML special chars.
 * @param {string} str
 * @returns {string}
 */
function sanitizeHTML(str) {
    return str.replace(/[&<>"']/g, function(m) {
        switch (m) {
            case '&': return '&amp;';
            case '<': return '&lt;';
            case '>': return '&gt;';
            case '"': return '&quot;';
            case "'": return '&#39;';
            default: return m;
        }
    });
}


/**
 * Looks up the definition of a word.
 */
async function lookupWord() {
    const word = wordInput.value.trim();
    if (!word) return;

    resultDiv.innerHTML = 'Searching...';

    try {
        const resp = await fetch('/api/lookup', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ word })
        });
        if (!resp.ok) throw new Error(`HTTP error! status: ${resp.status}`);
        const data = await resp.json();
        renderResult(data);
    } catch (error) {
        resultDiv.innerHTML = 'An error occurred while searching. Please try again.';
        console.error('Lookup error:', error);
    }
}


/**
 * Fetches and displays suggestions based on a prefix.
 */
async function getPrefixSuggestions() {
    const prefix = prefixInput.value.trim();
    suggestionsList.innerHTML = '';

    if (!prefix) return;

    try {
        const resp = await fetch('/api/suggest-prefix', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prefix })
        });
        if (!resp.ok) throw new Error(`HTTP error! status: ${resp.status}`);
        const data = await resp.json();

        if (!Array.isArray(data.suggestions) || data.suggestions.length === 0) return;

        data.suggestions.forEach(word => {
            const li = document.createElement('li');
            li.textContent = word;
            li.tabIndex = 0; // make focusable for keyboard users
            suggestionsList.appendChild(li);
        });
    } catch (error) {
        console.error('Suggestion error:', error);
    }
}

// --- Event Listeners ---

// Handle form submission for word lookup
lookupForm.addEventListener('submit', e => {
    e.preventDefault(); // Prevent default form submission
    lookupWord();
});

// Fetch suggestions as the user types in the prefix input
prefixInput.addEventListener('input', getPrefixSuggestions);

// Allow clicking on a suggestion to search for it
suggestionsList.addEventListener('click', e => {
    if (e.target && e.target.nodeName === 'LI') {
        wordInput.value = e.target.textContent;
        lookupWord();
    }
});

// Allow keyboard selection (Enter or Space) on suggestions
suggestionsList.addEventListener('keydown', e => {
    if (
        (e.key === 'Enter' || e.key === ' ') &&
        e.target &&
        e.target.nodeName === 'LI'
    ) {
        e.preventDefault();
        wordInput.value = e.target.textContent;
        lookupWord();
    }
});
  