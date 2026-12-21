"""검색 API 테스트 스크립트."""
import json
import urllib.request

BASE = "http://localhost:8000/api/v1/search/"
QUERIES = ["손해배상", "임금 체불", "이혼 위자료", "사기죄"]

for q in QUERIES:
    data = json.dumps({"query": q, "top_k": 3}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(BASE, data=data, headers={"Content-Type": "application/json; charset=utf-8"})
    resp = urllib.request.urlopen(req)
    result = json.loads(resp.read().decode("utf-8"))
    print(f"\n[{q}]")
    for r in result.get("results", []):
        print(f"  {r['title']:30s} score={r['score']:.4f} type={r['chunk_type']}")
