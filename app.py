import tempfile
import base64
import io
import subprocess
import wave
import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from pocketsphinx import Decoder
from starlette.concurrency import run_in_threadpool
from agent import ask, key

app = FastAPI()


@app.get("/")
def index():
    return FileResponse("index.html")


class Query(BaseModel):
    question: str = Field(min_length=1, max_length=400)
    speak: bool = False


def synthesize(text):
    # Pass only the final, redacted response as plain text to Flite.
    with tempfile.NamedTemporaryFile() as f:
        f.write(text.encode())
        f.flush()
        audio = subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                f"flite=textfile={f.name}:voice=slt",
                "-f",
                "wav",
                "-",
            ],
            stdout=subprocess.PIPE,
            check=True,
            timeout=8,
        )
    return base64.b64encode(audio.stdout).decode()


@app.post("/ask")
async def query(body: Query):
    result = await ask(body.question)
    if body.speak:
        try:
            result["audio"] = await run_in_threadpool(synthesize, result["answer"])
        except subprocess.SubprocessError:
            result["audio"] = None
    return result


def decode(data):
    d = Decoder()
    d.start_utt()
    d.process_raw(data, False, True)
    d.end_utt()
    return d.hyp().hypstr if d.hyp() else ""


@app.post("/listen")
async def listen(request: Request):
    data = bytearray()
    async for part in request.stream():
        if len(data) + len(part) > 512000:
            raise HTTPException(413)
        data.extend(part)
    if len(data) < 3200 or len(data) % 2:
        raise HTTPException(400)
    if key:
        buf = io.BytesIO()
        with wave.open(buf, "wb") as f:
            f.setparams((1, 2, 16000, 0, "NONE", ""))
            f.writeframes(bytes(data))
        async with httpx.AsyncClient(timeout=20) as client:
            res = await client.post(
                "https://api.openai.com/v1/audio/transcriptions",
                headers={"Authorization": "Bearer " + key},
                data={"model": "whisper-1", "language": "en"},
                files={"file": ("clip.wav", buf.getvalue(), "audio/wav")},
            )
            if res.is_error:
                raise HTTPException(502)
            text = res.json()["text"]
    else:
        text = await run_in_threadpool(decode, bytes(data))
    return {"text": text[:400] if len(text) <= 400 else ""}
