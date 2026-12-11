from fastapi import FastAPI

app = FastAPI()

@app.get('/')
async def root():
    return 'Hello World'

# ________________________________________STREAM API Example__________________________________________

# Run:  pip install "fastapi[standard]"
#       fastapi dev chatbot_stream.py
# Open: http://127.0.0.1:8000
# """
# import asyncio
# import json

# from fastapi import FastAPI
# from fastapi.responses import HTMLResponse, StreamingResponse
# from pydantic import BaseModel, Field

# app = FastAPI()


# class ChatRequest(BaseModel):
#     message: str = Field(min_length=1, max_length=2000)


# def sse(kind: str, text: str = "") -> str:
#     """Format one Server-Sent Event."""
#     return f"data: {json.dumps({'type': kind, 'text': text})}\n\n"


# async def run_chat(message: str):
#     try:
#         yield sse("status", "Reading your question...")
#         await asyncio.sleep(1)          # replace with real work
#         yield sse("status", "Searching documents...")
#         await asyncio.sleep(1)          # e.g. database or vector search
#         yield sse("status", "Writing the answer...")
#         await asyncio.sleep(0.5)

#         # Replace with your model's async streaming call
#         for word in f"You asked: {message}. Here is a demo answer.".split():
#             yield sse("token", word + " ")
#             await asyncio.sleep(0.1)

#         yield sse("done")
#     except Exception:
#         yield sse("error", "Something went wrong. Please try again.")


# @app.post("/chat")
# async def chat(request: ChatRequest):
#     return StreamingResponse(
#         run_chat(request.message),
#         media_type="text/event-stream",
#         headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
#     )


# PAGE = """<!doctype html>
# <meta name="viewport" content="width=device-width, initial-scale=1">
# <title>Streaming chat</title>
# <style>
#   :root { color-scheme: light dark; }
#   body { font-family: system-ui, sans-serif; max-width: 36rem; margin: 2rem auto; padding: 0 1rem; }
#   #status { opacity: .65; min-height: 1.5em; }
#   input { width: 70%; padding: .5rem; font: inherit; }
#   button { padding: .5rem 1rem; font: inherit; }
# </style>
# <form id="form">
#   <input id="msg" aria-label="Message" placeholder="Ask something" required>
#   <button id="send">Send</button>
# </form>
# <p id="status" role="status"></p>
# <p id="answer"></p>
# <script>
# const $ = id => document.getElementById(id);

# $("form").onsubmit = async e => {
#   e.preventDefault();
#   $("send").disabled = true;
#   $("answer").textContent = $("status").textContent = "";
#   let finished = false;
#   try {
#     const res = await fetch("/chat", {
#       method: "POST",
#       headers: {"Content-Type": "application/json"},
#       body: JSON.stringify({message: $("msg").value})
#     });
#     if (!res.ok) throw new Error(res.status);
#     const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
#     let buffer = "";
#     while (true) {
#       const {value, done} = await reader.read();
#       if (done) break;
#       buffer += value;
#       const events = buffer.split("\\n\\n");
#       buffer = events.pop();               // keep any half-received event
#       for (const raw of events) {
#         const {type, text} = JSON.parse(raw.slice(6));
#         if (type === "status" || type === "error") $("status").textContent = text;
#         if (type === "token") $("answer").textContent += text;
#         if (type === "done") $("status").textContent = "";
#         if (type === "done" || type === "error") finished = true;
#       }
#     }
#     if (!finished) throw new Error("cut off");
#   } catch {
#     $("status").textContent = "The reply was interrupted. Please try again.";
#   } finally {
#     $("send").disabled = false;
#   }
# };
# </script>
# """


# @app.get("/", response_class=HTMLResponse)
# def home():
#     return PAGE
# _____________________________________________________________________________________________________