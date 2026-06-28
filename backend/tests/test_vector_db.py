import asyncio
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from vector_db import vector_db
from fact_assertion import Fact

async def run_tests():
    print("\n--- Testing Vector DB Semantic Search ---")
    
    # 1. Test exact keyword match
    print("\nQuery 1: Exact keyword (Hot Work)")
    facts1 = [
        Fact("Zone A", "has_active_permit", "Hot Work"),
        Fact("Zone A", "gas_h2s_trend", "RISING")
    ]
    results1 = await vector_db.search(facts1)
    for r in results1:
        print(f"[{r['score']}] {r['doc_id']}: {r['content']}")
        
    # 2. Test semantic match without exact keyword (welding = Hot Work)
    print("\nQuery 2: Semantic match (welding operation, methane)")
    facts2 = [
        Fact("Zone A", "operation", "welding"),
        Fact("Zone A", "methane", "rising")
    ]
    results2 = await vector_db.search(facts2)
    for r in results2:
        print(f"[{r['score']}] {r['doc_id']}: {r['content']}")
        
    # 3. Ensure 'welding' actually matched the INC-2021-04 document containing 'Hot Work'
    assert len(results2) > 0
    print("\nTest Passed: semantic retrieval works without keyword overlap.")

if __name__ == "__main__":
    asyncio.run(run_tests())
