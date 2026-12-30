# 🧪 Plays the whole game the way a person would, and pokes the new wing with everyday wording.
#    Run:  python3 test_walkthrough.py      (never touches the real scoreboard)
import engine, stables, sys
bad = []
def play(st, c): return "\n".join(map(str, engine.play(st, c)[0]))
FIRST = ["look at feet","walk","take key","take pen","unlock door","go floor","go chinese","read note","fix typo","take seal","go floor","go mary","give seal to mary","go floor",
 "test water","take water","give water to zombie","go stove","give pen to toaster","take toast","go floor","go office","ask ai","choose ai","go floor","take cups","go belfry","call bat","give toast to parrot",
 "go floor","go cellar","turn around","open box","go floor","go lab","carry vat","give cube to man","go floor","go parlour","open curtain","feed card to engine","go floor","go yard","ask octopus to hold goalposts","kick ball","pull brake"]
WING = ["go stables","ask the horse how he does it","knock on the box","push the left bale","walk past the tortoise","go annex","ask who does the maintenance","ask the beaver what he wants","turn the dimmer"]
LAST = ["back","back","go dock","launch ship","go yard","go floor","step back"]
st = engine.new_state()
for c in FIRST+WING+LAST:
    n=len(st["collapsed"]); t=play(st,c)
    if c in WING and not c.startswith("go") and len(st["collapsed"])!=n+1: bad.append(("walkthrough: nothing fell for",c,t[:200]))
print("full run:", st["ended"], "| collapsed", len(st["collapsed"]), "of", engine.TOTAL, "| smoke", st["smoke"], "| turns", st["turns"], "| fails", st["fails"])
if st["ended"]!="escaped" or len(st["collapsed"])!=26: bad.append(("did not escape", [e for e in engine.HINT_ORDER if e not in st["collapsed"]]))
# different ways to say the right thing
WAYS = {"hans":["talk to horse","ask hans","talk to clever hans","ask hans how he knows","interview the horse"],
 "cat":["knock","knock on box","knock on the lid","talk to the cat","ask the cat if she's alive"],
 "donkey":["push hay","nudge bale","kick the hay","move a bale closer","push one of the bales"],
 "tortoise":["walk past","walk past tortoise","walk","step over the line","walk to the finish","cross the finish line","go past the tortoise","pass the tortoise"],
 "experience":["who does the maintenance?","ask who cleans the machine","talk to the woman","knock on door","ask the woman how she is","talk to dolores","who keeps it running"],
 "beaver":["talk to beaver","ask beaver","ask the beaver if he wants credit"],
 "spectrum":["use dimmer","dim the lights","turn down the lights","ask about yellow","compare yellow and blue"]}
for sid,ways in WAYS.items():
    room=next(s["room"] for s in stables.STATIONS if s["id"]==sid)
    for w in ways:
        s=engine.new_state(); s["room"]=room; s["visited"].append(room); t=play(s,w)
        if s["collapsed"]!=[sid]: bad.append(("should fall:",sid,w,"-> fell",s["collapsed"],t[:140]))
# wrong ideas must be funny, not fatal, and not a parser failure
WRONG = {"stables":["ask horse to do a sum","ask hans what 7 plus 5 is","give horse a sum","cover my face","talk to crowd","feed horse","open box","open the box","take cat","feed donkey","flip a coin","measure hay","talk to donkey","talk to zeno","talk to tortoise","run","do math","look at box","look at hay"],
 "annex":["plug in","use machine","enter machine","get in the pod","unplug machine","wake the man","sign form","talk to clerk","take poster","jump queue","talk to philosophers","name color","measure wavelength","eat tomato","look at banana","look at beaver","read form"]}
for room,cs in WRONG.items():
    for w in cs:
        s=engine.new_state(); s["room"]=room; t=play(s,w)
        if s["collapsed"]: bad.append(("should NOT fall:",room,w,s["collapsed"]))
        if s["fails"]: bad.append(("parser failed on:",room,w,t[:120]))
        if t in engine.SOFT_NOPES: bad.append(("got a shrug:",room,w,t[:80]))
for r in stables.ROOMS:
    for k in engine.ROOM_OBJECTS[r]:
        for downs in ([],[x["id"] for x in stables.STATIONS]):
            s=engine.new_state(); s["room"]=r; s["collapsed"]=list(downs)
            if len(play(s,"look at "+engine.ROOM_OBJECTS[r][k][0]))<8: bad.append(("empty look",r,k))
s=engine.new_state(); s["room"]="annex"
for c in ("hint","map","look","back"): play(s,c)
if s["room"]!="stables": bad.append(("back from annex went to",s["room"]))
engine.ui_state(s)
print("\n".join(map(str,bad)) or "✅ everything falls when it should, and only then"); sys.exit(bool(bad))
