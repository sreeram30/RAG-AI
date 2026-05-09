import json
import time
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
import uvicorn

app = FastAPI()

@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    body = await request.json()
    messages = body.get("messages", [])
    stream = body.get("stream", False)
    user_query = messages[-1]["content"] if messages else "Hello"

    print(f"Received query: {user_query}")

    def generate_response():
        full_text = f"This is a mock response from CloudHalo. You asked: '{user_query}'. Your UI looks great!"
        if stream:
            for word in full_text.split():
                chunk = {
                    "choices": [{
                        "delta": {"content": word + " "},
                        "index": 0,
                        "finish_reason": None
                    }]
                }
                yield f"data: {json.dumps(chunk)}\n\n"
                time.sleep(0.1)
            yield "data: [DONE]\n\n"
        else:
            return {
                "choices": [{
                    "message": {"content": full_text},
                    "finish_reason": "stop"
                }]
            }

    if stream:
        return StreamingResponse(generate_response(), media_type="text/event-stream")
    else:
        return generate_response()

if __name__ == "__main__":
    print("🚀 Mock AI Server starting on http://localhost:8001")
    print("This server mimics vLLM so you can test your UI without a GPU.")
    uvicorn.run(app, host="0.0.0.0", port=8001)
