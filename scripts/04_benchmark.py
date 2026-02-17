import time
from torch import mean

def benchmark_search():
    queries = ["battery life", "camera quality", ...]
    times = []
    
    for query in queries:
        start = time.time()
        results = semantic_search(query)
        times.append(time.time() - start)
    
    print(f"Avg search time: {mean(times):.3f}s")
    print(f"Min: {min(times):.3f}s, Max: {max(times):.3f}s")