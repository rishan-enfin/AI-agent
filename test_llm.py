from app.services.llm_parser import parse_prompt
import time

start = time.time()
result = parse_prompt("Find Python developers")
elapsed = time.time() - start
print(f"Time: {elapsed:.2f}s")
print(result)
