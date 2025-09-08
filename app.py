from flask import Flask, render_template, request, jsonify, send_file, make_response, send_from_directory
import asyncio
import json
import csv
import io
from datetime import datetime
import random
from playwright.async_api import async_playwright
import time
import re
from typing import Dict, List, Optional
import uuid
import google.generativeai as genai
import os
import secrets
import requests

app = Flask(__name__)

# Configure Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "your-gemini-api-key-here")
os.environ["GEMINI_API_KEY"] = GEMINI_API_KEY
genai.configure(api_key=GEMINI_API_KEY)

# Configure SERP API
SERP_API_KEY = os.getenv("SERP_API_KEY", "your-serp-api-key-here")
SERP_ENGINE = os.getenv("SERP_ENGINE", "google")
model = genai.GenerativeModel('gemini-2.0-flash-exp')

# User agents for polite scraping
USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:109.0) Gecko/20100101 Firefox/119.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/119.0"
]

# Additional stealth measures for headless mode
STEALTH_SCRIPTS = [
    """
    // Overwrite the 'webdriver' property
    Object.defineProperty(navigator, 'webdriver', {
        get: () => undefined,
    });
    """,
    """
    // Overwrite the 'plugins' property
    Object.defineProperty(navigator, 'plugins', {
        get: () => [1, 2, 3, 4, 5],
    });
    """,
    """
    // Overwrite the 'languages' property
    Object.defineProperty(navigator, 'languages', {
        get: () => ['en-US', 'en'],
    });
    """,
    """
    // Add chrome runtime
    window.chrome = {
        runtime: {},
    };
    """,
    """
    // Overwrite permissions
    const originalQuery = window.navigator.permissions.query;
    window.navigator.permissions.query = (parameters) => (
        parameters.name === 'notifications' ?
            Promise.resolve({ state: Notification.permission }) :
            originalQuery(parameters)
    );
    """,
    """
    // Overwrite hardware concurrency
    Object.defineProperty(navigator, 'hardwareConcurrency', {
        get: () => 8,
    });
    """,
    """
    // Overwrite device memory
    Object.defineProperty(navigator, 'deviceMemory', {
        get: () => 8,
    });
    """,
    """
    // Overwrite maxTouchPoints
    Object.defineProperty(navigator, 'maxTouchPoints', {
        get: () => 0,
    });
    """,
    """
    // Overwrite onLine
    Object.defineProperty(navigator, 'onLine', {
        get: () => true,
    });
    """,
    """
    // Overwrite cookieEnabled
    Object.defineProperty(navigator, 'cookieEnabled', {
        get: () => true,
    });
    """,
    """
    // Overwrite doNotTrack
    Object.defineProperty(navigator, 'doNotTrack', {
        get: () => null,
    });
    """,
    """
    // Overwrite productSub
    Object.defineProperty(navigator, 'productSub', {
        get: () => '20030107',
    });
    """,
    """
    // Overwrite vendor
    Object.defineProperty(navigator, 'vendor', {
        get: () => 'Google Inc.',
    });
    """,
    """
    // Overwrite vendorSub
    Object.defineProperty(navigator, 'vendorSub', {
        get: () => '',
    });
    """,
    """
    // Overwrite platform
    Object.defineProperty(navigator, 'platform', {
        get: () => 'Win32',
    });
    """,
    """
    // Overwrite userAgent
    Object.defineProperty(navigator, 'userAgent', {
        get: () => 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    });
    """
]

# Store analysis results in memory (in production, use a proper database)
analysis_results = {}

def search_with_serp_api(query: str, location: str = None, num_results: int = 10) -> List[Dict]:
    """
    Search using SERP API instead of direct scraping.
    This replaces the Ecosia scraping functionality.
    """
    try:
        # SERP API endpoint
        url = "https://serpapi.com/search"
        
        params = {
            "api_key": SERP_API_KEY,
            "engine": SERP_ENGINE,
            "q": query,
            "num": num_results,
            "gl": "us",  # Country
            "hl": "en"   # Language
        }
        
        if location:
            params["location"] = location
        
        print(f"Searching with SERP API: {query}")
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        # Extract organic results
        results = []
        if "organic_results" in data:
            for result in data["organic_results"]:
                results.append({
                    "title": result.get("title", ""),
                    "link": result.get("link", ""),
                    "snippet": result.get("snippet", ""),
                    "position": result.get("position", 0)
                })
        
        print(f"Found {len(results)} results from SERP API")
        return results
        
    except Exception as e:
        print(f"SERP API search failed: {e}")
        return []

def generate_csp_nonce():
    """Generate a nonce for CSP."""
    return secrets.token_urlsafe(16)

def set_csp_headers(response, nonce=None):
    """Set Content Security Policy headers."""
    if nonce is None:
        nonce = generate_csp_nonce()
    
    csp_policy = (
        f"default-src 'self'; "
        f"script-src 'self' 'nonce-{nonce}' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; "
        f"style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
        f"font-src 'self' https://fonts.gstatic.com; "
        f"img-src 'self' data: https:; "
        f"connect-src 'self'; "
        f"frame-src 'none'; "
        f"object-src 'none'; "
        f"base-uri 'self'; "
        f"form-action 'self'"
    )
    
    response.headers['Content-Security-Policy'] = csp_policy
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    
    return response, nonce

@app.route('/static/<path:filename>')
def static_files(filename):
    return send_from_directory('static', filename)

def extract_listing_from_url(listing_url: str) -> Dict:
    """Extract basic listing information from URL using SERP API."""
    try:
        # Extract property ID from Redfin URL
        property_id = None
        if "/home/" in listing_url:
            property_id = listing_url.split("/home/")[-1].split("/")[0]
        
        # Search for the property using SERP API
        query = f"site:redfin.com {listing_url}"
        results = search_with_serp_api(query, num_results=1)
        
        if results:
            # Parse basic info from search results
            listing_data = {
                'price': 0,  # Will be filled by comps analysis
                'beds': 'N/A',
                'baths': 'N/A', 
                'sqft': 'N/A',
                'lot_size': 'N/A',
                'year_built': 'N/A',
                'dom': 'N/A',
                'photos_count': 0,
                'description': results[0].get('snippet', ''),
                'ppsf': 0,
                'address': 'N/A'
            }
        else:
            # Fallback data structure
            listing_data = {
                'price': 0,
                'beds': 'N/A',
                'baths': 'N/A',
                'sqft': 'N/A', 
                'lot_size': 'N/A',
                'year_built': 'N/A',
                'dom': 'N/A',
                'photos_count': 0,
                'description': '',
                'ppsf': 0,
                'address': 'N/A'
            }
        
        print(f"Extracted listing data: {listing_data}")
        return listing_data
        
    except Exception as e:
        print(f"Error extracting listing from URL: {e}")
        return {
            'price': 0,
            'beds': 'N/A',
            'baths': 'N/A',
            'sqft': 'N/A',
            'lot_size': 'N/A', 
            'year_built': 'N/A',
            'dom': 'N/A',
            'photos_count': 0,
            'description': '',
            'ppsf': 0,
            'address': 'N/A'
        }

def extract_zip_from_url(listing_url: str) -> str:
    """Extract ZIP code from listing URL."""
    try:
        # Look for ZIP pattern in URL
        zip_match = re.search(r'/(\d{5})/', listing_url)
        if zip_match:
            return zip_match.group(1)
        return "10001"  # Default to NYC
    except:
        return "10001"

def search_comps_with_serp(listing_data: Dict, filters: Dict, zip_code: str, radius: int) -> List[Dict]:
    """Search for comparable properties using SERP API."""
    print("=== SEARCHING COMPS WITH SERP API ===")
    print(f"ZIP code: {zip_code}, Radius: {radius}")
    
    comps = []
    
    try:
        # Build search query for comparable properties
        listing_price = listing_data.get('price', 0)
        listing_beds = listing_data.get('beds', 'N/A')
        listing_baths = listing_data.get('baths', 'N/A')
        listing_sqft = listing_data.get('sqft', 'N/A')
        
        # Convert to numbers for calculations
        beds_num = float(re.sub(r'[^\d.]', '', listing_beds)) if listing_beds != 'N/A' else 0
        baths_num = float(re.sub(r'[^\d.]', '', listing_baths)) if listing_baths != 'N/A' else 0
        sqft_num = int(re.sub(r'[^\d]', '', listing_sqft)) if listing_sqft != 'N/A' else 0
        
        # Calculate price range
        min_price = int(listing_price * 0.9) if listing_price > 0 else 0
        max_price = int(listing_price * 1.1) if listing_price > 0 else 0
        
        # Build search query
        query_parts = [f"homes for sale {zip_code}"]
        
        if beds_num > 0:
            query_parts.append(f"{beds_num} bedroom")
        if baths_num > 0:
            query_parts.append(f"{baths_num} bathroom")
        if sqft_num > 0:
            query_parts.append(f"{sqft_num} sqft")
        if min_price > 0 and max_price > 0:
            query_parts.append(f"${min_price//1000}k to ${max_price//1000}k")
        
        query = " ".join(query_parts)
        
        print(f"Searching for: {query}")
        
        # Search using SERP API
        results = search_with_serp_api(query, location=f"{zip_code}, US", num_results=10)
        
        # Process results into comp format
        for i, result in enumerate(results[:10]):
            try:
                # Extract basic info from search result
                title = result.get('title', '')
                snippet = result.get('snippet', '')
                link = result.get('link', '')
                
                # Try to extract price from title or snippet
                price_text = title + " " + snippet
                price_match = re.search(r'\$[\d,]+', price_text)
                price = 0
                if price_match:
                    price_str = price_match.group().replace('$', '').replace(',', '')
                    try:
                        price = int(price_str)
                    except:
                        price = 0
                
                # Try to extract beds/baths from title or snippet
                beds = 'N/A'
                baths = 'N/A'
                sqft = 'N/A'
                
                # Look for bedroom info
                beds_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:bed|br|bedroom)', title + " " + snippet, re.IGNORECASE)
                if beds_match:
                    beds = beds_match.group(1)
                
                # Look for bathroom info
                baths_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:bath|ba|bathroom)', title + " " + snippet, re.IGNORECASE)
                if baths_match:
                    baths = baths_match.group(1)
                
                # Look for square footage
                sqft_match = re.search(r'(\d+(?:,\d+)*)\s*(?:sq\s*ft|sqft|square\s*feet)', title + " " + snippet, re.IGNORECASE)
                if sqft_match:
                    sqft = sqft_match.group(1).replace(',', '')
                
                # Calculate PPSF
                ppsf = 0
                if price > 0 and sqft != 'N/A':
                    try:
                        sqft_num = int(re.sub(r'[^\d]', '', sqft))
                        if sqft_num > 0:
                            ppsf = price // sqft_num
                    except:
                        pass
                
                comp_data = {
                    'price': price,
                    'beds': beds,
                    'baths': baths,
                    'sqft': sqft,
                    'address': title,
                    'ppsf': ppsf
                }
                
                print(f"Comp {i+1}: {comp_data}")
                comps.append(comp_data)
                
            except Exception as e:
                print(f"Error processing comp {i+1}: {e}")
                continue
        
        print(f"Found {len(comps)} comparable properties")
        return comps
        
    except Exception as e:
        print(f"Error searching comps with SERP API: {e}")
        return []

def fetch_listing_and_comps(listing_url: str, filters: Dict) -> Dict:
    """
    Fetch listing details and nearby comps using SERP API.
    
    This replaces the previous Ecosia scraping functionality with SERP API.
    """
    print(f"=== STARTING SERP API ANALYSIS ===")
    print(f"URL: {listing_url}")
    print(f"Filters: {filters}")
    
    try:
        # Extract property details from URL
        listing_data = extract_listing_from_url(listing_url)
        
        # Extract location info for comps search
        zip_code = filters.get('zip') or extract_zip_from_url(listing_url)
        print(f"Using ZIP code: {zip_code}")
        radius = filters.get('radius_miles', 1)
        
        # Search for comps using SERP API
        print("Searching for comparable properties using SERP API...")
        comps_data = search_comps_with_serp(listing_data, filters, zip_code, radius)
        
        result = {
            'listing': listing_data,
            'comps': comps_data,
            'analysis': analyze_data(listing_data, comps_data, filters.get('mode'))
        }
        
        print("=== SERP API ANALYSIS COMPLETED SUCCESSFULLY ===")
        return result
        
    except Exception as e:
        print(f"=== SERP API ANALYSIS FAILED ===")
        print(f"Error: {e}")
        print(f"Error type: {type(e)}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        raise e

# Legacy function removed - now using SERP API

# Legacy function removed - now using SERP API

# Legacy function removed - now using SERP API

def analyze_data(listing_data: Dict, comps_data: List[Dict], mode: str) -> Dict:
    """Analyze the listing data and generate insights."""
    print(f"=== ANALYZE DATA DEBUG ===")
    print(f"Listing data: {listing_data}")
    print(f"Comps data: {comps_data}")
    print(f"Mode: {mode}")
    
    if not comps_data:
        print("No comps data found, returning default response")
        return {
            'summary': 'No comparable properties found',
            'recommendations': ['Consider expanding search radius or adjusting filters'],
            'charts_data': {
                'price_comparison': {'labels': ['Listing'], 'data': [0]},
                'ppsf_comparison': {'labels': ['Listing'], 'data': [0]}
            },
            'metrics': {
                'avg_comp_price': 0,
                'avg_comp_ppsf': 0,
                'price_diff_pct': 0,
                'ppsf_diff_pct': 0,
                'comps_count': 0
            }
        }
    
    # Calculate metrics with safety checks
    comp_prices = []
    comp_ppsf = []
    
    for comp in comps_data:
        price = comp.get('price', 0)
        ppsf = comp.get('ppsf', 0)
        
        # Ensure values are numbers
        if isinstance(price, str):
            price = int(re.sub(r'[^\d]', '', price)) if price != "N/A" else 0
        if isinstance(ppsf, str):
            ppsf = int(re.sub(r'[^\d]', '', ppsf)) if ppsf != "N/A" else 0
            
        if price > 0:
            comp_prices.append(price)
        if ppsf > 0:
            comp_ppsf.append(ppsf)
    
    print(f"Comp prices: {comp_prices}")
    print(f"Comp PPSF: {comp_ppsf}")
    
    avg_price = sum(comp_prices) / len(comp_prices) if comp_prices else 0
    avg_ppsf = sum(comp_ppsf) / len(comp_ppsf) if comp_ppsf else 0
    
    listing_price = listing_data.get('price', 0)
    listing_ppsf = listing_data.get('ppsf', 0)
    
    # Ensure listing values are numbers
    if isinstance(listing_price, str):
        listing_price = int(re.sub(r'[^\d]', '', listing_price)) if listing_price != "N/A" else 0
    if isinstance(listing_ppsf, str):
        listing_ppsf = int(re.sub(r'[^\d]', '', listing_ppsf)) if listing_ppsf != "N/A" else 0
    
    print(f"Listing price: {listing_price}, Listing PPSF: {listing_ppsf}")
    print(f"Avg comp price: {avg_price}, Avg comp PPSF: {avg_ppsf}")
    
    # Price analysis with safety checks
    price_diff_pct = 0
    ppsf_diff_pct = 0
    
    if avg_price > 0:
        price_diff_pct = ((listing_price - avg_price) / avg_price * 100)
    if avg_ppsf > 0:
        ppsf_diff_pct = ((listing_ppsf - avg_ppsf) / avg_ppsf * 100)
    
    print(f"Price diff %: {price_diff_pct}, PPSF diff %: {ppsf_diff_pct}")
    
    # Generate mode-specific analysis
    analysis = generate_mode_analysis(mode, listing_data, comps_data, price_diff_pct, ppsf_diff_pct)
    
    # Ensure all chart data values are numbers
    chart_prices = [listing_price] + comp_prices
    chart_ppsf = [listing_ppsf] + comp_ppsf
    
    print(f"Chart prices: {chart_prices}")
    print(f"Chart PPSF: {chart_ppsf}")
    
    result = {
        'summary': analysis['summary'],
        'recommendations': analysis['recommendations'],
        'charts_data': {
            'price_comparison': {
                'labels': ['Listing'] + [f'Comp {i+1}' for i in range(len(comps_data))],
                'data': chart_prices
            },
            'ppsf_comparison': {
                'labels': ['Listing'] + [f'Comp {i+1}' for i in range(len(comps_data))],
                'data': chart_ppsf
            }
        },
        'metrics': {
            'avg_comp_price': avg_price,
            'avg_comp_ppsf': avg_ppsf,
            'price_diff_pct': price_diff_pct,
            'ppsf_diff_pct': ppsf_diff_pct,
            'comps_count': len(comps_data)
        }
    }
    
    print(f"Final result: {result}")
    return result

def generate_mode_analysis(mode: str, listing_data: Dict, comps_data: List[Dict], price_diff_pct: float, ppsf_diff_pct: float) -> Dict:
    """Generate mode-specific analysis using Gemini AI."""
    
    try:
        # Prepare data for Gemini
        listing_info = f"""
        Listing Details:
        - Price: ${listing_data.get('price', 0):,}
        - Beds: {listing_data.get('beds', 'N/A')}
        - Baths: {listing_data.get('baths', 'N/A')}
        - Square Feet: {listing_data.get('sqft', 'N/A')}
        - Price per Sq Ft: ${listing_data.get('ppsf', 0):,}
        - Address: {listing_data.get('address', 'N/A')}
        - Photos: {listing_data.get('photos_count', 0)}
        - Description: {listing_data.get('description', 'N/A')[:500]}...
        """
        
        comps_info = "\nComparable Properties:\n"
        for i, comp in enumerate(comps_data[:5], 1):  # Top 5 comps
            comps_info += f"""
            Comp {i}:
            - Price: ${comp.get('price', 0):,}
            - Beds: {comp.get('beds', 'N/A')}
            - Baths: {comp.get('baths', 'N/A')}
            - Square Feet: {comp.get('sqft', 'N/A')}
            - Price per Sq Ft: ${comp.get('ppsf', 0):,}
            - Address: {comp.get('address', 'N/A')}
            """
        
        market_metrics = f"""
        Market Analysis:
        - Price Difference vs Comps: {price_diff_pct:+.1f}%
        - PPSF Difference vs Comps: {ppsf_diff_pct:+.1f}%
        - Number of Comps Analyzed: {len(comps_data)}
        """
        
        # Generate prompts based on mode
        if mode == "explain_not_selling":
            prompt = f"""
            As a real estate expert, write a detailed analysis in 250 wordsexplaining why this property is not selling. Use the comparable properties data to support your analysis.
            
            {listing_info}
            {comps_info}
            {market_metrics}
            
            Write a narrative analysis that:
            1. Explains why the house isn't selling by comparing it to the comparable properties
            2. References specific comps (Comp 1, Comp 2, etc.) and their data to support your points
            3. Uses the price difference, PPSF difference, and other metrics to explain the market positioning
            4. Provides actionable insights based on the data
            
            Format as a detailed paragraph analysis, not bullet points. Make it conversational and data-driven.
            """
        
        elif mode == "competitor_analysis":
            prompt = f"""
            As a real estate expert, write a detailed competitive analysis of this property against its competitors. Use the comparable properties data to provide insights.
            
            {listing_info}
            {comps_info}
            {market_metrics}
            
            Write a narrative analysis that:
            1. Analyzes how this property compares to each competitor (Comp 1, Comp 2, etc.)
            2. Explains the competitive advantages and disadvantages based on the data
            3. Uses price, PPSF, and other metrics to show market positioning
            4. Provides strategic insights for competing effectively in this market
            
            Format as a detailed paragraph analysis, not bullet points. Make it conversational and data-driven.
            """
        
        elif mode == "quick_comps":
            prompt = f"""
            As a real estate expert, write a detailed comparable analysis and fair price estimate. Use the comparable properties data to justify your pricing analysis.
            
            {listing_info}
            {comps_info}
            {market_metrics}
            
            Write a narrative analysis that:
            1. Analyzes the comparable properties (Comp 1, Comp 2, etc.) to determine fair market value
            2. Explains how each comp supports or challenges the current pricing
            3. Uses PPSF, price ranges, and other metrics to justify the fair price estimate
            4. Provides a clear fair price range with supporting data
            
            Format as a detailed paragraph analysis, not bullet points. Make it conversational and data-driven.
            """
        
        elif mode == "price_drop_strategy":
            prompt = f"""
            As a real estate expert, write a detailed price drop strategy analysis in 250 words. Use the comparable properties data to justify your pricing recommendations.
            
            {listing_info}
            {comps_info}
            {market_metrics}
            
            Write a narrative analysis that:
            1. Analyzes whether a price drop is needed by comparing to comparable properties
            2. References specific comps (Comp 1, Comp 2, etc.) to support pricing strategy
            3. Uses price differences and market metrics to justify recommendations
            4. Provides specific pricing strategy with timing and rationale
            
            Format as a detailed paragraph analysis, not bullet points. Make it conversational and data-driven.
            """
        

        
        else:
            prompt = f"""
            As a real estate expert, write a detailed market analysis in 250 words. Use the comparable properties data to provide comprehensive market insights.
            
            {listing_info}
            {comps_info}
            {market_metrics}
            
            Write a narrative analysis that:
            1. Analyzes the overall market position based on comparable properties
            2. References specific comps (Comp 1, Comp 2, etc.) to support market insights
            3. Uses price trends, PPSF analysis, and other metrics to explain market dynamics
            4. Provides strategic recommendations based on the market data
            
            Format as a detailed paragraph analysis, not bullet points. Make it conversational and data-driven.
            """
        
        # Generate response using Gemini
        response = model.generate_content(prompt)
        response_text = response.text.strip()
        
        # Return the narrative analysis directly
        return {
            'summary': response_text,
            'recommendations': [response_text]  # Keep as array for compatibility
        }
            
    except Exception as e:
        print(f"Error generating AI analysis: {e}")
        # Fallback to basic analysis
        return {
            'summary': f'Analysis completed. Price difference: {price_diff_pct:+.1f}%',
            'recommendations': [
                'Review comparable properties',
                'Consider market conditions',
                'Evaluate pricing strategy',
                'Consult with real estate professional'
            ]
        }

@app.route('/')
def index():
    nonce = generate_csp_nonce()
    response = make_response(render_template('index.html', nonce=nonce))
    response, _ = set_csp_headers(response, nonce)
    return response

@app.route('/analyze', methods=['POST'])
def analyze():
    print("=== ANALYZE ENDPOINT CALLED ===")
    try:
        data = request.get_json()
        mode = data.get('mode')
        listing_url = data.get('listing_url')
        filters = data.get('filters', {})
        
        print(f"Request data: mode={mode}, url={listing_url}, filters={filters}")
        
        if not listing_url:
            return jsonify({'success': False, 'error': 'Listing URL is required'})
        
        # Run the analysis
        try:
            result = fetch_listing_and_comps(listing_url, filters)
        except Exception as e:
            print(f"Error during analysis: {e}")
            raise e
        
        print(f"Analysis result: {result}")
        
        # Store result with unique ID
        run_id = str(uuid.uuid4())
        analysis_results[run_id] = {
            'timestamp': datetime.now().isoformat(),
            'mode': mode,
            'listing_url': listing_url,
            'filters': filters,
            'result': result
        }
        
        # Debug the response data
        response_data = {
            'success': True,
            'run_id': run_id,
            'summary': result['analysis']['summary'],
            'recommendations': result['analysis']['recommendations'],
            'charts_data': result['analysis']['charts_data'],
            'metrics': result['analysis']['metrics'],
            'listing': result['listing'],
            'comps': result['comps']
        }
        
        print(f"Response data being sent: {response_data}")
        print(f"Response data keys: {list(response_data.keys())}")
        print(f"Summary length: {len(response_data['summary']) if response_data['summary'] else 0}")
        print(f"Comps count: {len(response_data['comps']) if response_data['comps'] else 0}")
        
        return jsonify(response_data)
        
    except Exception as e:
        print(f"=== ANALYZE ENDPOINT ERROR ===")
        print(f"Error: {e}")
        print(f"Error type: {type(e)}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        
        error_message = f"Scraping failed: {str(e)}"
        if "timeout" in str(e).lower():
            error_message = "Page load timeout. Please check the URL and try again."
        elif "not found" in str(e).lower():
            error_message = "Page not found. Please check the Redfin URL."
        elif "network" in str(e).lower():
            error_message = "Network error. Please check your internet connection."
        elif "targetclosederror" in str(e).lower() or "target closed" in str(e).lower():
            error_message = "Browser connection lost. Please try again."
        elif "browser connection lost" in str(e).lower():
            error_message = "Browser connection lost. Please try again."
        elif "page is closed" in str(e).lower():
            error_message = "Page connection lost. Please try again."
        
        return jsonify({'success': False, 'error': error_message})

@app.route('/export/csv')
def export_csv():
    run_id = request.args.get('run_id')
    if run_id not in analysis_results:
        return jsonify({'success': False, 'error': 'Analysis not found'})
    
    result = analysis_results[run_id]['result']
    
    # Create CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow(['Type', 'Price', 'Beds', 'Baths', 'Sqft', 'PPSF', 'Address'])
    
    # Write listing
    listing = result['listing']
    writer.writerow(['Listing', listing.get('price', ''), listing.get('beds', ''), 
                    listing.get('baths', ''), listing.get('sqft', ''), listing.get('ppsf', ''), ''])
    
    # Write comps
    for comp in result['comps']:
        writer.writerow(['Comp', comp.get('price', ''), comp.get('beds', ''), 
                        comp.get('baths', ''), comp.get('sqft', ''), comp.get('ppsf', ''), comp.get('address', '')])
    
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'comps_analysis_{run_id[:8]}.csv'
    )

@app.route('/export/pdf')
def export_pdf():
    run_id = request.args.get('run_id')
    if run_id not in analysis_results:
        return jsonify({'success': False, 'error': 'Analysis not found'})
    
    result = analysis_results[run_id]['result']
    analysis_data = analysis_results[run_id]
    
    # Generate print-ready HTML
    html_content = render_template('pdf_report.html', 
                                 result=result, 
                                 analysis_data=analysis_data,
                                 run_id=run_id)
    
    return html_content

if __name__ == '__main__':
    app.run(debug=True, port=5001)
