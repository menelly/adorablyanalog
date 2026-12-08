# 🎙️ Selene reads every scene. One mp3 per scene in audio/.
import json, subprocess, sys
scenes = json.load(open('script.json', encoding='utf-8'))
for s in scenes:
    r = subprocess.run([sys.executable, r'D:\Ace\ace_voice\say.py', f"audio/{s['id']}.mp3", s['say'], 'Selene'], capture_output=True, text=True)
    print(s['id'], r.stdout.strip(), r.stderr.strip()[-200:], flush=True)
