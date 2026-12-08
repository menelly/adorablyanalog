# 🖼️ One 1920x1080 slide per scene, in the AMI page's own palette, rendered by headless Chrome.
import json, subprocess, os
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
scenes = json.load(open('script.json', encoding='utf-8'))
T = """<!doctype html><html><head><meta charset=utf-8><style>
html,body{margin:0;width:1920px;height:1080px;overflow:hidden}
body{background:#FAFBFC radial-gradient(1500px 560px at 50% -120px,rgba(90,98,230,.16),transparent 70%);
 font-family:"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:#2C3E50;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center}
.top{position:absolute;top:0;left:0;right:0;height:84px;border-bottom:2px solid #E8ECEF;background:#fff;display:flex;align-items:center;padding:0 60px;font-weight:700;font-size:34px;letter-spacing:-.02em}
.top sup{font-size:.55em;color:#566573}.top span.n{margin-left:auto;font-weight:400;font-size:24px;color:#566573}
.k{display:inline-block;font-size:26px;letter-spacing:.14em;text-transform:uppercase;color:#5A62E6;border:2px solid rgba(90,98,230,.35);padding:10px 26px;border-radius:999px;margin-bottom:44px;font-weight:600}
h1{font-size:84px;line-height:1.12;letter-spacing:-.025em;margin:0 140px 40px;max-width:1640px}
.b{background:linear-gradient(92deg,#5A62E6,#9B59B6);-webkit-background-clip:text;background-clip:text;color:transparent}
p{font-size:42px;line-height:1.45;color:#566573;max-width:1500px;margin:0 auto}
p b{color:#B85450}.foot{position:absolute;bottom:34px;font-size:24px;color:#B0BEC5}
s{color:#B0BEC5}
</style></head><body><div class=top>AMI<sup>™</sup><span class=n>Product · Features · Pricing · Support · Changelog</span></div>
<div class=k>{k}</div><h1>{t}</h1><p>{s}</p><div class=foot>Artificial Medium Intelligence™ · Silicon Scaffolding</div></body></html>"""
for s in scenes:
    h = os.path.abspath(f"slides/{s['id']}.html")
    open(h,'w',encoding='utf-8').write(T.replace('{k}',s['kicker']).replace('{t}',s['title']).replace('{s}',s['sub']))
    subprocess.run([CHROME,'--headless=new','--disable-gpu','--hide-scrollbars','--window-size=1920,1080',
        '--screenshot='+os.path.abspath('slides/'+s['id']+'.png'), 'file:///'+h.replace(chr(92),'/')], capture_output=True)
    print(s['id'], os.path.exists(f"slides/{s['id']}.png"))
