#!/usr/bin/env python3
"""
Multi-Agent Blog Post Processor
================================
This script orchestrates three agents to:
1. Extract blog content from a URL
2. Translate it to English and save as Markdown
3. Generate HTML/CSS/JS demo files based on the content
"""

import argparse
import os
import re
import sys
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup
import translators as ts


# ============================================================================
# AGENT 1: Content Extractor
# ============================================================================

def agent_1_extract(url: str) -> str:
    """
    Extract the main blog post content from a given URL.
    
    Args:
        url: The URL of the blog post to extract
        
    Returns:
        Raw Markdown content as a string
        
    Raises:
        requests.RequestException: If the URL cannot be fetched
        ValueError: If no content can be extracted
    """
    print(f"[Agent 1] Fetching content from: {url}")
    
    # Fetch the webpage
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
    except requests.RequestException as e:
        raise requests.RequestException(f"Failed to fetch URL: {e}")
    
    # Parse HTML
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # Try multiple strategies to find the main content
    content = None
    
    # Strategy 1: Look for <article> tag
    article = soup.find('article')
    if article:
        content = article
        print("[Agent 1] Found content in <article> tag")
    
    # Strategy 2: Look for common content IDs
    if not content:
        for content_id in ['content', 'post-body', 'post-content', 'main-content', 'article-body']:
            content = soup.find(id=content_id)
            if content:
                print(f"[Agent 1] Found content in element with id='{content_id}'")
                break
    
    # Strategy 3: Look for common content classes
    if not content:
        for class_name in ['post-content', 'article-content', 'entry-content', 'blog-post']:
            content = soup.find(class_=class_name)
            if content:
                print(f"[Agent 1] Found content in element with class='{class_name}'")
                break
    
    # Strategy 4: Look for main tag
    if not content:
        main = soup.find('main')
        if main:
            content = main
            print("[Agent 1] Found content in <main> tag")
    
    # Fallback: Use body
    if not content:
        content = soup.find('body')
        print("[Agent 1] Using <body> as fallback")
    
    if not content:
        raise ValueError("Could not extract content from the webpage")
    
    # Convert to Markdown-like format
    markdown_content = _html_to_markdown(content)
    
    print(f"[Agent 1] Successfully extracted {len(markdown_content)} characters")
    return markdown_content


def _html_to_markdown(soup_element) -> str:
    """
    Convert HTML elements to Markdown format.
    
    Args:
        soup_element: BeautifulSoup element to convert
        
    Returns:
        Markdown-formatted string
    """
    markdown_lines = []
    
    # Process each element
    for element in soup_element.descendants:
        if element.name is None:
            # Text node
            text = str(element).strip()
            if text:
                markdown_lines.append(text)
        elif element.name in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
            level = int(element.name[1])
            text = element.get_text().strip()
            if text:
                markdown_lines.append(f"\n{'#' * level} {text}\n")
        elif element.name == 'p':
            text = element.get_text().strip()
            if text:
                markdown_lines.append(f"\n{text}\n")
        elif element.name in ['ul', 'ol']:
            continue  # Handle list items instead
        elif element.name == 'li':
            text = element.get_text().strip()
            if text:
                markdown_lines.append(f"- {text}")
        elif element.name == 'a':
            text = element.get_text().strip()
            href = element.get('href', '')
            if text and href:
                markdown_lines.append(f"[{text}]({href})")
        elif element.name == 'code':
            text = element.get_text().strip()
            if text:
                markdown_lines.append(f"`{text}`")
        elif element.name == 'pre':
            text = element.get_text().strip()
            if text:
                markdown_lines.append(f"\n```\n{text}\n```\n")
        elif element.name in ['strong', 'b']:
            text = element.get_text().strip()
            if text:
                markdown_lines.append(f"**{text}**")
        elif element.name in ['em', 'i']:
            text = element.get_text().strip()
            if text:
                markdown_lines.append(f"*{text}*")
    
    # Clean up and join
    markdown_text = ' '.join(markdown_lines)
    # Remove excessive whitespace
    markdown_text = re.sub(r'\n{3,}', '\n\n', markdown_text)
    markdown_text = re.sub(r' +', ' ', markdown_text)
    
    return markdown_text.strip()


# ============================================================================
# AGENT 2: Translator & Saver
# ============================================================================

def agent_2_translate(raw_markdown_content: str, output_file: str = "translated_article.md") -> str:
    """
    Translate Markdown content to English and save it locally.
    
    Args:
        raw_markdown_content: The raw Markdown content to translate
        output_file: The filename to save the translated content
        
    Returns:
        The filepath of the saved file
        
    Raises:
        Exception: If translation or file saving fails
    """
    print(f"[Agent 2] Translating content to English...")
    
    # Detect if content is already in English (basic check)
    is_english = _is_likely_english(raw_markdown_content[:500])
    
    if is_english:
        print("[Agent 2] Content appears to be in English already")
        translated_content = raw_markdown_content
    else:
        # Split content into chunks to preserve Markdown structure
        # Translate paragraph by paragraph to maintain formatting
        translated_content = _translate_preserving_markdown(raw_markdown_content)
    
    # Save to file
    output_path = Path(output_file)
    try:
        output_path.write_text(translated_content, encoding='utf-8')
        print(f"[Agent 2] Saved translated content to: {output_path.absolute()}")
    except Exception as e:
        raise Exception(f"Failed to save translated content: {e}")
    
    return str(output_path)


def _is_likely_english(text: str) -> bool:
    """
    Simple heuristic to check if text is likely in English.
    
    Args:
        text: Text sample to check
        
    Returns:
        True if text appears to be English
    """
    # Common English words
    english_indicators = ['the', 'and', 'is', 'in', 'to', 'of', 'a', 'for', 'with']
    text_lower = text.lower()
    
    # Count how many indicators appear
    count = sum(1 for word in english_indicators if f' {word} ' in text_lower)
    
    return count >= 3


def _translate_preserving_markdown(markdown_content: str) -> str:
    """
    Translate content while preserving Markdown structure.
    
    Args:
        markdown_content: Markdown content to translate
        
    Returns:
        Translated content with preserved Markdown formatting
    """
    lines = markdown_content.split('\n')
    translated_lines = []
    
    for line in lines:
        stripped = line.strip()
        
        # Skip empty lines
        if not stripped:
            translated_lines.append('')
            continue
        
        # Skip code blocks
        if stripped.startswith('```'):
            translated_lines.append(line)
            continue
        
        # Handle headings
        if stripped.startswith('#'):
            heading_match = re.match(r'^(#+)\s+(.+)$', stripped)
            if heading_match:
                hashes, heading_text = heading_match.groups()
                try:
                    translated_text = ts.translate_text(heading_text, to_language='en')
                    translated_lines.append(f"{hashes} {translated_text}")
                except Exception:
                    translated_lines.append(line)
                continue
        
        # Handle list items
        if stripped.startswith('-') or stripped.startswith('*'):
            list_match = re.match(r'^([-*])\s+(.+)$', stripped)
            if list_match:
                marker, list_text = list_match.groups()
                try:
                    translated_text = ts.translate_text(list_text, to_language='en')
                    translated_lines.append(f"{marker} {translated_text}")
                except Exception:
                    translated_lines.append(line)
                continue
        
        # Translate regular text
        if len(stripped) > 0:
            try:
                # Translate in chunks if too long
                if len(stripped) > 5000:
                    # Split by sentences
                    sentences = re.split(r'([.!?]+\s+)', stripped)
                    translated_parts = []
                    for sentence in sentences:
                        if sentence.strip():
                            translated_parts.append(ts.translate_text(sentence, to_language='en'))
                        else:
                            translated_parts.append(sentence)
                    translated_lines.append(''.join(translated_parts))
                else:
                    translated_text = ts.translate_text(stripped, to_language='en')
                    translated_lines.append(translated_text)
            except Exception as e:
                print(f"[Agent 2] Translation failed for line, keeping original: {e}")
                translated_lines.append(line)
        else:
            translated_lines.append(line)
    
    return '\n'.join(translated_lines)


# ============================================================================
# AGENT 3: Tech Demo Generator
# ============================================================================

def agent_3_generate_demo(translated_article_filepath: str) -> str:
    """
    Read the translated article and generate HTML/CSS/JS demo files.
    
    Args:
        translated_article_filepath: Path to the translated markdown file
        
    Returns:
        Message indicating demo files have been created
        
    Raises:
        FileNotFoundError: If the input file doesn't exist
        Exception: If demo generation fails
    """
    print(f"[Agent 3] Reading translated article from: {translated_article_filepath}")
    
    # Read the translated content
    article_path = Path(translated_article_filepath)
    if not article_path.exists():
        raise FileNotFoundError(f"Translated article not found: {translated_article_filepath}")
    
    content = article_path.read_text(encoding='utf-8')
    
    # Analyze content for features
    features = _analyze_features(content)
    print(f"[Agent 3] Detected features: {', '.join(features)}")
    
    # Create demo directory
    demo_dir = Path('feature_demo')
    demo_dir.mkdir(exist_ok=True)
    print(f"[Agent 3] Created demo directory: {demo_dir.absolute()}")
    
    # Generate files
    html_content = _generate_html(features, content)
    css_content = _generate_css(features, content)
    js_content = _generate_js(features, content)
    
    # Save files
    (demo_dir / 'index.html').write_text(html_content, encoding='utf-8')
    (demo_dir / 'style.css').write_text(css_content, encoding='utf-8')
    (demo_dir / 'script.js').write_text(js_content, encoding='utf-8')
    
    print(f"[Agent 3] Generated demo files:")
    print(f"  - {demo_dir / 'index.html'}")
    print(f"  - {demo_dir / 'style.css'}")
    print(f"  - {demo_dir / 'script.js'}")
    
    return f"Demo files created successfully in ./{demo_dir}/"


def _analyze_features(content: str) -> list[str]:
    """
    Analyze content to identify HTML, CSS, and JS features discussed.
    
    Args:
        content: The article content to analyze
        
    Returns:
        List of detected features
    """
    content_lower = content.lower()
    detected_features = []
    
    # HTML features
    html_features = {
        'canvas': ['canvas', '<canvas>'],
        'video': ['video', '<video>', 'html5 video'],
        'audio': ['audio', '<audio>', 'html5 audio'],
        'form': ['form', '<form>', 'input', 'forms'],
        'semantic': ['semantic html', '<article>', '<section>', '<nav>', '<header>', '<footer>'],
    }
    
    # CSS features
    css_features = {
        'grid': ['css grid', 'display: grid', 'grid-template', 'grid layout'],
        'flexbox': ['flexbox', 'flex', 'display: flex', 'flex-direction'],
        'animation': ['css animation', '@keyframes', 'animation:', 'transition'],
        'transform': ['transform', 'translate', 'rotate', 'scale'],
        'gradient': ['gradient', 'linear-gradient', 'radial-gradient'],
        'responsive': ['responsive', 'media query', '@media', 'mobile-first'],
    }
    
    # JavaScript features
    js_features = {
        'fetch': ['fetch', 'fetch api', 'fetch()', 'ajax'],
        'async': ['async', 'await', 'promise', 'asynchronous'],
        'dom': ['dom manipulation', 'queryselector', 'getelementbyid', 'dom'],
        'events': ['event listener', 'addeventlistener', 'click event', 'events'],
        'canvas': ['canvas api', 'getcontext', 'draw'],
        'localstorage': ['localstorage', 'sessionstorage', 'web storage'],
    }
    
    # Check for each feature
    for feature, keywords in html_features.items():
        if any(keyword in content_lower for keyword in keywords):
            detected_features.append(f'html_{feature}')
    
    for feature, keywords in css_features.items():
        if any(keyword in content_lower for keyword in keywords):
            detected_features.append(f'css_{feature}')
    
    for feature, keywords in js_features.items():
        if any(keyword in content_lower for keyword in keywords):
            detected_features.append(f'js_{feature}')
    
    # If no features detected, provide defaults
    if not detected_features:
        detected_features = ['html_semantic', 'css_flexbox', 'js_dom']
        print("[Agent 3] No specific features detected, using defaults")
    
    return detected_features


def _generate_html(features: list[str], content: str) -> str:
    """
    Generate HTML file based on detected features.
    
    Args:
        features: List of detected features
        content: Original article content for context
        
    Returns:
        HTML content as string
    """
    html_parts = []
    
    # Header
    html_parts.append('''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Feature Demo - Blog Post Technologies</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <header>
        <h1>Web Technologies Demo</h1>
        <p>Demonstrating features from the blog post</p>
    </header>
    
    <main>''')
    
    # Add sections based on features
    if any('grid' in f for f in features):
        html_parts.append('''
        <section id="grid-demo" class="demo-section">
            <h2>CSS Grid Layout</h2>
            <div class="grid-container">
                <div class="grid-item">Grid Item 1</div>
                <div class="grid-item">Grid Item 2</div>
                <div class="grid-item">Grid Item 3</div>
                <div class="grid-item">Grid Item 4</div>
                <div class="grid-item">Grid Item 5</div>
                <div class="grid-item">Grid Item 6</div>
            </div>
        </section>''')
    
    if any('flexbox' in f for f in features):
        html_parts.append('''
        <section id="flex-demo" class="demo-section">
            <h2>Flexbox Layout</h2>
            <div class="flex-container">
                <div class="flex-item">Flex Item 1</div>
                <div class="flex-item">Flex Item 2</div>
                <div class="flex-item">Flex Item 3</div>
            </div>
        </section>''')
    
    if any('canvas' in f for f in features):
        html_parts.append('''
        <section id="canvas-demo" class="demo-section">
            <h2>HTML5 Canvas</h2>
            <canvas id="myCanvas" width="600" height="300"></canvas>
        </section>''')
    
    if any('fetch' in f for f in features):
        html_parts.append('''
        <section id="fetch-demo" class="demo-section">
            <h2>Fetch API Demo</h2>
            <button id="fetchBtn">Fetch Random Quote</button>
            <div id="quoteDisplay" class="quote-display">
                <p class="quote-text"></p>
                <p class="quote-author"></p>
            </div>
        </section>''')
    
    if any('form' in f for f in features):
        html_parts.append('''
        <section id="form-demo" class="demo-section">
            <h2>HTML5 Form</h2>
            <form id="demoForm">
                <input type="text" id="nameInput" placeholder="Enter your name" required>
                <input type="email" id="emailInput" placeholder="Enter your email" required>
                <button type="submit">Submit</button>
            </form>
            <div id="formResult"></div>
        </section>''')
    
    if any('animation' in f for f in features):
        html_parts.append('''
        <section id="animation-demo" class="demo-section">
            <h2>CSS Animation</h2>
            <div class="animated-box">Animated Element</div>
        </section>''')
    
    if any('localstorage' in f for f in features):
        html_parts.append('''
        <section id="storage-demo" class="demo-section">
            <h2>LocalStorage Demo</h2>
            <input type="text" id="storageInput" placeholder="Enter text to save">
            <button id="saveBtn">Save to LocalStorage</button>
            <button id="loadBtn">Load from LocalStorage</button>
            <div id="storageDisplay"></div>
        </section>''')
    
    # If no specific features, add a default demo
    if len(html_parts) == 1:
        html_parts.append('''
        <section class="demo-section">
            <h2>Welcome to the Demo</h2>
            <p>This is a demonstration of web technologies discussed in the blog post.</p>
            <div class="content-preview">
                <h3>Article Preview</h3>
                <p>The blog post discusses various web development concepts and techniques.</p>
            </div>
        </section>''')
    
    # Footer
    html_parts.append('''
    </main>
    
    <footer>
        <p>Generated by Blog2Markdown Multi-Agent System</p>
    </footer>
    
    <script src="script.js"></script>
</body>
</html>''')
    
    return '\n'.join(html_parts)


def _generate_css(features: list[str], content: str) -> str:
    """
    Generate CSS file based on detected features.
    
    Args:
        features: List of detected features
        content: Original article content for context
        
    Returns:
        CSS content as string
    """
    css_parts = ['''/* Global Styles */
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    line-height: 1.6;
    color: #333;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    min-height: 100vh;
}

header {
    background: rgba(255, 255, 255, 0.95);
    padding: 2rem;
    text-align: center;
    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
}

header h1 {
    color: #667eea;
    margin-bottom: 0.5rem;
}

header p {
    color: #666;
}

main {
    max-width: 1200px;
    margin: 2rem auto;
    padding: 0 1rem;
}

.demo-section {
    background: white;
    margin: 2rem 0;
    padding: 2rem;
    border-radius: 10px;
    box-shadow: 0 5px 15px rgba(0,0,0,0.1);
}

.demo-section h2 {
    color: #764ba2;
    margin-bottom: 1.5rem;
    border-bottom: 2px solid #667eea;
    padding-bottom: 0.5rem;
}

footer {
    text-align: center;
    padding: 2rem;
    color: white;
    margin-top: 2rem;
}
''']
    
    # Add CSS Grid styles
    if any('grid' in f for f in features):
        css_parts.append('''
/* CSS Grid Demo */
.grid-container {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 1rem;
    padding: 1rem 0;
}

.grid-item {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 2rem;
    text-align: center;
    border-radius: 8px;
    font-weight: bold;
    transition: transform 0.3s ease;
}

.grid-item:hover {
    transform: translateY(-5px);
}
''')
    
    # Add Flexbox styles
    if any('flexbox' in f for f in features):
        css_parts.append('''
/* Flexbox Demo */
.flex-container {
    display: flex;
    justify-content: space-around;
    align-items: center;
    flex-wrap: wrap;
    gap: 1rem;
    padding: 1rem 0;
}

.flex-item {
    background: #667eea;
    color: white;
    padding: 2rem 3rem;
    border-radius: 8px;
    font-weight: bold;
    flex: 1;
    min-width: 150px;
    text-align: center;
    transition: all 0.3s ease;
}

.flex-item:hover {
    background: #764ba2;
    transform: scale(1.05);
}
''')
    
    # Add Canvas styles
    if any('canvas' in f for f in features):
        css_parts.append('''
/* Canvas Demo */
#myCanvas {
    border: 2px solid #667eea;
    border-radius: 8px;
    display: block;
    margin: 1rem auto;
    background: white;
    max-width: 100%;
    height: auto;
}
''')
    
    # Add Fetch/Button styles
    if any('fetch' in f for f in features):
        css_parts.append('''
/* Fetch API Demo */
#fetchBtn, button {
    background: #667eea;
    color: white;
    border: none;
    padding: 1rem 2rem;
    font-size: 1rem;
    border-radius: 5px;
    cursor: pointer;
    transition: background 0.3s ease;
    font-weight: bold;
}

#fetchBtn:hover, button:hover {
    background: #764ba2;
}

.quote-display {
    margin-top: 1.5rem;
    padding: 1.5rem;
    background: #f8f9fa;
    border-left: 4px solid #667eea;
    border-radius: 5px;
    min-height: 100px;
}

.quote-text {
    font-size: 1.2rem;
    font-style: italic;
    color: #333;
    margin-bottom: 1rem;
}

.quote-author {
    font-weight: bold;
    color: #667eea;
    text-align: right;
}
''')
    
    # Add Form styles
    if any('form' in f for f in features):
        css_parts.append('''
/* Form Demo */
#demoForm {
    display: flex;
    flex-direction: column;
    gap: 1rem;
    max-width: 400px;
}

#demoForm input {
    padding: 0.8rem;
    border: 2px solid #ddd;
    border-radius: 5px;
    font-size: 1rem;
    transition: border-color 0.3s ease;
}

#demoForm input:focus {
    outline: none;
    border-color: #667eea;
}

#formResult {
    margin-top: 1rem;
    padding: 1rem;
    background: #d4edda;
    color: #155724;
    border-radius: 5px;
    display: none;
}
''')
    
    # Add Animation styles
    if any('animation' in f for f in features):
        css_parts.append('''
/* Animation Demo */
.animated-box {
    width: 200px;
    height: 200px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    margin: 2rem auto;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: white;
    font-weight: bold;
    animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
    0%, 100% {
        transform: scale(1);
    }
    50% {
        transform: scale(1.1);
    }
}
''')
    
    # Add LocalStorage styles
    if any('localstorage' in f for f in features):
        css_parts.append('''
/* LocalStorage Demo */
#storage-demo input {
    padding: 0.8rem;
    border: 2px solid #ddd;
    border-radius: 5px;
    font-size: 1rem;
    margin-right: 0.5rem;
    flex: 1;
}

#storage-demo button {
    margin-right: 0.5rem;
}

#storageDisplay {
    margin-top: 1rem;
    padding: 1rem;
    background: #f8f9fa;
    border-radius: 5px;
    min-height: 50px;
    color: #333;
}
''')
    
    # Add responsive design
    if any('responsive' in f for f in features):
        css_parts.append('''
/* Responsive Design */
@media (max-width: 768px) {
    header {
        padding: 1.5rem;
    }
    
    .demo-section {
        padding: 1.5rem;
    }
    
    .grid-container {
        grid-template-columns: 1fr;
    }
    
    .flex-container {
        flex-direction: column;
    }
}
''')
    
    return '\n'.join(css_parts)


def _generate_js(features: list[str], content: str) -> str:
    """
    Generate JavaScript file based on detected features.
    
    Args:
        features: List of detected features
        content: Original article content for context
        
    Returns:
        JavaScript content as string
    """
    js_parts = ['''// Feature Demo JavaScript
// Generated by Blog2Markdown Multi-Agent System

console.log('Feature demo loaded successfully!');

// Wait for DOM to be ready
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM ready, initializing features...');
    ''']
    
    # Add Fetch API demo
    if any('fetch' in f for f in features):
        js_parts.append('''
    // Fetch API Demo
    const fetchBtn = document.getElementById('fetchBtn');
    if (fetchBtn) {
        fetchBtn.addEventListener('click', async function() {
            try {
                fetchBtn.disabled = true;
                fetchBtn.textContent = 'Loading...';
                
                const response = await fetch('https://api.quotable.io/random');
                if (!response.ok) {
                    throw new Error('Failed to fetch quote');
                }
                
                const data = await response.json();
                
                const quoteText = document.querySelector('.quote-text');
                const quoteAuthor = document.querySelector('.quote-author');
                
                if (quoteText && quoteAuthor) {
                    quoteText.textContent = '"' + data.content + '"';
                    quoteAuthor.textContent = '— ' + data.author;
                }
                
                fetchBtn.textContent = 'Fetch Random Quote';
                fetchBtn.disabled = false;
            } catch (error) {
                console.error('Error fetching quote:', error);
                alert('Failed to fetch quote. Please try again.');
                fetchBtn.textContent = 'Fetch Random Quote';
                fetchBtn.disabled = false;
            }
        });
    }
''')
    
    # Add Canvas demo
    if any('canvas' in f for f in features):
        js_parts.append('''
    // Canvas Demo
    const canvas = document.getElementById('myCanvas');
    if (canvas) {
        const ctx = canvas.getContext('2d');
        
        // Draw gradient background
        const gradient = ctx.createLinearGradient(0, 0, canvas.width, canvas.height);
        gradient.addColorStop(0, '#667eea');
        gradient.addColorStop(1, '#764ba2');
        ctx.fillStyle = gradient;
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        
        // Draw some shapes
        ctx.fillStyle = 'rgba(255, 255, 255, 0.8)';
        ctx.beginPath();
        ctx.arc(150, 150, 50, 0, Math.PI * 2);
        ctx.fill();
        
        ctx.fillStyle = 'rgba(255, 255, 255, 0.6)';
        ctx.fillRect(250, 100, 100, 100);
        
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.9)';
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(400, 50);
        ctx.lineTo(450, 150);
        ctx.lineTo(500, 50);
        ctx.closePath();
        ctx.stroke();
        
        // Add text
        ctx.fillStyle = 'white';
        ctx.font = 'bold 24px Arial';
        ctx.fillText('HTML5 Canvas Demo', 180, 250);
    }
''')
    
    # Add Form demo
    if any('form' in f for f in features):
        js_parts.append('''
    // Form Demo
    const demoForm = document.getElementById('demoForm');
    if (demoForm) {
        demoForm.addEventListener('submit', function(e) {
            e.preventDefault();
            
            const name = document.getElementById('nameInput').value;
            const email = document.getElementById('emailInput').value;
            const formResult = document.getElementById('formResult');
            
            if (formResult) {
                formResult.textContent = `Form submitted! Name: ${name}, Email: ${email}`;
                formResult.style.display = 'block';
                
                // Reset form
                setTimeout(() => {
                    demoForm.reset();
                    formResult.style.display = 'none';
                }, 3000);
            }
        });
    }
''')
    
    # Add LocalStorage demo
    if any('localstorage' in f for f in features):
        js_parts.append('''
    // LocalStorage Demo
    const saveBtn = document.getElementById('saveBtn');
    const loadBtn = document.getElementById('loadBtn');
    const storageInput = document.getElementById('storageInput');
    const storageDisplay = document.getElementById('storageDisplay');
    
    if (saveBtn) {
        saveBtn.addEventListener('click', function() {
            const value = storageInput.value;
            if (value) {
                localStorage.setItem('demoData', value);
                storageDisplay.textContent = 'Data saved to LocalStorage!';
                storageDisplay.style.background = '#d4edda';
            } else {
                storageDisplay.textContent = 'Please enter some text first.';
                storageDisplay.style.background = '#f8d7da';
            }
        });
    }
    
    if (loadBtn) {
        loadBtn.addEventListener('click', function() {
            const value = localStorage.getItem('demoData');
            if (value) {
                storageDisplay.textContent = 'Loaded from LocalStorage: ' + value;
                storageDisplay.style.background = '#d4edda';
                storageInput.value = value;
            } else {
                storageDisplay.textContent = 'No data found in LocalStorage.';
                storageDisplay.style.background = '#fff3cd';
            }
        });
    }
''')
    
    # Add DOM manipulation demo (always include as default)
    js_parts.append('''
    // DOM Manipulation - Add interactive hover effects
    const demoSections = document.querySelectorAll('.demo-section');
    demoSections.forEach(section => {
        section.addEventListener('mouseenter', function() {
            this.style.transform = 'scale(1.02)';
            this.style.transition = 'transform 0.3s ease';
        });
        
        section.addEventListener('mouseleave', function() {
            this.style.transform = 'scale(1)';
        });
    });
''')
    
    # Add event listeners demo
    if any('events' in f for f in features):
        js_parts.append('''
    // Event Listeners Demo
    console.log('Setting up event listeners...');
    document.body.addEventListener('click', function(e) {
        console.log('Clicked:', e.target.tagName);
    });
''')
    
    # Close DOMContentLoaded
    js_parts.append('''
    console.log('All features initialized!');
});
''')
    
    return '\n'.join(js_parts)


# ============================================================================
# MAIN ORCHESTRATION
# ============================================================================

def main():
    """
    Main orchestration function that coordinates all three agents.
    """
    # Set up argument parser
    parser = argparse.ArgumentParser(
        description='Multi-Agent Blog Post Processor - Extract, translate, and generate demos from blog posts',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Example:
  python main.py https://example.com/blog/web-technologies
  python main.py https://css-tricks.com/guide-to-flexbox/
        '''
    )
    parser.add_argument(
        'url',
        type=str,
        help='URL of the blog post to process'
    )
    parser.add_argument(
        '-o', '--output',
        type=str,
        default='translated_article.md',
        help='Output filename for translated article (default: translated_article.md)'
    )
    parser.add_argument(
        '--skip-translation',
        action='store_true',
        help='Skip translation if content is already in English'
    )
    
    args = parser.parse_args()
    
    print("=" * 70)
    print("BLOG POST PROCESSOR - Multi-Agent System")
    print("=" * 70)
    print()
    
    try:
        # AGENT 1: Extract content
        print("Phase 1: Content Extraction")
        print("-" * 70)
        raw_content = agent_1_extract(args.url)
        print()
        
        # AGENT 2: Translate and save
        print("Phase 2: Translation & Storage")
        print("-" * 70)
        translated_file = agent_2_translate(raw_content, args.output)
        print()
        
        # AGENT 3: Generate demo
        print("Phase 3: Demo Generation")
        print("-" * 70)
        demo_message = agent_3_generate_demo(translated_file)
        print()
        
        # Success summary
        print("=" * 70)
        print("SUCCESS! All agents completed their tasks.")
        print("=" * 70)
        print(f"\nTranslated article: {Path(translated_file).absolute()}")
        print(f"Demo files: {Path('feature_demo').absolute()}/")
        print("\nTo view the demo:")
        print(f"  cd feature_demo")
        print(f"  open index.html  (or use a local web server)")
        print()
        
    except KeyboardInterrupt:
        print("\n\n[INTERRUPTED] Process cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] An error occurred: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

