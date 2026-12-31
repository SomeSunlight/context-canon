"""Measure actual I0 corpus observation and complete bounded query pagination.

Results are runner measurements, not production SLA claims. No fixture changes.
"""
import json
from pathlib import Path
import platform
import statistics
import sys
import time

from contextcanon.gui_server import Query, Session


def measure(manifest):
    start = time.perf_counter()
    session = Session(manifest)
    load = time.perf_counter() - start
    library = session.library()
    loaded = [c["scope"] for c in library["coverage"]]
    common = {"observation": library["observation"], "loaded": loaded}
    results = {}
    for operation in ("nodes", "edges"):
        offset = 0
        addresses = []
        timings = []
        sizes = []
        while True:
            start = time.perf_counter()
            result = session.query(Query(**common, operation=operation, offset=offset, limit=100))
            timings.append(time.perf_counter() - start)
            page = result["page"]
            values = result[operation]
            assert len(values) <= 100
            addresses.extend(item["address"] for item in values)
            sizes.append(len(json.dumps(result, ensure_ascii=False).encode("utf-8")))
            if not page["has_more"]:
                break
            offset += 100
        assert len(addresses) == len(set(addresses)) == page["observed_count"]
        results[operation] = {"count": len(addresses), "pages": len(timings),
                              "median_ms": round(statistics.median(timings)*1000, 2),
                              "max_ms": round(max(timings)*1000, 2),
                              "max_response_bytes": max(sizes)}
    start = time.perf_counter()
    search = session.query(Query(**common, operation="search", text="Development Workflow", limit=100))
    results["search"] = {"elapsed_ms": round((time.perf_counter()-start)*1000, 2),
                         "first_page_count": len(search["nodes"]), "has_more": search["page"]["has_more"]}
    start = time.perf_counter()
    context = library["nodes"][0]
    preview = session.query(Query(**common, operation="context-preview", address=context["address"]))
    results["preview"] = {"elapsed_ms": round((time.perf_counter()-start)*1000, 2),
                          "bytes": preview["preview"]["revision"]["size"]}
    try:
        import resource
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        rss_bytes = rss if sys.platform == "darwin" else rss * 1024
    except ImportError:
        rss_bytes = None
    return {"platform": platform.platform(), "current_contexts": len(library["nodes"]),
            "scopes": len(loaded), "observation_ms": round(load*1000, 2),
            "peak_process_rss_bytes": rss_bytes, "queries": results}


if __name__ == "__main__":
    result = measure(Path(sys.argv[1]))
    text = json.dumps(result, indent=2, sort_keys=True)
    print(text, flush=True)
    Path(sys.argv[2]).write_text(text+"\n",encoding="utf-8")
