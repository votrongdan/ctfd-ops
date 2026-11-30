import json
import re
import sys

import requests


def read_flag(data):
    field = re.search(rb'"secret_flag"\s*:\s*("(?:\\.|[^"\\])*")', data)
    return json.loads(field[1]) if field else None

def solve(target_url):
    pcap_url = target_url.rstrip('/') + '/download/evidence.pcap'
    print(f"[*] Downloading PCAP file from {pcap_url}...")
    res = requests.get(pcap_url, timeout=15)
    
    if res.status_code != 200:
        print(f"[-] Download failed with status {res.status_code}")
        return False

    flag = read_flag(res.content)
    if flag:
        print(f"[+] Found Flag in PCAP: {flag}")
        return True

    # Alternatively test via online string search API
    search_url = target_url.rstrip('/') + '/api/search_pcap?query=flag'
    s_res = requests.get(search_url, timeout=15)
    if s_res.status_code == 200:
        results = s_res.json().get("results", [])
        for r in results:
            flag = read_flag(r.encode())
            if flag:
                print(f"[+] Found Flag via Search API: {flag}")
                return True

    print("[-] Flag not found in PCAP")
    return False

if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8003"
    success = solve(target)
    sys.exit(0 if success else 1)
