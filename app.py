import requests
import json
import csv
import time
import hashlib
import sys
import os

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
MODEL_LOCAL = os.getenv("EDGEGUARD_MODEL", "llama3")

CACHE_FILE = "local_cache.json"
TELEMETRY_FILE = "telemetry.csv"

RED = '\033[1;31m'
GREEN = '\033[1;32m'
YELLOW = '\033[1;33m'
BLUE = '\033[1;34m'
NC = '\033[0m'

def get_hash(text):
    """Generate a short hash for cache matching."""
    return hashlib.md5(text.encode()).hexdigest()[:8]

def load_cache():
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, 'r') as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return {}
    return {}

def save_cache(cache):
    with open(CACHE_FILE, 'w') as f:
        json.dump(cache, f, indent=4)

def log_telemetry(query_hash, path, exec_time, tokens, status):
    """Write routing metrics to the persistent CSV."""
    file_exists = os.path.isfile(TELEMETRY_FILE)
    with open(TELEMETRY_FILE, mode='a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(['Timestamp', 'Query Hash', 'Routing Path', 'Execution Time (s)', 'Tokens Saved', 'Status'])
        
        timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
        writer.writerow([timestamp, query_hash, path, round(exec_time, 2), tokens, status])

def classify_intent(query):
    """Zero-cost local intent classification."""
    prompt = f"Classify the following prompt into ONE of these categories: 'CODE', 'MATH', 'SUMMARY', or 'GENERAL'. Respond with ONLY the category word.\n\nPrompt: {query}"
    payload = {"model": MODEL_LOCAL, "prompt": prompt, "stream": False}
    
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=15)
        if response.status_code == 200:
            result = response.json().get("response", "").strip().upper()
            for valid in ['CODE', 'MATH', 'SUMMARY', 'GENERAL']:
                if valid in result:
                    return valid
        return "GENERAL"
    except requests.exceptions.RequestException as e:
        return f"ERROR: {str(e)}"

def execute_edge(query):
    """Execute on local hardware via Ollama."""
    payload = {"model": MODEL_LOCAL, "prompt": query, "stream": False}
    response = requests.post(OLLAMA_URL, json=payload, timeout=60)
    response.raise_for_status()
    data = response.json()
    
    tokens_saved = int(len(data.get("response", "").split()) * 1.3)
    return data.get("response", ""), tokens_saved

def execute_cloud(query):
    """Simulated cloud call: returns fixed text and contacts no service."""
    return "[simulated cloud response]", 0

def process_query(query):
    """Main routing orchestration logic."""
    start_time = time.time()
    q_hash = get_hash(query)
    
    print(f"\n{BLUE}--- Processing Query: '{query[:45]}...' ---{NC}")
    
    cache = load_cache()
    if q_hash in cache:
        exec_time = time.time() - start_time
        saved_tokens = cache[q_hash].get("tokens", 50)
        print(f"{GREEN}[+] CACHE HIT! Query found in local storage.{NC}")
        print(f"{BLUE}>> Time: {exec_time:.2f}s | Path: CACHE | Tokens Saved: {saved_tokens}{NC}")
        log_telemetry(q_hash, "CACHE", exec_time, saved_tokens, "SUCCESS")
        return
        
    intent = classify_intent(query)
    print(f"{YELLOW}[*] Intent Classified as: {intent}{NC}")
    
    try:
        if intent in ["CODE", "MATH"]:
            print(f"{RED}[!] Complex Intent. Routing to the cloud path (simulated)...{NC}")
            result, tokens = execute_cloud(query)
            path = f"REMOTE-{intent}"
        elif "ERROR" in intent:
            print(f"{RED}[!] Edge Connection Failure. Falling back to the cloud path (simulated)...{NC}")
            result, tokens = execute_cloud(query)
            path = "REMOTE-ERROR_FALLBACK"
        else:
            print(f"{GREEN}[+] Basic Intent. Attempting local edge generation...{NC}")
            result, tokens = execute_edge(query)
            path = "LOCAL-EDGE"
            
        exec_time = time.time() - start_time
        
        cache[q_hash] = {"response": result, "tokens": tokens}
        save_cache(cache)
        
        print(f"{BLUE}>> Time: {exec_time:.2f}s | Path: {path} | Tokens Saved: {tokens}{NC}")
        log_telemetry(q_hash, path, exec_time, tokens, "SUCCESS")
        
    except Exception as e:
        exec_time = time.time() - start_time
        print(f"{RED}[-] Routing Failed: {str(e)}{NC}")
        log_telemetry(q_hash, "FAILED", exec_time, 0, "ERROR")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python app.py <queries.json>")
        sys.exit(1)
        
    input_file = sys.argv[1]
    if not os.path.exists(input_file):
        print(f"{RED}Error: {input_file} not found.{NC}")
        sys.exit(1)
        
    with open(input_file, 'r') as f:
        queries = json.load(f)
        
    for q in queries:
        process_query(q)
        
    print(f"\n{GREEN}=== BATCH COMPLETE ==={NC}")
    print(f"{BLUE}Telemetry saved to: {TELEMETRY_FILE}{NC}")