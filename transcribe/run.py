"""transcribe/*.mp3 -> *.json (Groq whisper-large-v3, so'z vaqtlari). GROQ_API_KEY faqat secretda."""
import glob, json, os, subprocess
key = os.environ["GROQ_API_KEY"]
for f in glob.glob("transcribe/*.mp3"):
    out = f[:-4] + ".json"
    if os.path.exists(out):
        continue
    r = subprocess.run(["curl", "-sS", "https://api.groq.com/openai/v1/audio/transcriptions",
        "-H", f"Authorization: Bearer {key}", "-F", f"file=@{f}", "-F", "model=whisper-large-v3",
        "-F", "language=uz", "-F", "response_format=verbose_json",
        "-F", "timestamp_granularities[]=word", "-F", "timestamp_granularities[]=segment"],
        capture_output=True, text=True)
    d = json.loads(r.stdout)
    d.pop("x_groq", None)
    json.dump(d, open(out, "w"), ensure_ascii=False, indent=1)
    print(out, (d.get("text") or str(d))[:300])
