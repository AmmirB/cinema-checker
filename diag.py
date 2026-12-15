import requests, sys
URL = "https://princecharlescinema.com/whats-on/"
print("runner IP:", requests.get("https://api.ipify.org").text)
CHROME = {
 "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
 "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
 "Accept-Language": "en-GB,en;q=0.9",
 "Accept-Encoding": "gzip, deflate, br",
 "Upgrade-Insecure-Requests": "1",
 "Sec-Fetch-Dest": "document", "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Site": "none", "Sec-Fetch-User": "?1",
}
def show(name, r):
    print(f"\n=== {name}: {r.status_code} len={len(r.text)} liveeventtitle={r.text.count('liveeventtitle')}")
    for h in ("server","cf-ray","cf-mitigated","x-sucuri-id","x-sucuri-block","x-cache","via","x-powered-by"):
        if h in r.headers: print(f"  {h}: {r.headers[h]}")
    if r.status_code != 200: print("  body:", r.text[:600].replace("\n"," "))
for name, h in [("original UA", {"User-Agent":"Mozilla/5.0"}), ("full chrome headers", CHROME)]:
    try: show(name, requests.get(URL, headers=h, timeout=30))
    except Exception as e: print(name, "ERR", e)
try:
    from curl_cffi import requests as cr
    show("curl_cffi impersonate chrome", cr.get(URL, impersonate="chrome", timeout=30))
except Exception as e: print("curl_cffi ERR", e)
