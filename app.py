# app.py

from flask import Flask, render_template, request, jsonify
from trie import Trie
import bisect
import requests
from bs4 import BeautifulSoup

app = Flask(__name__)

# LOAD WORDS & BUILD DATA STRUCTURE
def load_words(filename="words.txt"):
    with open(filename) as f:
        words = [line.strip().lower() for line in f if line.strip()]
    words.sort()
    return words

words = load_words()
trie = Trie()
for word in words:
    trie.insert(word)

def binary_search_word(arr, target):
    index = bisect.bisect_left(arr, target)
    return index != len(arr) and arr[index] == target

def edit_distance(s1, s2):
    dp = [[0]*(len(s2)+1) for _ in range(len(s1)+1)]
    for i in range(len(s1)+1):
        for j in range(len(s2)+1):
            if i == 0: dp[i][j] = j
            elif j == 0: dp[i][j] = i
            elif s1[i-1] == s2[j-1]: dp[i][j] = dp[i-1][j-1]
            else: dp[i][j] = 1 + min(dp[i-1][j], dp[i][j-1], dp[i-1][j-1])
    return dp[-1][-1]

def get_best_suggestion(word, word_list):
    best_word = None
    min_dist = float('inf')
    # For performance on very large lists, this could be optimized
    # e.g., by checking only a subset of words or using a more advanced data structure.
    for w in word_list:
        dist = edit_distance(word, w)
        if dist < min_dist:
            min_dist = dist
            best_word = w
            if min_dist == 1: # Early exit for perfect-ish match
                break
    return best_word if min_dist <= 2 else None

def fetch_definition(word):
    if not word:
        return "Definition not available."
    url = f"https://www.dictionary.com/browse/{word}"
    try:
        # Added a user-agent to mimic a browser
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        res = requests.get(url, timeout=5, headers=headers)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")
        
        # The selector might need updating if dictionary.com changes their layout
        meta_tag = soup.find("meta", {"name": "description"})
        if meta_tag and 'content' in meta_tag.attrs:
            # Clean up the definition a bit
            definition = meta_tag['content'].strip()
            if f'{word.capitalize()} definition,' in definition:
                 definition = definition.split(f'{word.capitalize()} definition,', 1)[1].strip()
            if 'See more.' in definition:
                 definition = definition.replace('See more.', '').strip()
            return definition
        return "Could not find a definition for this word."
    except requests.exceptions.RequestException as e:
        print(f"Error fetching definition: {e}")
        return f"Error: Could not connect to the dictionary service."
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return "An unexpected error occurred while fetching the definition."

#### ROUTES ####

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/lookup', methods=['POST'])
def lookup():
    data = request.get_json()
    word = data.get('word', '').lower().strip()
    if not word:
        return jsonify({'found': False, 'suggestion': None, 'definition': 'Please enter a word.'})
        
    if binary_search_word(words, word):
        return jsonify({
            'found': True,
            'word': word,
            'suggestion': None, 
            'definition': fetch_definition(word)
        })
    else:
        suggestion = get_best_suggestion(word, words)
        definition = fetch_definition(suggestion) if suggestion else ''
        return jsonify({
            'found': False,
            'word': word,
            'suggestion': suggestion, 
            'definition': definition
        })

@app.route('/api/suggest-prefix', methods=['POST'])
def suggest_prefix():
    data = request.get_json()
    prefix = data.get('prefix', '').strip().lower()
    if not prefix:
        return jsonify({'suggestions': []})
    
    results = trie.starts_with(prefix)
    return jsonify({'suggestions': results[:20]}) # Limit to 20 suggestions

if __name__ == '__main__':
    app.run(debug=True)