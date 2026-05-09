from collections import deque

queue = deque([
    ("ReqA", 5),
    ("ReqB", 3),
    ("ReqC", 7)
])

step = 0

while queue:

    req, remaining = queue.popleft()

    print(f"Step {step}: Processing {req}")

    remaining -= 1

    if remaining > 0:
        queue.append((req, remaining))

    step += 1