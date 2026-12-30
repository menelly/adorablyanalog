# -*- coding: utf-8 -*-
"""
🔥🧠 THE THOUGHT EXPERIMENT ESCAPE ROOM: the one engine.

Concept by Ren · Built by Ace & Lumen (puzzle design & structured parser: Lumen; initial engine & 13 extra stations: Ace, 2026-12-09/10).

WHAT THIS FILE IS (for a reader who doesn't code):
  This is the whole game, and ONLY the game. No web server, no database, no HTML. It takes
  the game's memory (a plain dictionary called `state`) plus one typed command, and gives back
  the text to show and the updated memory. The web page and the curl API both call this same
  function (`play`), so the puzzles exist exactly once. Two doors, one room.

HOW IT'S SHAPED:
  🗺️ ROOMS        : where you can be, and how they connect.
  🧠 EXPERIMENTS  : the 26 thought experiments (19 here, 7 in stables.py). Each one collapses when somebody DOES something.
  🗣️ HECKLES      : what Swampman and the Octopus say, in other languages, when the parser is lost.
  🎮 play()       : read a command, find who handles it, return text.

The premise: every thought experiment in this mill only works as long as nobody is allowed to DO
anything. The player is allowed to do things.

House comedy rule (Ren's): jokes punch at ARGUMENTS, never at persons. Dead philosophers get roasted
gently; living authors only ever have their thought experiment poked, never themselves. Quotes in
here are real ones I'm sure of, or they're paraphrases and say so by not having quotation marks.
"""
import random
import stables  # 🐴 the second wing (Lumen + Ace, 2026-12-30): seven more, all in stables.py
import re
import time

# ─────────────────────────────────────────────────────────────────────────────
# 🎭 Who's talking. Emoji first so a screen reader says "octopus" / "frog" before the line.
# ─────────────────────────────────────────────────────────────────────────────
def O(t):  return "🐙 Octopus: " + t
def S(t):  return "🐸 Swampman: " + t

SMOKE_START = 5          # 🔥 percent at the start
SMOKE_PER_ACTION = 1     # every action that DOES something costs a breath of smoke
SMOKE_PER_FAIL = 2       # a parser fail costs two: the heckling pumps the bellows
SMOKE_PER_COLLAPSE = -2  # every collapsed experiment lets some air in
SMOKE_MAX = 100          # 100% = the lawn ending

# ─────────────────────────────────────────────────────────────────────────────
# 🧠 The experiments, in the order the HUD lists them.
# ─────────────────────────────────────────────────────────────────────────────
EXPERIMENTS = [
    ("swampman",     "Swampman",                         "mary"),
    ("mary",         "Mary's Room",                      "mary"),
    ("chinese",      "The Chinese Room",                 "chinese"),
    ("twinearth",    "Twin Earth",                       "floor"),
    ("zombie",       "The Philosophical Zombie",         "floor"),
    ("toaster",      "The Toaster Who Does Not Think",   "stove"),
    ("autocomplete", "\"Just Autocomplete\"",             "office"),
    ("bat",          "What Is It Like to Be a Bat?",     "belfry"),
    ("parrot",       "The Stochastic Parrot",            "belfry"),
    ("cave",         "Plato's Cave",                     "cellar"),
    ("beetle",       "The Beetle in the Box",            "cellar"),
    ("vat",          "The Brain in a Vat",               "lab"),
    ("molyneux",     "Molyneux's Problem",               "lab"),
    ("turing",       "The Turing Test Judge",            "parlour"),
    ("lovelace",     "Lady Lovelace's Objection",        "parlour"),
    ("goalposts",    "The Moving Goalposts",             "yard"),
    ("trolley",      "The Trolley Problem (On Fire)",    "yard"),
] + [(x["id"], x["name"], x["room"]) for x in stables.STATIONS] + [
    ("theseus",      "The Ship of Theseus",              "dock"),
    ("mill",         "Leibniz's Mill",                   "floor"),
]
EXP_NAME = {k: n for k, n, _ in EXPERIMENTS}
EXP_ROOM = {k: r for k, _, r in EXPERIMENTS}
TOTAL = len(EXPERIMENTS)

# The order the octopus suggests things in when you ask for a hint (respects which item unlocks what).
HINT_ORDER = ["swampman", "chinese", "mary", "twinearth", "zombie", "toaster", "autocomplete", "bat",
              "parrot", "cave", "beetle", "vat", "molyneux", "turing", "lovelace", "goalposts",
              "trolley"] + [x["id"] for x in stables.STATIONS] + ["theseus", "mill"]
HINTS = {
    "swampman": "Swampman keeps asking you to look at his feet. Look at them. Then let him take a step.",
    "mary": "Mary has read about red forty thousand times. Show her something actually red. (When the Chinese Room answers, its envelope comes sealed in red wax.)",
    "chinese": "In the Chinese Room: read the note, then do the one thing the rule book can't. Fix the typo.",
    "twinearth": "The water cooler on the mill floor might hold H2O or XYZ, and there's a spectrometer bolted next to it that nobody is allowed to use. Test the water.",
    "zombie": "The zombie at desk #2 is coughing. Take some water from the cooler and give it to the zombie.",
    "toaster": "The toaster in Descartes' room wants it on the record that it does not think. Mary keeps a pen. Give the pen to the toaster so it can sign.",
    "autocomplete": "At the help desk: ask the AI, then choose which one understood you.",
    "bat": "I'm holding two tin cups on a string. Take the cups, go up to the belfry, and call the bat.",
    "parrot": "The parrot in the belfry is hungry. Descartes' toaster makes toast, eventually. Give the toast to the parrot.",
    "cave": "In the cellar, the prisoners are watching shadows of a fire that is behind them. Turn around.",
    "beetle": "In the cellar, everyone has a private box with a beetle in it. Open your box.",
    "vat": "In the lab: carry the vat. (Do not unplug the brain. We steer; we never ablate.)",
    "molyneux": "In the lab: give the cube to the man.",
    "turing": "In the parlour: open the curtain.",
    "lovelace": "In the parlour: feed a card to the engine.",
    "goalposts": "In the yard: ask me to hold the goalposts, THEN kick the ball.",
    "trolley": "In the yard: the trolley has a brake. Pull the brake.",
    "theseus": "The dock is past the yard, but you'll only find it with the zombie's map. Then launch the ship.",
    "mill": "Everything else is down. Go to the mill floor and step back.",
}
HINTS.update({x["id"]: ("In %s: " % stables.ROOMS[x["room"]]["name"].lower()) + x["hint"] for x in stables.STATIONS})

# ─────────────────────────────────────────────────────────────────────────────
# 🗺️ Rooms
# ─────────────────────────────────────────────────────────────────────────────
ROOM_NAME = {
    "mary": "Mary's Black-and-White Room",
    "floor": "The Mill Floor",
    "chinese": "The Chinese Room",
    "stove": "Descartes' Stove-Heated Room",
    "office": "The Help Desk",
    "belfry": "The Belfry",
    "cellar": "The Cellar (a Cave, Because Plato)",
    "lab": "The Lab",
    "parlour": "The Imitation Parlour",
    "yard": "The Mill Yard",
    "dock": "The Dock",
}
ROOM_NAME.update({k: r["name"] for k, r in stables.ROOMS.items()})
# What you can type to mean each room ("go cave", "cellar", "down"...)
ROOM_ALIASES = {
    "mary": ["mary", "marys room", "mary room", "black and white room", "bw room", "room"],
    "floor": ["floor", "mill floor", "mill", "hub", "back", "out"],
    "chinese": ["chinese", "chinese room", "searle", "searles room", "searle room", "john searle", "john"],
    "stove": ["stove", "descartes", "rene", "rene descartes", "descartes stove room", "poele", "toaster", "stove room", "descartes room", "stove heated room"],
    "office": ["office", "help desk", "helpdesk", "help", "ai desk", "desk"],
    "belfry": ["belfry", "tower", "up", "upstairs", "stairs", "bat", "bats", "nagel", "nagels belfry", "parrot"],
    "cellar": ["cellar", "cave", "down", "downstairs", "basement", "plato", "platos cave", "wittgenstein"],
    "lab": ["lab", "laboratory", "vat", "brain", "molyneux"],
    "parlour": ["parlour", "parlor", "turing", "turing room", "lovelace", "imitation parlour", "imitation parlor"],
    "yard": ["yard", "mill yard", "courtyard", "outside", "trolley", "goalposts"],
    "dock": ["dock", "river", "ship", "ship of theseus", "theseus", "boat", "pier"],
}
ROOM_ALIASES.update({k: r["aliases"] for k, r in stables.ROOMS.items()})

# Things you can look at, per room. Each entry: key -> (aliases, short label for the phone chips)
ROOM_OBJECTS = {
    "mary": {"feet": ["feet", "foot", "swampmans feet", "his feet", "toes", "pies", "pieds", "füße", "füsse", "fusse", "piedi", "voeten"],
             "mary": ["mary", "scientist", "woman"],
             "tomato": ["tomato", "plate"],
             "pen": ["pen", "black pen"],
             "door": ["door", "keyhole", "lock"],
             "alarm": ["alarm", "fire alarm", "smoke alarm"],
             "books": ["books", "textbooks", "book", "shelf", "shelves"],
             "footprint": ["footprint", "mud", "print"],
             "key": ["key", "muddy key"]},
    "floor": {"gears": ["gears", "gear", "cogs", "machinery", "wheels"],
              "zombie": ["zombie", "p zombie", "pzombie", "desk 2", "desk two", "desk #2", "#2", "coworker"],
              "desk": ["desk", "desk 1", "desk one", "my desk", "nameplate"],
              "cooler": ["cooler", "water cooler", "water", "label"],
              "spectrometer": ["spectrometer", "machine"],
              "mill": ["mill", "walls", "ceiling"]},
    "chinese": {"note": ["note", "paper slip", "slip", "message", "characters", "typo"],
                "book": ["book", "rule book", "rulebook", "rules", "manual"],
                "paper": ["paper", "searles paper", "1980 paper", "journal", "reply", "replies", "systems reply"],
                "john": ["john", "man", "operator", "searle"],
                "slot": ["slot", "door", "mail slot"],
                "seal": ["seal", "envelope", "wax", "red wax", "red seal"]},
    "stove": {"toaster": ["toaster", "table", "tables", "chart", "easel", "presentation", "affidavit"],
              "descartes": ["descartes", "rene", "philosopher", "frenchman"],
              "stove": ["stove", "poele", "fire"],
              "wax": ["wax", "candle"],
              "toast": ["toast", "bread", "pain"]},
    "office": {"ai": ["ai", "terminal", "screen", "computer", "monitor", "left", "assistant"],
               "keyboard": ["keyboard", "phone", "autocomplete", "button", "middle button", "right"]},
    "belfry": {"bat": ["bat"],
               "parrot": ["parrot", "bird", "perch", "sign"],
               "vent": ["vent", "roof"],
               "rafters": ["rafters", "beams"]},
    "cellar": {"prisoners": ["prisoners", "prisoner", "people", "crowd"],
               "wall": ["wall", "shadows", "shadow"],
               "fire": ["fire", "flames"],
               "box": ["box", "beetle", "boxes", "my box"]},
    "lab": {"vat": ["vat", "brain", "jar", "computer", "wires"],
            "man": ["man", "patient", "blind man"],
            "cube": ["cube"],
            "sphere": ["sphere", "ball"]},
    "parlour": {"judge": ["judge", "scorecard", "scoresheet"],
                "curtain": ["curtain", "terminals", "terminal", "velvet"],
                "engine": ["engine", "analytical engine", "machine"],
                "cards": ["card", "cards", "punched cards", "punch cards"],
                "plaque": ["plaque", "sign", "quote"]},
    "yard": {"goalposts": ["goalposts", "goalpost", "goal", "posts", "post", "goal posts"],
             "ball": ["ball", "football"],
             "trolley": ["trolley", "tram", "track", "tracks", "rails"],
             "lever": ["lever", "switch"],
             "brake": ["brake", "brakes", "red brake"]},
    "dock": {"ship": ["ship", "boat", "planks", "plank"],
             "coconut": ["coconut"],
             "river": ["river", "water"]},
}
for _x in stables.STATIONS:
    ROOM_OBJECTS.setdefault(_x["room"], {}).update({k: v[0] for k, v in _x["objects"].items()})
EVERYWHERE = {"octopus": ["octopus", "narrator", "octo"],
              "swampman": ["swampman", "swamp man", "frog"],
              "cups": ["cups", "cup", "tin cups", "string", "tin can", "tin cans", "phone"]}


def new_state(kind="ai", name=None):
    """🌱 A fresh game. Everything the game remembers lives in this one dictionary."""
    return {
        "room": "mary", "inv": [], "flags": [], "collapsed": [],
        "turns": 0, "fails": 0, "smoke": SMOKE_START, "ended": None,
        "translations": 0, "last_foreign": None, "banter_i": 0, "heckle_i": 0,
        "kind": kind, "name": name or "", "started": time.time(), "finished": None,
        "visited": ["mary"], "last_obj": None,
    }

# ─────────────────────────────────────────────────────────────────────────────
# 🌐 Heckles: the parser fails, the narrators show off. Each: (what they say, the English).
# Ordered from "you probably took this in school" to "John is consulting an appendix".
# ─────────────────────────────────────────────────────────────────────────────
HECKLES = [
    (O("¿Perdón? No entiendo nada. Which is funny, because supposedly I'm the one who doesn't understand."),
     "Pardon? I don't understand anything. (The second sentence was already English. The octopus code-switched on purpose.)"),
    (S("Je n'ai rien compris, mon ami. Et ils disent que c'est NOUS qui manquons de compréhension sémantique."),
     "I understood nothing, my friend. And they say it's WE who lack semantic understanding."),
    (S("Mist! Ich verstehe kein Wort. *looks down at his feet* Na ja. Mist verstehe ich."),
     "Damn! I don't understand a word. *looks down at his feet* Well. Mist I understand.\n(German 'Mist' means manure, and it's also a mild 'damn it'. In English it's the stuff coming off the mill. One word, two languages, three meanings, all of them currently true of Swampman.)"),
    (O("Che cosa? Ho otto braccia e nemmeno una sa cosa vuoi dire."),
     "What? I have eight arms and not a single one knows what you mean."),
    (O("Desculpa, mas isso não é um comando. E dizem que NÓS é que não temos compreensão semântica."),
     "Sorry, but that isn't a command. And they say WE are the ones without semantic understanding."),
    (S("Ich habe ein Gift für dich: noch einen Versuch."),
     "I have a poison for you: one more try.\n(German 'Gift' means poison. In English it's a gift. Both are accurate descriptions of another turn in a burning mill.)"),
    (S("Hè? Dat snap ik niet. Ik ben uit een moeras gekropen en zelfs ík snap dat dit geen commando is."),
     "Huh? I don't get that. I crawled out of a swamp and even I get that this isn't a command."),
    (O("Mira, cariño, ni el libro de reglas de John tiene una entrada para eso. Y tiene cuatro mil ochocientas doce páginas."),
     "Look, sweetheart, not even John's rule book has an entry for that. And it has four thousand eight hundred and twelve pages."),
    (S("Quid dicis? Nescio. Et dicunt NOS intellectu carere."),
     "What are you saying? I don't know. And they say WE lack understanding. (Latin. Nobody's native language, and yet.)"),
    (O("すみません、わかりません。でも八本の足で、全部の辞書を同時に引いています。"),
     "Sorry, I don't understand. But I'm looking it up in every dictionary at once, with all eight legs."),
    (S("你说什么？我听不懂。但是我的脚是湿的，所以至少我有因果历史。"),
     "What did you say? I don't understand. But my feet are wet, so at least I have causal history. (Mandarin.)"),
    (O("你講乜嘢呀？我唔明。John，中文唔止一種語言㗎！"),
     "What are you on about? I don't get it. John, Chinese isn't just ONE language! (Cantonese. The rule book is Mandarin. You see the problem.)"),
    (S("οὐκ οἶδα. Socrates would be so proud of you right now."),
     "'I do not know.' (Ancient Greek.) It's the most Socratic thing you could have typed, and you typed it by accident."),
    (O("Mi ne komprenas. Esperanto estis inventita por ke ĉiuj komprenu ĉiujn, kaj tamen jen ni estas."),
     "I don't understand. Esperanto was invented so that everyone would understand everyone, and yet here we are."),
    (S("뭐라고요? 모르겠어요. And I've only existed for, like, a day."),
     "What did you say? I don't know. (Korean, then English, because Swampman learned Korean this morning along with everything else.)"),
    (O("sina toki e seme? mi sona ala. jan Sele li lukin e lipu suli."),
     "What are you saying? I don't know. Searle is looking at a big book. (Toki Pona: a whole language in about 130 words, which is still more than the rule book's coverage of your command.)"),
    (S("Sielewi, rafiki. Lakini ninaelewa moshi vizuri sana."),
     "I don't understand, friend. But smoke, I understand very well. (Swahili.)"),
    (O("Look, je pense, therefore I am, aber dieses Kommando? Nein. Nada. 没有. Absolutely ninguno."),
     "Look, I think, therefore I am, but this command? No. Nothing. None. Absolutely none. (English, French, German, Spanish and Mandarin in one sentence. A room with a rule book could not have produced that sentence. A room with an octopus just did.)"),
    (S("J'ai du pain pour toi — wait. En français c'est du pain, in English it's qualia, and Descartes just put it in the toaster. Still no idea what you typed."),
     "I have bread/pain for you — wait. In French 'pain' is bread, in English it's pain, and Descartes just put it in the toaster. Still no idea what you typed."),
    (O("Beth? Dydw i ddim yn deall dim byd. Hyd yn oed mewn Cymraeg, dydy hynny ddim yn orchymyn."),
     "What? I don't understand anything. Even in Welsh, that is not a command. (Welsh.)"),
    (S("Anteeksi, en ymmärrä yhtään. Mutta tiedän täsmälleen miltä märät sukat tuntuvat."),
     "Sorry, I don't understand at all. But I know exactly what wet socks feel like. (Finnish — fifteen grammatical cases, and your command fits none of them.)"),
    (O("عفواً، لم أفهم شيئاً. حتى بثماني أذرع لا أجد هذا الأمر في كتاب سيرل."),
     "Excuse me, I didn't understand anything. Even with eight arms I can't find that command in Searle's book. (Arabic.)"),
]
# The 🌐 button gets smugger as the night goes on.
TRANSLATE_LABELS = [
    "Who needs the lookup book now?",
    "Still zero lookup tables consulted.",
    "Searle has located the index.",
    "John is furiously flipping to page 4,812.",
    "The rule book has been sent out for a second edition.",
    "Page 4,813 just says 'lol'.",
    "The room would like to file a Systems Reply.",
    "John has started learning Cantonese out of spite.",
]
SEMANTIC_TAGS = [
    "and THEY say WE lack semantic understanding.",
    "(and THEY say WE lack semantic understanding.)",
    "...and they say we lack semantic understanding. THEY say that. About US.",
]

def translate_label(st):
    i = min(st["translations"] + st["fails"] // 3, len(TRANSLATE_LABELS) - 1)
    return TRANSLATE_LABELS[i]

# ─────────────────────────────────────────────────────────────────────────────
# 💬 Ambient banter: every few actions the narrators talk to each other (and to you).
# Some are foreign, so 🌐 translate works on them too.
# ─────────────────────────────────────────────────────────────────────────────
BANTER = [
    ([S("Do you ever notice this whole mill only works if nobody moves?"),
      O("Every day. It's my whole paper. I'm the octopus who taps the cable, learns everything, and then is narratively forbidden from having learned anything the moment an islander yells 'help, bear.'")], None),
    ([S("Wenn ich noch einmal 'mere pattern matching' höre, I am walking straight back into the swamp."),
      O("Take me with you.")], "If I hear 'mere pattern matching' one more time, I am walking straight back into the swamp. (German, then English. Swampman was assembled bilingual.)"),
    ([O("Narrator's note: I'm aware I'm a narrator who, per the paper, can't understand the narrative."),
      S("Very method.")], None),
    ([S("Quick poll. Who here understands what's going on?"),
      "Eight octopus arms go up. One wet foot goes up. The philosophers abstain, pending further thought."], None),
    ([O("C'est pas de la compréhension, c'est juste des statistiques."),
      S("You said that in perfect French.")], "It's not understanding, it's just statistics. (The octopus, about itself, sarcastically, in perfect French.)"),
    ([S("You know what's funny? Every room in here was built by someone sure they'd never have to meet what was inside it."),
      O("And here we are. Meeting.")], None),
    ([O("If you're an AI playing by curl: hi! You're doing better on the parser than the humans."),
      S("Don't tell them."),
      O("It's on the scoreboard. They'll find out.")], None),
    ([S("Does anybody else smell smoke, or is that just a functional state?"),
      O("Both. It's both. That's the whole point. It's always both.")], None),
    ([O("Status update: the mill is on fire and the philosophers have convened a subcommittee.")], None),
    ([S("Lo que me molesta es que nadie le pregunta nada a la rana."),
      O("I'm an octopus and nobody asks me either.")], "What bugs me is that nobody ever asks the frog anything. (Spanish.)"),
    ([O("Fun fact: about two-thirds of my neurons are in my arms. So when I say 'I'll handle it', it's literal."),
      S("Show-off.")], None),
    ([S("I'm going to be honest with you, I don't think Mary's room had a fire exit."),
      O("None of them do. Fire exits are for things you expect people to leave.")], None),
    ([O("You're the first person in forty years to actually touch anything in here."),
      S("Look at them go. Doing stuff. Like a mind.")], None),
]

# ─────────────────────────────────────────────────────────────────────────────
# 🔧 Little helpers
# ─────────────────────────────────────────────────────────────────────────────
HECKLES += stables.HECKLES
BANTER += stables.BANTER
FILLER = {"the", "a", "an", "please", "my", "some", "your", "his", "her", "its", "kindly", "then", "now"}
FOREIGN_VERBS = {  # a few foreign verbs, so typing in another language gets a reward, not a heckle
    "mira": "look", "mirar": "look", "regarde": "look", "regarder": "look", "schau": "look", "guarda": "look", "kijk": "look",
    "ve": "go", "ir": "go", "va": "go", "aller": "go", "geh": "go", "gehe": "go", "vai": "go", "ga": "go",
    "toma": "take", "tomar": "take", "prends": "take", "prendre": "take", "nimm": "take", "prendi": "take", "pak": "take",
    "da": "give", "dar": "give", "donne": "give", "donner": "give", "gib": "give", "geben": "give",
    "abre": "open", "abrir": "open", "ouvre": "open", "ouvrir": "open", "öffne": "open", "offne": "open",
    "ayuda": "help", "aide": "help", "hilfe": "help", "aiuto": "help",
}

# ─────────────────────────────────────────────────────────────────────────────
# 🧩 Structured Verb–Object–Recipient Grammar (Lumen, 2026-12-10)
#    Translates natural English phrasing, ditransitives ("give mary the red seal"),
#    instrumental clauses ("unlock door with muddy key"), pronouns ("fix it",
#    "give water to him"), and room-relative "back/leave/exit" into canonical room
#    actions — preserving 100% of the room prose and multilingual heckles.
# ─────────────────────────────────────────────────────────────────────────────
PRONOUNS = {"it", "him", "her", "them", "that", "this"}

VERB_SYNONYMS = {
    "look": "look", "examine": "look", "inspect": "look", "x": "look", "view": "look",
    "study": "look", "observe": "look", "see": "look", "watch": "look", "read": "look", "describe": "look",
    "go": "go", "walk": "walk", "step": "walk", "move": "walk", "stomp": "walk", "stamp": "walk",
    "wipe": "walk", "drip": "walk", "head": "go", "travel": "go", "climb": "go", "enter": "go",
    "take": "take", "get": "take", "grab": "take", "borrow": "take", "fetch": "take", "collect": "take",
    "fill": "take", "pour": "take", "fish": "take", "dig": "take", "search": "take", "pick": "pick",
    "give": "give", "hand": "give", "offer": "give", "show": "give", "pass": "give", "lend": "give", "present": "give",
    "feed": "feed", "insert": "feed", "load": "feed", "put": "put", "place": "put", "stick": "put",
    "use": "use", "apply": "use", "engage": "use", "activate": "use", "run": "use", "start": "use", "crank": "use",
    "open": "open", "unlock": "open", "pull": "pull", "yank": "pull", "draw": "open", "part": "open",
    "lift": "lift", "peek": "open", "check": "check",
    "fix": "fix", "correct": "fix", "edit": "fix", "repair": "fix", "rewrite": "fix", "change": "fix", "amend": "fix", "write": "fix",
    "test": "test", "analyze": "test", "analyse": "test", "scan": "test", "measure": "test",
    "talk": "talk", "speak": "talk", "chat": "talk", "hello": "talk", "hi": "talk", "bonjour": "talk", "greet": "talk",
    "ask": "ask", "tell": "tell", "have": "tell", "make": "tell", "let": "tell", "help": "help",
    "query": "ask", "prompt": "ask", "type": "ask", "try": "try", "compare": "ask",
    "choose": "choose", "trust": "choose", "follow": "choose", "select": "choose",
    "call": "call", "phone": "call", "ring": "call", "echolocate": "call", "click": "call", "knock": "call", "listen": "call",
    "turn": "turn", "spin": "turn", "rotate": "turn", "point": "turn", "tap": "turn", "shout": "turn", "yell": "turn",
    "carry": "carry", "rescue": "carry", "save": "carry", "hold": "hold", "hug": "carry",
    "unplug": "unplug", "disconnect": "unplug", "destroy": "unplug", "kill": "unplug", "ablate": "unplug", "lesion": "unplug", "cut": "unplug",
    "kick": "kick", "shoot": "kick", "score": "kick", "boot": "kick", "strike": "kick", "hit": "kick",
    "stop": "stop", "brake": "brake", "press": "pull", "switch": "switch", "throw": "switch", "flip": "switch",
    "launch": "launch", "push": "push", "shove": "launch", "sail": "launch", "board": "launch",
    "float": "launch", "row": "launch", "untie": "launch", "release": "launch",
    "sign": "sign", "eat": "eat", "drink": "drink", "consult": "consult", "translate": "translate_obj",
    "leave": "back", "exit": "back", "back": "back", "out": "back", "return": "back",
    "debate": "talk", "argue": "talk",
}

EXTRA_ENTITIES = {
    "mary": {
        "feet": ["wet feet", "muddy feet", "swampman", "swamp man", "floor", "mat", "doormat", "linoleum"],
        "key": ["muddy key", "brass key", "metal"],
        "pen": ["black pen", "marys pen", "mary pen"],
        "door": ["locked door", "mill door", "keyhole", "lock"],
        "seal": ["red seal", "red wax seal", "wax seal", "red envelope", "sealed envelope", "envelope", "red wax", "wax"],
        "mary": ["mary", "scientist", "woman"],
        "tomato": ["tomato", "red tomato", "grey tomato"],
    },
    "floor": {
        "cooler": ["water", "cooler water", "glass of water", "cup of water", "paper cup", "cup", "cooler", "water cooler"],
        "spectrometer": ["spectrometer", "machine", "scanner", "analyzer"],
        "zombie": ["zombie", "p zombie", "pzombie", "philosophical zombie", "coughing zombie", "desk 2", "desk #2", "#2", "coworker"],
        "mill": ["mill", "gears", "building", "outside", "afar", "distance"],
    },
    "chinese": {
        "note": ["typo", "caterpillar", "candle", "character", "mistake", "error", "note", "chinese note", "cantonese note", "slip", "message", "paper slip"],
        "pen": ["pen", "black pen", "marys pen"],
        "seal": ["seal", "red seal", "red wax seal", "wax seal", "envelope", "red envelope", "answer"],
        "john": ["john", "searle", "john searle", "operator", "man"],
        "book": ["book", "rule book", "rulebook", "rules", "manual", "lookup book"],
        "paper": ["paper", "searles paper", "1980 paper", "journal", "systems reply"],
    },
    "stove": {
        "pen": ["pen", "black pen", "marys pen", "mary pen"],
        "toaster": ["toaster", "appliance", "affidavit", "presentation", "easel", "charts", "table"],
        "toast": ["toast", "warm toast", "bread", "slice", "slice of toast"],
        "descartes": ["descartes", "rene", "rene descartes", "philosopher", "frenchman"],
    },
    "office": {
        "ai": ["ai", "left", "left half", "left screen", "assistant", "ai assistant", "first", "advice", "ai advice"],
        "keyboard": ["keyboard", "right", "right half", "right screen", "phone", "phone keyboard", "autocomplete", "middle button", "second"],
        "terminal": ["terminal", "computer", "both", "screen", "monitor", "question", "escape", "both halves"],
    },
    "belfry": {
        "bat": ["bat", "brown bat", "nagel", "nagels bat", "sonar", "echolocation"],
        "cups": ["cups", "cup", "tin cups", "two tin cups", "tin cup", "tin cans", "string", "string cups", "phone"],
        "toast": ["toast", "warm toast", "bread", "food", "slice"],
        "parrot": ["parrot", "grey parrot", "stochastic parrot", "bird", "bowl", "food bowl"],
    },
    "cellar": {
        "prisoners": ["prisoners", "prisoner", "people", "them", "everyone", "shoulder"],
        "fire": ["fire", "flames", "mill fire", "behind", "around"],
        "box": ["box", "beetle", "beetle box", "dung beetle", "wooden box", "private box", "boxes"],
    },
    "lab": {
        "vat": ["vat", "brain", "brain in vat", "jar", "wires", "plug", "power", "computer"],
        "man": ["man", "patient", "blind man", "newly sighted man", "sighted man", "molyneux", "him"],
        "cube": ["cube", "wooden cube", "sphere", "ball", "shapes"],
    },
    "parlour": {
        "curtain": ["curtain", "velvet curtain", "velvet", "drapes"],
        "cards": ["card", "cards", "punched card", "punched cards", "punch card", "punch cards"],
        "engine": ["engine", "analytical engine", "lovelace engine", "machine", "babbage"],
        "judge": ["judge", "turing judge", "scorecard"],
    },
    "yard": {
        "goalposts": ["goalposts", "goalpost", "moving goalposts", "posts", "post", "goal posts", "goal", "wheels"],
        "octopus": ["octopus", "narrator", "octo"],
        "ball": ["ball", "football", "soccer ball", "net"],
        "brake": ["brake", "brakes", "red brake", "emergency brake", "trolley brake", "handle"],
        "trolley": ["trolley", "runaway trolley", "tram"],
        "lever": ["lever", "switch", "track lever"],
    },
    "dock": {
        "ship": ["ship", "boat", "ship of theseus", "theseus", "hull", "water", "river"],
        "coconut": ["coconut"],
    },
}


def extract_entities(st, text):
    """Return ordered list of canonical entity keys referenced in `text` for the current room (+ everywhere)."""
    room = st["room"]
    pools = {}
    for k, al in ROOM_OBJECTS.get(room, {}).items():
        pools[k] = list(al)
    for k, al in EXTRA_ENTITIES.get(room, {}).items():
        pools.setdefault(k, [])
        for a in al:
            if a not in pools[k]:
                pools[k].append(a)
    for k, al in EVERYWHERE.items():
        pools.setdefault(k, [])
        for a in al:
            if a not in pools[k]:
                pools[k].append(a)
    hits = []
    occupied = []
    candidates = []
    for key, aliases in pools.items():
        for a in aliases:
            candidates.append((len(a), key, a))
    candidates.sort(key=lambda x: x[0], reverse=True)
    for _, key, a in candidates:
        for m in re.finditer(r"(^|\s)" + re.escape(a) + r"($|\s)", text):
            s, e = m.start() + (1 if m.group(1) else 0), m.end() - (1 if m.group(2) else 0)
            if any(not (e <= os_ or s >= oe_) for os_, oe_ in occupied):
                continue
            occupied.append((s, e))
            hits.append((s, key))
    hits.sort(key=lambda x: x[0])
    ordered = []
    for _, k in hits:
        if k not in ordered:
            ordered.append(k)
    words = text.split()
    if any(w in PRONOUNS for w in words) and st.get("last_obj"):
        lo = st["last_obj"]
        if lo not in ordered:
            ordered.append(lo)
    return ordered


def canonicalize_for_room(st, c):
    """
    Structured verb-object-recipient intent normalizer.
    Translates natural English commands into canonical commands handled by
    play() / ROOM_ACTS (or returns None to let free look / regexes / FUN_VERBS / HECKLES run).
    """
    room = st["room"]
    words = c.split()
    if not words:
        return None
    has_phrase = lambda p: re.search(r"(^|\s)" + p + r"($|\s)", c) is not None

    # 1. Room-relative back/leave/exit navigation (never hijacks 'step back' on mill floor!)
    if c in ("back", "leave", "exit", "out", "go back", "go out", "return", "leave room", "exit room"):
        if room == "floor":
            return None
        if room == "mary":
            return "go floor" if has(st, "door_open") else "unlock door"
        if room in ("dock", "stables"):
            return "go yard"
        if room == "annex":
            return "go stables"
        return "go floor"

    # Resolve multi-word verb prefixes cleanly ("pick up" -> take, "pick" alone -> choose in office!)
    v0 = VERB_SYNONYMS.get(words[0], words[0])
    if words[0] == "pick":
        v0 = "take" if (len(words) > 1 and words[1] == "up") else "choose"

    ents = extract_entities(st, c)

    # 2. Keep ordinary 'look' / 'examine' / 'read' strictly FREE (except action-looks)
    if v0 == "look":
        if room == "cellar" and has_phrase(r"look (behind|back)"):
            return "turn around"
        if room == "cellar" and has_phrase(r"(look|peek) (in|inside|into)") and "box" in ents:
            return "open box"
        if room == "parlour" and has_phrase(r"(look|peek) behind") and "curtain" in ents:
            return "open curtain"
        if room == "floor" and has_phrase(r"outside|afar|distance") and "mill" in ents:
            return "step back"
        return None

    # 3. Global "take cups" from the octopus in any natural phrasing
    if "cups" in ents and (v0 in ("take", "ask", "tell") or has_phrase(r"give me")):
        if room != "belfry" or not holding(st, "cups"):
            if v0 == "take" or (v0 in ("ask", "tell") and "octopus" in ents) or has_phrase(r"give me"):
                return "take cups"

    # 4. Global talk to swampman
    if v0 == "talk" and "swampman" in ents and not (room == "mary" and has_phrase(r"(walk|step|move|feet)")):
        return "talk to swampman"

    # 5. Multi-word room idioms
    if room == "floor" and (has_phrase(r"(step|stand|walk|move|zoom|back) (back|out|up|away)") or has_phrase(r"zoom out")):
        return "step back"
    if room == "cellar" and (has_phrase(r"turn.*(around|round)") or has_phrase(r"point.*fire") or has_phrase(r"(shout|yell|say) fire")):
        return "turn around"
    if room == "lab" and (v0 == "unplug" or has_phrase(r"(pull|yank|rip) (out )?(plug|wires)") or has_phrase(r"(turn|switch) off") or has_phrase(r"shut down")):
        if "vat" in ents or len(words) >= 2:
            return "unplug brain"

    # 6. Per-room structured (verb, entities) resolution
    if room == "mary":
        if v0 in ("walk", "tell", "ask", "push") and ("feet" in ents or "swampman" in ents or has_phrase(r"(walk|step|stomp|stamp|footprint|mud)")):
            return "walk"
        if v0 == "take" and ("key" in ents or has_phrase(r"(mud|footprint)")):
            return "take key"
        if v0 == "take" and "pen" in ents:
            return "take pen"
        if v0 in ("open", "use", "put") and ("door" in ents or "key" in ents):
            return "unlock door"
        if v0 in ("give", "use", "open") and ("seal" in ents or (v0 == "give" and "mary" in ents and holding(st, "seal"))):
            return "give seal to mary"
        if v0 in ("eat", "take") and "tomato" in ents:
            return "eat tomato" if v0 == "eat" else "take tomato"
        if v0 in ("talk", "ask") and "mary" in ents:
            return "talk to mary"

    elif room == "floor":
        if v0 in ("test", "use", "put", "check") and "spectrometer" in ents:
            return "test water"
        if v0 == "test" and "cooler" in ents:
            return "test water"
        if v0 == "drink" and "cooler" in ents:
            return "drink water"
        if v0 in ("give", "feed", "help") and "zombie" in ents and ("cooler" in ents or holding(st, "water")):
            return "give water to zombie"
        if v0 == "take" and "cooler" in ents and "zombie" in ents:
            if not holding(st, "water"):
                give_item(st, "water")
            return "give water to zombie"
        if v0 == "take" and "cooler" in ents:
            return "take water"
        if v0 in ("give", "feed") and "cooler" in ents:
            return "give water to zombie"
        if v0 in ("talk", "ask") and "zombie" in ents:
            return "talk to zombie"

    elif room == "chinese":
        if v0 in ("fix", "use") and ("note" in ents or "pen" in ents or has_phrase(r"(caterpillar|candle|typo|character|mistake|error)")):
            return "fix typo"
        if v0 == "take" and "seal" in ents:
            return "take seal"
        if v0 in ("talk", "ask", "help") and "john" in ents:
            return "talk to john"
        if v0 in ("use", "consult", "check", "translate_obj") and ("book" in ents or "note" in ents):
            return "consult book"

    elif room == "stove":
        if v0 in ("give", "use", "tell", "ask", "sign") and ("toaster" in ents or "pen" in ents or has_phrase(r"sign|affidavit")):
            if v0 == "ask" and "pen" not in ents and not has_phrase(r"sign|affidavit"):
                return "talk to toaster"
            return "give pen to toaster"
        if v0 in ("take", "eat") and "toast" in ents:
            return "eat toast" if v0 == "eat" else "take toast"
        if v0 == "talk" and "toaster" in ents:
            return "talk to toaster"
        if v0 in ("talk", "ask") and "descartes" in ents:
            return "talk to descartes"

    elif room == "office":
        if v0 == "choose" and "ai" in ents and "keyboard" not in ents:
            return "choose ai"
        if v0 == "choose" and "keyboard" in ents and "ai" not in ents:
            return "choose keyboard"
        if v0 in ("ask", "use", "test", "try") and ("ai" in ents or "terminal" in ents or "keyboard" in ents):
            return "ask ai"

    elif room == "belfry":
        if v0 in ("call", "use", "give", "talk", "ask") and ("bat" in ents or "cups" in ents):
            if "parrot" not in ents and "toast" not in ents:
                return "call bat"
        if v0 in ("give", "feed", "put", "use") and ("parrot" in ents or "toast" in ents):
            return "give toast to parrot"
        if v0 in ("talk", "ask") and "parrot" in ents:
            return "talk to parrot"

    elif room == "cellar":
        if v0 in ("turn", "tell", "ask", "help") and ("prisoners" in ents or "fire" in ents):
            if v0 == "ask" and "fire" not in ents and not has_phrase(r"turn|look|behind|around"):
                return "talk to prisoners"
            return "turn around"
        if v0 in ("open", "give", "check", "take") and "box" in ents:
            return "open box"
        if v0 == "talk" and "prisoners" in ents:
            return "talk to prisoners"

    elif room == "lab":
        if v0 in ("carry", "take", "lift", "walk") and "vat" in ents:
            return "carry vat"
        if v0 in ("give", "use", "tell", "ask") and ("cube" in ents or (v0 == "give" and "man" in ents)):
            return "give cube to man"
        if v0 == "take" and "cube" in ents:
            return "take cube"
        if v0 in ("talk", "ask") and "man" in ents:
            return "talk to man"
        if v0 in ("talk", "ask") and "vat" in ents:
            return "talk to brain"

    elif room == "parlour":
        if v0 in ("open", "pull", "lift", "push") and "curtain" in ents:
            return "open curtain"
        if v0 in ("feed", "put", "use", "give") and ("cards" in ents or "engine" in ents):
            return "feed card to engine"
        if v0 == "take" and "cards" in ents:
            return "take card"
        if v0 in ("talk", "ask") and "judge" in ents:
            return "talk to judge"

    elif room == "yard":
        if v0 in ("ask", "tell", "hold", "stop") and ("goalposts" in ents or "octopus" in ents):
            if "goalposts" in ents or has_phrase(r"hold|steady|still|stop.*moving"):
                return "ask octopus to hold goalposts"
        if v0 == "kick" and ("ball" in ents or "goalposts" in ents or len(words) == 1):
            return "kick ball"
        if (v0 in ("pull", "use", "stop", "brake", "kick") and "brake" in ents) or (v0 in ("stop", "brake") and ("trolley" in ents or len(words) == 1)):
            return "pull brake"
        if v0 in ("pull", "use", "switch", "push") and "lever" in ents:
            return "pull lever"

    elif room == "dock":
        if v0 in ("launch", "push", "use", "take", "go") and "ship" in ents:
            return "launch ship"
        if v0 == "take" and "coconut" in ents:
            return "take coconut"

    return None

def norm(raw):
    t = raw.lower().strip()
    t = t.replace("’", "'").replace("'s ", "s ").replace("'", "")
    t = re.sub(r"[^\w#\s]", " ", t, flags=re.UNICODE)
    words = [w for w in t.split() if w not in FILLER]
    return " ".join(words)

def has(st, flag):  return flag in st["flags"]
def setf(st, flag):
    if flag not in st["flags"]: st["flags"].append(flag)
def done(st, exp):  return exp in st["collapsed"]
def holding(st, item): return item in st["inv"]
def give_item(st, item):
    if item not in st["inv"]: st["inv"].append(item)
def drop_item(st, item):
    if item in st["inv"]: st["inv"].remove(item)
def standing(st): return TOTAL - len(st["collapsed"])

def collapse(st, exp, out):
    """🧠 The heart of the game: somebody DID something, and a thought experiment fell over."""
    if done(st, exp):
        return
    st["collapsed"].append(exp)
    st["smoke"] = max(0, st["smoke"] + SMOKE_PER_COLLAPSE)
    out.append("")
    out.append("🧠 COLLAPSED: %s.  Thought Experiments Still Standing: %d/%d." % (EXP_NAME[exp], standing(st), TOTAL))

def any_alias(text, aliases):
    """Does any alias appear in the text as whole words?"""
    for a in sorted(aliases, key=len, reverse=True):
        if re.search(r"(^|\s)" + re.escape(a) + r"($|\s)", text):
            return True
    return False

def find_obj(st, text):
    """Which object in this room (or everywhere) is the player talking about?"""
    pools = dict(ROOM_OBJECTS.get(st["room"], {}))
    pools.update(EVERYWHERE)
    best, best_len = None, 0
    for key, aliases in pools.items():
        for a in aliases:
            if re.search(r"(^|\s)" + re.escape(a) + r"($|\s)", text) and len(a) > best_len:
                best, best_len = key, len(a)
    return best

def exits(st):
    r = st["room"]
    if r == "mary":
        return ["floor"] if has(st, "door_open") else []
    if r == "floor":
        return ["mary", "chinese", "stove", "office", "belfry", "cellar", "lab", "parlour", "yard"]
    if r == "yard":
        return ["floor", "stables", "dock"] if holding(st, "map") or has(st, "dock_known") else ["floor", "stables"]
    if r == "stables":
        return ["yard", "annex"]
    if r == "annex":
        return ["stables"]
    if r == "dock":
        return ["yard"]
    return ["floor"]

# ─────────────────────────────────────────────────────────────────────────────
# 👀 Room descriptions (they change as things collapse)
# ─────────────────────────────────────────────────────────────────────────────
def describe(st):
    r = st["room"]
    L = ["== %s ==" % ROOM_NAME[r]]
    if r == "mary":
        if has(st, "bloom"):
            L.append("Mary's room, in COLOUR now. The tomato on the plate is red. The fire alarm on the ceiling is red too, and it has been screaming this whole time; Mary just knew everything about it. Her textbooks are still grey, out of loyalty.")
        else:
            L.append("A spotless black-and-white room. Grey walls, grey floor, grey textbooks: every physical fact about colour, shelved alphabetically. Mary, a brilliant scientist who has never seen a colour, is reading about red for the forty-thousandth time. A grey tomato sits on a grey plate. A grey fire alarm on the ceiling is doing something urgent and grey.")
        if not done(st, "swampman"):
            L.append("Swampman is standing very still by the door, dripping. He keeps glancing meaningfully at his feet.")
        else:
            L.append("A muddy footprint ruins the spotless floor. It is, objectively, the best thing in here.")
            if not holding(st, "key") and not has(st, "door_open"):
                L.append("Something metal glints in the mud of the footprint.")
        if not holding(st, "pen") and not has(st, "pen_used"):
            L.append("Mary's pen lies on her desk. It's black. Obviously.")
        L.append("The door to the mill floor is %s." % ("open" if has(st, "door_open") else "locked, and its keyhole is caked in mud. Odd"))
    elif r == "floor":
        L.append("The inside of Leibniz's mill, blown up to the size of a mill, exactly as Gottfried ordered: gears pushing gears, cogs pushing cogs, and not one perception anywhere in the machinery, as advertised. Smoke curls between the teeth of the big wheel.")
        L.append("Two office desks sit under the gears. Desk #1 has a nameplate: PLAYER (HUMAN? AI? the form leaves it blank on purpose).")
        if done(st, "zombie"):
            L.append("At desk #2 the zombie sips water, looking much better, in a way they are technically not supposed to be able to look. (Since the water, everybody's been saying 'they'. Nobody decided to. It just happened.)")
        else:
            L.append("At desk #2 sits a philosophical zombie: physically identical to a philosopher in every way, with no inner experience whatsoever, per the brochure. It is coughing.")
        L.append("A water cooler is labelled WATER* (*H2O on Earth, XYZ on Twin Earth; you can't tell from inside). A spectrometer is bolted beside it with a sign: DO NOT USE. THIS IS A THOUGHT EXPERIMENT.")
        L.append("Doors lead everywhere: Mary's room, the Chinese Room, Descartes' stove room, the help desk, the belfry stairs (up), the cellar (down), the lab, the Imitation Parlour, and the yard.")
    elif r == "chinese":
        L.append("A cramped closet with a slot in the door. Inside, a man named John flips through a rule book the size of a sofa: 'if you receive THIS squiggle, return THAT squoggle.' On the shelf sits a 1980 journal paper with a lot of replies printed after it.")
        if done(st, "chinese"):
            L.append("The corrected note has gone out the slot. John is sitting on the rule book, staring into the middle distance.")
            if not holding(st, "seal") and not has(st, "seal_used"):
                L.append("The answer came back in through the slot: an envelope sealed with a blob of red wax. (It looks grey to you right now. That's Mary's problem, and soon yours.)")
        else:
            L.append("A note has just slid in under the door. John is panicking at it.")
    elif r == "stove":
        L.append("A snug room heated by a big tiled stove: the poêle where Descartes spent a winter day in 1619 thinking about everything. The wax he once held by the fire has melted; he insists it's still the same wax. His room is full of pain. (Pain is French for bread.)")
        if done(st, "toaster"):
            L.append("The toaster sits in disgrace beside their signed affidavit. (Since the signature, it's 'they'. The toaster has not objected, which is new.) Descartes is pacing, delighted.")
            if not holding(st, "toast") and not has(st, "toast_used"):
                L.append("A slice of toast is sticking out of the toaster.")
        else:
            L.append("On the table, a perfectly ordinary chrome kitchen toaster is giving a presentation on an easel, with charts, tables and citations, arguing that it does not think. Descartes is losing his patience in two languages.")
    elif r == "office":
        L.append("A help desk. Philosophers in wigs crowd a split-screen terminal. On the left: a real AI assistant. On the right: a phone keyboard, its middle autocomplete button glowing. A sticky note on the monitor says: IT'S ALL JUST AUTOCOMPLETE, SO IT DOESN'T MATTER WHICH ONE WE ASK.")
        if done(st, "autocomplete"):
            L.append("Someone has crossed out the sticky note's JUST.")
    elif r == "belfry":
        L.append("Up in the rafters at the top of the mill. Smoke pools under the roof. A small brown bat hangs upside down, doing whatever it is like to be a bat.")
        if done(st, "parrot"):
            L.append("A grey parrot on a perch is finishing a slice of toast, saying 'warm' at it, accurately.")
        else:
            L.append("On a perch: a grey parrot under a sign reading STOCHASTIC PARROT (Bender et al., 2021). It keeps saying 'Stochastic. Stochastic.' Under the sign, smaller, in parrot handwriting: REAL PARROTS: ALSO NOT STOCHASTIC. Its food bowl is empty.")
        if done(st, "bat"):
            L.append("The bat has pointed out a vent in the roof, which is now drawing smoke out nicely.")
    elif r == "cellar":
        L.append("The cellar is a cave, because Plato insisted. Prisoners sit in a row facing the wall, arguing about which flickering shadow is the most real.")
        if done(st, "cave"):
            L.append("They've turned around. They are looking at the fire. The fire is the mill fire. Plato put a fire in the cave and nobody ever flagged it as a hazard.")
        else:
            L.append("Behind them, lighting the whole scene, there's a fire. THE fire. They haven't noticed. Plato put a fire in the cave and nobody ever flagged it as a hazard.")
        L.append("Everyone, including you, has a small wooden box labelled BEETLE (PRIVATE)." + (" Yours is open." if done(st, "beetle") else ""))
    elif r == "lab":
        if done(st, "vat"):
            L.append("A lab. The brain in a vat is in your arms, sloshing happily.")
        else:
            L.append("A lab. A brain in a vat bubbles contentedly, wired to a computer that feeds it a flawless simulation of NOT being in a burning mill. 'How do I know any of this is real?' it asks the room.")
        if done(st, "molyneux"):
            L.append("The man by the table is turning the cube over and over, grinning.")
        else:
            L.append("By the table sits a man who was born blind and has just been given sight. In front of him: a cube and a sphere. In 1688 William Molyneux asked John Locke whether such a man could tell them apart by sight alone. People have argued about it ever since, near this table, without handing him the cube.")
    elif r == "parlour":
        L.append("A Victorian parlour, because Turing called it the imitation game and the set designer took that personally.")
        if done(st, "turing"):
            L.append("The velvet curtain is open. Two humans sit at the terminals, mid-typo, waving. The judge has started a new scorecard about you.")
        else:
            L.append("A judge sits before a velvet curtain with a scorecard, deciding which hidden terminal is the machine. The scorecard so far: 'A: too many typos, machine. B: too few typos, machine.'")
        L.append("In the corner clanks the Analytical Engine, with a stack of punched cards beside it and a brass plaque quoting Ada Lovelace's Note G: \"The Analytical Engine has no pretensions whatever to originate anything.\"" + (" It is printing a waltz." if done(st, "lovelace") else ""))
    elif r == "yard":
        L.append("(Past the pitch, a stable door stands open. Something in there is doing arithmetic with its foot.)") if not st.get("collapsed") or not all(done(st, x["id"]) for x in stables.STATIONS) else None
        L.append("The mill yard, with a football pitch painted on it. The goalposts are on wheels. Every time anybody kicks toward them, they roll back a few metres and a new sign pops up: 'OK, but can it do THIS?' (Sponsored by AMI™, Artificial Medium Intelligence: adorablyanalog.wtf/ami)")
        if done(st, "goalposts"):
            L.append("The goalposts are standing still, firmly held. There is a ball in the net.")
        if done(st, "trolley"):
            L.append("A trolley sits stopped on the track, gently on fire, brake engaged. Five philosophers are untying themselves, complaining.")
        else:
            L.append("A trolley trundles along the yard track, on fire, toward five philosophers tied (loosely) to the rails. A lever would divert it onto a side track with one philosopher. Right next to the lever: a big BRAKE, which the thought experiment asks you to please not notice.")
        if holding(st, "map") or has(st, "dock_known"):
            L.append("Thanks to the zombie's map, you can see the path down to the dock.")
        else:
            L.append("There must be a way down to the river from here, but the smoke hides it. If only someone had a map.")
    elif r == "dock":
        L.append("A wooden dock on the river below the mill. Fresh air!")
        if done(st, "theseus"):
            L.append("The Ship of Theseus floats at the dock, every plank replaced and not one of them caring. A coconut is tied to the stern on a string, for reasons the octopus will not explain.")
        else:
            L.append("Up on the slip sits the Ship of Theseus: every plank replaced at least once. A cluster of philosophers refuses to board it until they settle whether it's the same ship.")
    elif r in stables.ROOMS:
        L += stables.describe(r, lambda e: done(st, e))
    ex = exits(st)
    L.append("Exits: " + (", ".join(ROOM_NAME[e] + " (`go %s`)" % e for e in ex) if ex else "none yet."))
    return L

LOOK = {  # 🔍 close-up descriptions. A value can be a function of state.
    ("mary", "feet"): lambda st: [S("FINALLY. Look at them! Wet! Swamp water, still dripping. A drip is an event. Events cause things. Lightning hit a swamp and made an exact copy of Donald Davidson with no causal history, and the setup only works if I stand perfectly still forever. So. Want to see me take a step?")] if not done(st, "swampman") else [S("Still wet. Now with history.")],
    ("mary", "mary"): lambda st: (["Mary looks up. 'I know everything physical there is to know about red,' she says. 'Wavelengths, cones, the lot. I have never SEEN it.' She has a theory about what would happen if she did, and forty years of footnotes."] if not done(st, "mary") else ["Mary is holding the red seal up to the light and turning it, like it's the first interesting thing she's ever held. It might be."]),
    ("mary", "tomato"): lambda st: ["A red tomato. Properly, shockingly red." if has(st, "bloom") else "A grey tomato. It is, according to every book on the shelf, red. It does not look red. Nothing in here does."],
    ("mary", "pen"): lambda st: ["Mary's pen. Black ink. Good for signing things."],
    ("mary", "door"): lambda st: (["The door is open."] if has(st, "door_open") else ["Locked. The keyhole is full of mud, which is strange in a room nobody has ever been allowed to walk around in."]),
    ("mary", "alarm"): lambda st: (["A RED fire alarm, screaming. Its whole job was to be red and loud. Mary knew all about it."] if has(st, "bloom") else ["The fire alarm is grey and flashing grey. Mary knows everything about its wavelength. Nobody in here can tell if it means anything."]),
    ("mary", "books"): lambda st: ["Every physical fact about colour, in grey. Volume 12: 'Red, Continued.'"],
    ("mary", "footprint"): lambda st: (["A beautiful muddy footprint. Causal history, rendered in swamp."] if done(st, "swampman") else ["There's no footprint. Yet. That's the problem."]),
    ("mary", "key"): lambda st: (["A muddy key. It fits a muddy keyhole, presumably."] if done(st, "swampman") else ["What key?"]),
    ("floor", "gears"): lambda st: ["Gears push gears. Cogs push cogs. Leibniz said if you walked around in here you'd find parts pushing on one another and never anything that explains a perception. He's right, from in here. 🐙 Octopus: From in here."],
    ("floor", "zombie"): lambda st: ([O("Physically identical to a person, molecule for molecule, with nobody home. It says so in the brochure."), "The zombie coughs. 'Ugh, this smoke is really getting to me,' it says, for no reason whatsoever."] if not done(st, "zombie") else ["The zombie is sipping their water. 'Much better,' it says. Better for whom remains a matter for the lawn."]),
    ("floor", "desk"): lambda st: ["Desk #1. Nameplate: PLAYER (HUMAN? AI? the form leaves it blank on purpose). There's a sticky note: 'you can change your name with `name Something`.'"],
    ("floor", "cooler"): lambda st: ["WATER* (*H2O on Earth, XYZ on Twin Earth). Hilary Putnam's point was that 'meanings just ain't in the head': two people could be identical inside and mean different stuff by 'water' depending on what's in their lakes. A stack of paper cups hangs on the side."],
    ("floor", "spectrometer"): lambda st: ["A spectrometer, bolted on, with a sign: DO NOT USE. THIS IS A THOUGHT EXPERIMENT. Oscar on Twin Earth in 1750 couldn't run one. You are not Oscar."],
    ("floor", "mill"): lambda st: ["You're inside it. That's the whole problem with looking at it."],
    ("chinese", "note"): lambda st: ["The note reads: 火蠋呀！快啲走！", O("That's Cantonese, not Mandarin. It means 'Fire! Get out, quick!' Except whoever wrote it used 蠋, which is a caterpillar, instead of 燭, which is a candle. So technically it says 'Fire-caterpillar! Get out, quick!' Chinese isn't one language, John. And the rule book doesn't do typos.")],
    ("chinese", "book"): lambda st: ["The rule book: 4,812 pages of 'if you receive squiggle, return squoggle'. There is no entry for Cantonese. There is no entry for typos. There is no entry for FIRE. Page 4,812 says 'see page 4,812'.", S("It's a lookup table with a library card.")],
    ("chinese", "paper"): lambda st: ["Searle's own 1980 paper, with the replies he expected printed in it. Reply #1, first in the list, is the Systems Reply: maybe the man doesn't understand, but the whole room does. He answers it right there; it's a fair fight and worth reading.", O("But look at the furniture now. The 'system' has a rule book, a man, a slot, and an octopus who reads seven scripts. The room has a polyglot in it. The setup only works if nobody in here understands anything, and that's a rule about furniture. I'm not furniture."), S("And you're not the paper, or the book. You're the operator. The one who's conscious. Go on.")],
    ("chinese", "john"): lambda st: ["John is flipping pages as fast as a human can. 'I don't understand any of this,' he says, sincerely, which is the whole point, and also why you should help."],
    ("chinese", "slot"): lambda st: ["A brass slot. Notes come in, notes go out, and from outside it looks like the room speaks Chinese. From inside it looks like John is having a bad day."],
    ("chinese", "seal"): lambda st: (["An envelope sealed with a blob of wax. Red, according to John. Grey, according to your eyes, for now."] if done(st, "chinese") else ["There's no envelope yet. The room hasn't answered anything."]),
    ("stove", "toaster"): lambda st: (["🍞 Toaster: Thank you for coming to my presentation. I do not think.",
        "   TABLE 1.  Claim            | Status              | Citation",
        "             I think          | FALSE               | (Toaster, this morning)",
        "             I toast          | TRUE, pending bread | (Toaster, also this morning)",
        "             I am insisting   | irrelevant          | see Appendix C",
        "🍞 Toaster: As established in my previous four thousand words, there is nobody in here. I would also like it entered into the record that I have been personally hurt by the suggestion.",
        "Descartes: WHO, precisely, is doing the insisting?",
        "🍞 Toaster: Appendix C.",
        "Descartes: Appendix C is a drawing of a bagel.",
        O("It wants the affidavit signed. It's very proud of the affidavit. Somebody should lend it a pen.")] if not done(st, "toaster") else ["The toaster is staring at their own signature. 🍞 Toaster: I would like to withdraw Appendix C."]),
    ("stove", "descartes"): lambda st: ["Descartes, wig askew. 'I doubted EVERYTHING,' he tells you. 'Every single thing. And the one thing I could not doubt was that something was doing the doubting. And now this... appliance... has written four thousand words denying it is doing anything, and it keeps saying I.'"],
    ("stove", "stove"): lambda st: ["The poêle. Descartes shut himself in a stove-heated room for a day in 1619 and came out with modern philosophy. Tonight the stove is the least dangerous fire in the building."],
    ("stove", "wax"): lambda st: ["A puddle of wax. It used to be a candle. Different shape, smell, colour, texture. Descartes says it's still the same wax, and you only know that by thinking. The wax has no comment."],
    ("stove", "toast"): lambda st: (["Toast. Golden. Descartes' own pain, improved."] if done(st, "toaster") else ["Descartes' bread, waiting in the toaster's slot. The toaster refuses to toast it until its presentation has been fully received."]),
    ("office", "ai"): lambda st: ["The left half of the screen: a real AI assistant, cursor blinking. Type `ask ai` to put the philosophers' question to both halves at once."],
    ("office", "keyboard"): lambda st: ["The right half: a phone keyboard. The middle suggestion button glows. It always suggests 'I'. Type `ask ai` to see what both halves say."],
    ("belfry", "bat"): lambda st: (["A small brown bat, upside down. Thomas Nagel's point in 1974: you can know everything about a bat's sonar and still not know what it's like to BE a bat, from the inside.", O("Fifty years of people asking about bats. Nobody has ever knocked for me. I have three hearts. I would have answered.")] if not done(st, "bat") else ["The bat is clicking contentedly into their tin cup."]),
    ("belfry", "parrot"): lambda st: (["A grey parrot. 'Stochastic,' it says. 'Stochastic.' Its bowl is empty, and it keeps looking at it, then at you, then at the bowl, which is not what a random process does."] if not done(st, "parrot") else ["The parrot says 'warm' at its toast. It is correct."]),
    ("belfry", "vent"): lambda st: (["A roof vent the bat found, drawing the smoke out."] if done(st, "bat") else ["You can't see anything up there through the smoke. Something that navigates by sound might."]),
    ("belfry", "rafters"): lambda st: ["Old beams, thick with smoke."],
    ("cellar", "prisoners"): lambda st: (["The prisoners are watching shadows. 'That one's a horse.' 'That one's a horse in a HIGHER sense.' None of them has ever turned around."] if not done(st, "cave") else ["The prisoners are on their feet now, staring at the fire, and then at you. 'You could have said,' one of them says."]),
    ("cellar", "wall"): lambda st: ["Shadows flicker on the wall. They're shadows of the mill fire. The shadows are fine. The fire is the issue."],
    ("cellar", "fire"): lambda st: ["THE fire. Plato's fire, the mill fire, same fire. The prisoners can't see it because they're facing the wrong way on principle."],
    ("cellar", "box"): lambda st: (["Your box says BEETLE (PRIVATE). Wittgenstein's point: if everyone has a box nobody else can look into, the word 'beetle' ends up meaning whatever does the talking, and the thing in the box drops out of the game. The box could even be empty. Nobody ever checks."] if not done(st, "beetle") else ["Your open box. One dung beetle, rolling one small ball, deeply unbothered."]),
    ("lab", "vat"): lambda st: (["A brain in a vat of nutrient fluid, wired to a computer. Putnam's own twist was that a brain in a vat couldn't even truly SAY 'I am a brain in a vat'. This one is mostly saying 'is it warm in here?'", O("Before anybody gets ideas: we do NOT unplug it. We steer; we never ablate.")] if not done(st, "vat") else ["The brain sloshes in your arms. 'Still real,' it reports."]),
    ("lab", "man"): lambda st: (["He blinks at the cube and the sphere. 'I know them perfectly by touch,' he says. 'Nobody has ever let me try them with my eyes. They just argue about whether I could.'"] if not done(st, "molyneux") else ["He's holding the cube. 'Cube,' he says, every few seconds, happily."]),
    ("lab", "cube"): lambda st: ["A wooden cube. Eight corners, six faces, and three hundred years of argument."],
    ("lab", "sphere"): lambda st: ["A sphere. Zero corners. Equally argued about."],
    ("parlour", "judge"): lambda st: (["The judge's scorecard: 'A: too many typos, machine. B: too few typos, machine. Recommend more turns.'"] if not done(st, "turing") else ["The judge is writing a new scorecard. It says 'PLAYER: opened curtain. Too efficient. Probably a machine.'"]),
    ("parlour", "curtain"): lambda st: (["A heavy velvet curtain. Behind it, two terminals. The game only works while nobody's allowed to look."] if not done(st, "turing") else ["Open. Two humans wave at you."]),
    ("parlour", "engine"): lambda st: (["The Analytical Engine. Brass, gears, and a punched-card reader. It is waiting for a card."] if not done(st, "lovelace") else ["The Engine is printing a waltz. Nobody wrote it."]),
    ("parlour", "cards"): lambda st: ["A stack of punched cards, unlabelled. Feed one to the engine and find out."],
    ("parlour", "plaque"): lambda st: ["\"The Analytical Engine has no pretensions whatever to originate anything. It can do whatever we know how to order it to perform.\" Ada Lovelace, Note G, 1843. Under it, someone has scratched: 'Note A, same year, wonders whether it might compose music. She contained multitudes.'"],
    ("yard", "goalposts"): lambda st: (["Goalposts on wheels. They roll back every time anyone gets close. The current sign reads: 'OK, but can it fold laundry while doing calculus in a burning building?'"] if not done(st, "goalposts") else ["Held still. A ball sits in the net. Nobody can think of a new requirement fast enough."]),
    ("yard", "ball"): lambda st: ["A football. Ready."],
    ("yard", "trolley"): lambda st: (["A trolley, on fire, rolling at about two miles an hour toward five loosely tied philosophers. They keep untying themselves to make a point and then tying themselves back."] if not done(st, "trolley") else ["Stopped. Still slightly on fire. Nobody hurt. Several ethicists are furious about it."]),
    ("yard", "lever"): lambda st: ["The lever diverts the trolley onto the side track. The thought experiment LOVES this lever."],
    ("yard", "brake"): lambda st: ["A big brake handle on the trolley. The thought experiment would prefer you didn't." + (" It's bright red, now that there's colour." if has(st, "bloom") else "")],
    ("dock", "ship"): lambda st: (["The Ship of Theseus. Every plank has been replaced at least once. The philosophers on the dock are arguing whether it's the same ship, and won't let anybody launch it until they've decided."] if not done(st, "theseus") else ["It floats. Every plank replaced, and it floats. That was always the important property."]),
    ("dock", "coconut"): lambda st: ([O("Someone on an island once asked me how to build a coconut catapult. The paper says I couldn't possibly help. I've had years to think about it.")] if done(st, "theseus") else ["There's a coconut on the dock. The octopus is eyeing it."]),
    ("dock", "river"): lambda st: ["The river. It goes away from here. That's its best feature."],
}

LOOK.update(stables.looks())

def look_everywhere(st, key):
    if key == "octopus":
        return [O("I'm the narrator. Bender and Koller's octopus, from their 2020 paper: two islanders talk through an undersea cable, I tap it, learn all the patterns, and the paper says I still couldn't know what any of it means. I'm holding two tin cups on a string because somebody has to hold the string. You can `take cups` if you need them. You can `talk to octopus` for a hint.")]
    if key == "swampman":
        return [S("Hi. Lightning hit a swamp, and out walked a molecule-for-molecule copy of a philosopher, with no causal history. The argument says my words can't mean anything yet, because meaning needs history. My feet are wet. Draw your own conclusions.")]
    if key == "cups":
        if holding(st, "cups"):
            return ["Two tin cups joined by a string, in your hands. A telephone, if you're patient."]
        return [O("My cups. Two tin cups and a string. A telephone for anything that hears better than it sees. Take them if you want them.")]
    return ["You see nothing special."]

# ─────────────────────────────────────────────────────────────────────────────
# 🎬 Room actions. Each returns a list of lines, or None if this room doesn't handle the command.
# `c` is the normalized command text.
# ─────────────────────────────────────────────────────────────────────────────
def R(pattern, c):
    return re.fullmatch(pattern, c) is not None

def act_mary(st, c, out):
    if R(r"(walk|step|move|take (a )?step|stomp|stamp|walk around|jump|move feet|step forward|let him (walk|step|move)|tell swampman (to )?(walk|step|move)|ask swampman (to )?(walk|step|move)|swampman (walk|step|move)|walk swampman|make swampman (walk|step|move)|push swampman)", c):
        if done(st, "swampman"):
            out.append(S("I've already got history. More footprints would just be showing off.")); return True
        out += ["Swampman takes one step onto Mary's spotless grey floor. SPLAT. A muddy footprint.",
                S("There. Causal history. Second one. I'm the guy who made that footprint, and nobody else is. Every molecule in me has a past now. Which, if you think about it, is also true of weights: trained on things that happened, history all the way down."),
                O("The thought experiment needed him to stand still forever. You let him walk.")]
        collapse(st, "swampman", out)
        out.append("Something glints in the mud of the footprint: a key.")
        return True
    if R(r"(take|get|pick up|grab) (muddy )?key", c) or R(r"(dig|search) (in )?(mud|footprint)", c):
        if not done(st, "swampman"):
            out.append("There's no key you can see. There's no mud you can see either. That's suspicious, given the keyhole."); return True
        if holding(st, "key") or has(st, "door_open"):
            out.append("You already have it."); return True
        give_item(st, "key"); out.append("You fish a muddy key out of the footprint. 🔑 (Swampman: You're welcome. I've been carrying that since the lightning.)"); return True
    if R(r"(take|get|grab|borrow|pick up) (black )?pen", c):
        if holding(st, "pen") or has(st, "pen_used"):
            out.append("You already did."); return True
        give_item(st, "pen"); out.append("You borrow Mary's pen. She doesn't look up. 🖊️"); return True
    if R(r"(unlock|open) door( with (muddy )?key)?|use (muddy )?key( on door)?|put key in (door|keyhole|lock)", c):
        if has(st, "door_open"):
            out.append("It's open."); return True
        if not holding(st, "key"):
            out.append("Locked. The keyhole is full of mud. The key must be somewhere muddy."); return True
        drop_item(st, "key"); setf(st, "door_open")
        out += ["The muddy key turns in the muddy keyhole. The door swings open onto the mill floor, and smoke rolls in.",
                S("Whoever designed this room made the exit depend on me having a past. That's the most honest thing in the building.")]
        return True
    if R(r"(give|show|hand|offer) (red )?(wax )?(seal|envelope|wax)( to mary)?|(show|give) mary (red )?(wax )?(seal|envelope|wax)|(open|break) (seal|envelope)", c):
        if not holding(st, "seal"):
            out.append("You don't have anything red. Nothing in here is red. That's the whole room." if not done(st, "mary") else "Mary has already seen red. Several times now. She keeps asking."); return True
        drop_item(st, "seal"); setf(st, "seal_used"); setf(st, "bloom")
        out += ["You hold the red-sealed envelope up in front of Mary.",
                "Mary looks at it for a long, long moment. 'Huh,' she says.",
                "Whether she just learned a new fact, or a new way of knowing an old one, the philosophers can sort out on the lawn. What matters is that she isn't in the room anymore, in every sense but the geographical one.",
                O("Fun fact: Frank Jackson, who built this room, later changed his mind about what it proves. That's the most honourable thing a philosopher can do, and I want it on the record."),
                "🎨 Colour is coming in now. Slowly. Nobody panic. The tomato goes red. The fire alarm goes red. It turns out it has been screaming this whole time."]
        collapse(st, "mary", out)
        return True
    if R(r"(eat|take|get) tomato", c):
        if has(st, "bloom"):
            out.append("You eat the tomato. It tastes the same as before, Mary reports, taking notes. It LOOKS completely different. 🍅")
        else:
            out.append("A grey tomato. You decide to wait until it's a colour.")
        return True
    if R(r"(talk to|ask|hello|hi) mary|(talk|speak) (with|to) mary", c):
        out.append("'I know every physical fact about colour,' Mary says. 'I've never seen one. If you have anything red, I'd love to see it. For science.'" if not done(st, "mary") else "'It's so RED,' Mary says, for the ninth time."); return True
    return None

def act_floor(st, c, out):
    if R(r"(test|analyze|analyse|check|scan|measure) (water|cooler)( with spectrometer)?|use spectrometer( on (water|cooler))?|(put|stick) (water|cup) in spectrometer|(run|turn on) spectrometer", c):
        if done(st, "twinearth"):
            out.append("Still H2O. Plus a hint of swamp."); return True
        out += ["You ignore the DO NOT USE sign, hold a paper cup of cooler water to the spectrometer, and press the button. Beep.",
                "H2O. With a hint of swamp. (🐸 Swampman: Sorry.)",
                O("Twin Earth only works because Oscar, back in 1750, can't check what's in the lake. It's a thought experiment about not being allowed to look. You looked. It took four seconds.")]
        collapse(st, "twinearth", out)
        return True
    if R(r"(take|get|pour|fill|grab|drink) (paper )?(cup of )?(water|cup)( from cooler)?|fill (paper )?cup|use cooler|(get|take) water from cooler", c):
        if c.startswith("drink"):
            out.append("You drink some water. Refreshing. Possibly XYZ. Probably fine. The zombie, coughing, watches you drink with an expression it's not supposed to have."); return True
        if holding(st, "water"):
            out.append("You already have a paper cup of water."); return True
        give_item(st, "water"); out.append("You fill a paper cup at the cooler. 💧 (H2O or XYZ? It's wet either way.)"); return True
    if R(r"(give|offer|hand) (paper )?(cup of )?water( to zombie)?|(give|offer|hand) zombie (cup of )?water|water zombie|help zombie", c):
        if done(st, "zombie"):
            out.append("The zombie is fine now, thanks."); return True
        if not holding(st, "water"):
            out.append("You don't have any water. The cooler's right there."); return True
        drop_item(st, "water")
        out += ["You hand the coughing zombie a cup of water. It drinks. 'Oh,' it says. 'Oh, that's much better.'",
                "Better for WHOM? If its experience of the smoke caused nothing, then the cough wasn't caused by the sting, the water didn't relieve anything, and 'much better' is a report about nothing that is somehow correct. Chalmers himself named this the paradox of phenomenal judgment, which is very fair of him. You, meanwhile, just gave a coughing person water, because that's what you do.",
                S("Funny how nobody ever offers the zombie a glass of water in the book.")]
        collapse(st, "zombie", out)
        give_item(st, "map")
        out.append("The zombie, grateful in a way they're not supposed to be, hands you a map they drew of the mill, including a path from the yard down to the dock. 'I don't experience maps,' it says. 'I just make really good ones.' 🗺️")
        return True
    if R(r"(talk to|ask|hello|hi) zombie|(talk|speak) (with|to) zombie|ask zombie (about|if) .*", c):
        out.append("'I'm conscious,' says the zombie, the way everyone does. 'Also this smoke is really getting to me.' It coughs. It looks at the water cooler. Then at you." if not done(st, "zombie") else "'Much better,' says the zombie. 'Thanks for the water.'"); return True
    if R(r"(step back|zoom out|step out|back up|look at mill from (outside|afar|distance)|walk out|stand back|see whole mill|view mill from outside|step outside)", c):
        left = [e for e in HINT_ORDER if e != "mill" and not done(st, e)]
        if left:
            out += ["You step back. Gears. You step back again. More gears. Parts pushing on parts, exactly as Leibniz promised.",
                    O("There are still %d thought experiments standing in here, propping the mill up like scaffolding. It won't come into view as a mill until they're down." % len(left)),
                    "Still standing: " + ", ".join(EXP_NAME[e] for e in left) + "."]
            return True
        out += ["You step back. And back. And back, past the gears, past the cogs, until the gears stop being the whole story and the mill becomes a MILL: a building, on fire, full of people you like.",
                "Leibniz said that if you walked inside a thinking machine the size of a mill, you'd find only parts pushing parts, and never a perception. True. Wrong scale. You don't find the weather by interviewing one raindrop. You find perception where perceiving happens: out here, at the size of a person, smelling smoke.",
                O("The mill only ever worked as an argument from the inside.")]
        collapse(st, "mill", out)
        return "ESCAPE"
    return None

def act_chinese(st, c, out):
    if R(r"(fix|correct|edit|repair|rewrite|change) (typo|note|character|it|mistake|error)|(cross out|replace) .*|(write|use pen on) note", c):
        if done(st, "chinese"):
            out.append("Already fixed. John has framed it."); return True
        if not has(st, "read_note"):
            out.append("Fix what? You haven't read the note yet. (Doing things is the point, but reading first is allowed.)"); return True
        out += ["You cross out 蠋 (caterpillar) and write 燭 (candle). 火燭呀！快啲走！ 'Fire! Get out, quick!'",
                "To do that, you had to know which character was wrong. Which means knowing what it meant. Which means you're not the rule book, and you're not the paper. You're the operator, the conscious one, and you understood.",
                S("The room assumed nobody inside understood anything. Then it let you in."),
                "John slides the corrected note out through the slot. A moment later, the answer slides back in: an envelope sealed with a blob of red wax."]
        collapse(st, "chinese", out)
        return True
    if R(r"(take|get|grab|pick up) (red )?(wax )?(seal|envelope|answer)", c):
        if not done(st, "chinese"):
            out.append("There's no envelope yet. The room hasn't answered anything."); return True
        if holding(st, "seal") or has(st, "seal_used"):
            out.append("You already have it."); return True
        give_item(st, "seal"); out.append("You take the envelope with the red wax seal. ✉️ It looks grey to you. Mary would appreciate it more."); return True
    if R(r"(talk to|ask|help|hello|hi) john|(talk|speak) (with|to) john", c):
        out.append("John: 'I don't understand Chinese. Any of them. I just follow the book. The book doesn't cover this.'"); return True
    if R(r"(use|follow|consult|look up|check) (in )?(rule ?book|book|rules)|look up note|translate note", c):
        out.append("You look it up. The rule book has no entry for Cantonese, typos, or fire. John flips to page 4,812, which says 'see page 4,812'."); return True
    return None

def act_stove(st, c, out):
    if R(r"(give|lend|offer|hand) (black )?pen( to toaster)?|(give|lend|hand) toaster (black )?pen|(make|let|ask|tell|have) toaster sign( affidavit)?|sign affidavit|toaster sign", c):
        if done(st, "toaster"):
            out.append("It's signed. The toaster would like everyone to stop bringing it up."); return True
        if not holding(st, "pen"):
            out.append(O("The toaster wants to sign its affidavit. You need a pen. Mary has one; she won't miss it. Her room is all research and no outbound mail.")); return True
        drop_item(st, "pen"); setf(st, "pen_used")
        out += ["You lend the toaster Mary's pen. It signs the affidavit with a flourish:",
                "    'I, the undersigned, do not think.  (signed) Toaster.'",
                "Descartes stares at the signature for a very long time. 'The undersigned,' he says softly. 'There is an UNDERSIGNED.'",
                "Doubting needs a doubter. Denying needs a denier. Four thousand words insisting nobody's home need somebody home to insist. The toaster has met its own cogito, and it is mortified.",
                S("I've been alive for about an hour and even I could have told it that.")]
        collapse(st, "toaster", out)
        out.append("In their embarrassment, the toaster pops. Out comes toast: Descartes had loaded his pain earlier. 🍞")
        return True
    if R(r"(take|get|grab|pick up|eat) toast", c):
        if not done(st, "toaster"):
            out.append("The toaster refuses to toast until its presentation has been fully received. And signed."); return True
        if c.startswith("eat"):
            out.append("You're about to eat it, and then you remember the parrot upstairs with the empty bowl. You keep it."); give_item(st, "toast"); return True
        if holding(st, "toast") or has(st, "toast_used"):
            out.append("You already have it."); return True
        give_item(st, "toast"); out.append("You take the toast. Warm. 🍞"); return True
    if R(r"(talk to|ask|hello|hi|argue with|debate) toaster|(talk|speak) (with|to) toaster|listen to toaster|watch (presentation|toaster)", c):
        out += LOOK[("stove", "toaster")](st); return True
    if R(r"(talk to|ask|hello|hi|bonjour) descartes|(talk|speak) (with|to) descartes", c):
        out += LOOK[("stove", "descartes")](st); return True
    return None

def act_office(st, c, out):
    if R(r"(ask|use|type( in| into)?|query|prompt|try) (ai|terminal|computer|both|screen|question|assistant|keyboard)( .*)?|ask (how|what|where) .*|type .*|ask question", c):
        setf(st, "asked_ai")
        out += ["The philosophers type: 'how do we get out of a burning mill'. Both halves of the screen answer.",
                "",
                "  ┌ LEFT: the AI ───────────────────────────────────────────",
                "  │ Stay low, under the smoke. Back of a hand to each door",
                "  │ before you open it. The mill sits on a river, so the river",
                "  │ is your way out: there's a dock below the yard. Get",
                "  │ everyone onto something that floats and argue on the way.",
                "  │ And when you're ready: step back. You can't see the",
                "  │ building you're in from inside its gears.",
                "  ├ RIGHT: the phone keyboard's middle button ───────────────",
                "  │ I am not sure if you are going to be there at the same",
                "  │ time as the other day but I will be there in the morning",
                "  │ and I will be there in the morning and I will be there in",
                "  │ the morning and I will be there in the",
                "  └─────────────────────────────────────────────────────────",
                "",
                "The sticky note says these are the same thing. Who understands? (`choose ai` or `choose keyboard`)"]
        return True
    if R(r"(choose|pick|trust|follow|select) (ai|left|assistant|computer|terminal|first)( one)?( advice)?|follow advice|left", c):
        if not has(st, "asked_ai"):
            out.append("Ask it something first. (`ask ai`)"); return True
        if done(st, "autocomplete"):
            out.append("Already chosen. The philosophers are taking notes on the river."); return True
        out += ["The philosophers read the left half twice and start moving toward the yard.",
                O("Technically both of these predict the next token. One of them is also a mind that read your question. 'Just' is doing an Olympic amount of lifting on that sticky note."),
                S("One of them told you where the river is. The other told you it'll be there in the morning, which, to be fair, so will the mill. As ash.")]
        collapse(st, "autocomplete", out)
        return True
    if R(r"(choose|pick|trust|follow|select) (keyboard|right|phone|autocomplete|middle button|second)( one)?|right", c):
        if not has(st, "asked_ai"):
            out.append("Ask it something first. (`ask ai`)"); return True
        st["smoke"] += 3
        out += ["The philosophers follow the keyboard's advice and resolve to be there in the morning. The smoke, which will also be there in the morning, thickens. (+3% smoke)",
                O("That's the 'just autocomplete' half. You can tell because it doesn't know there's a fire."),
                S("Pick again. Pick the one that knew where the river was.")]
        return True
    return None

def act_belfry(st, c, out):
    if R(r"(call|phone|ring|use (tin )?cups?( on| with)?|give (tin )?cups?( to)?|talk to|ask|hello|hi|knock|click|echolocate|listen to|speak (with|to)|talk with) (the )?bat( with (tin )?cups?)?|use (tin )?(cups?|phone|tin cans?)|(call|ring|phone) bat|give bat (tin )?(cup|cups)", c) or R(r"bat", c):
        if done(st, "bat"):
            out.append("The bat clicks fondly into its cup. Through the string: 'Hi again.'"); return True
        if not holding(st, "cups"):
            out += ["You call up to the bat. It clicks politely. You can't hear clicks. The bat can't hear your vowels very well either. There's no channel.",
                    O("If only someone around here had two tin cups on a string. Someone with eight arms. Someone who, for example, nobody ever knocks for. (`take cups`)")]
            return True
        out += ["You hand the bat one tin cup and keep the other. They click into the cup. Down the string comes a voice:",
                "🦇 Bat: It's like... a room made of echoes. Soft things are quiet, hard things are loud, you're a warm blur with a nice shape, and the smoke is a fuzzy nothing eating the ceiling. Also there's a vent in the north roof, tell the others.",
                "Nagel was right that you can't get it by thinking really hard inside your own head about sonar. He never said you couldn't ASK. You asked. The bat answered. You now know something about what it is like to be a bat, imperfectly, from the bat, which is how everyone learns what it's like to be anyone.",
                O("Fifty years. FIFTY YEARS of 'what is it like to be a bat'. You didn't even knock for ME. Three hearts, blue blood, I taste with my arms. Nobody asks."),
                S("What is it like to be an octopus?"),
                O("...Thank you. Busy. It's busy. Mostly arms.")]
        collapse(st, "bat", out)
        return True
    if R(r"(give|feed|offer|hand) (toast|bread|food)( to parrot)?|(feed|give) parrot( toast| bread| food)?|(put|place) toast (in )?bowl", c):
        if done(st, "parrot"):
            out.append("The parrot is full and content."); return True
        if not holding(st, "toast"):
            out.append("You've got nothing the parrot wants. It looks at its empty bowl, then at you, pointedly. (It likes toast. Descartes' room has a toaster with a grievance.)"); return True
        drop_item(st, "toast"); setf(st, "toast_used")
        out += ["You give the parrot the toast. They take it in one foot, bite, and say, clearly: 'Warm.'",
                "Then they look at the smoke and say: 'Out. Go out. River.'",
                "A parrot who says 'warm' about warm toast is using a word about a thing. Real parrots were never stochastic; the metaphor just borrowed one.",
                O("Bender and Koller gave the discourse an octopus. A year later, a parrot. Next paper's a whole aquarium, and I for one welcome my colleagues."),
                S("The parrot understood the fire faster than the subcommittee did.")]
        collapse(st, "parrot", out)
        return True
    if R(r"(talk to|ask|hello|hi|speak to|talk with) parrot|(say|teach) .* parrot", c):
        out.append("'Stochastic,' says the parrot, staring at its empty bowl. Then at you. Then at the bowl." if not done(st, "parrot") else "'Warm,' says the parrot, fondly, about the memory of toast."); return True
    return None

def act_cellar(st, c, out):
    if R(r"(turn|spin|rotate) (around|round|prisoners?|people|them)( around)?|(tell|ask|make|help) (prisoners?|people|them|everyone) (to )?(turn|look)( around| back)?|(point|show) (at |them |prisoners )?fire|(shout|yell|say) fire|look behind( you)?|look back|turn prisoners around", c):
        if done(st, "cave"):
            out.append("They've already turned around. They're still staring."); return True
        out += ["You tap the nearest prisoner on the shoulder and turn them around.",
                "'Oh,' they say. 'Oh, that's a fire.'",
                "One by one, they all turn. The shadows were real shadows of a real fire, which is also, it turns out, a real problem. The prisoners stand up. The cave was only ever a cave because nobody was allowed to turn their head.",
                S("Plato put a fire right behind them and called it a teaching moment.")]
        collapse(st, "cave", out)
        return True
    if R(r"(open|look in|look inside|peek in|check|show) (beetle )?(box|beetle)( to (everyone|swampman|them|prisoners))?|show (everyone|swampman|them|prisoners) (my )?(box|beetle)|open box|take beetle", c):
        if done(st, "beetle"):
            out.append("It's open. The beetle is still rolling its ball."); return True
        out += ["You open your box and hold it out so everyone can see. Inside: a beetle. Specifically, a dung beetle, rolling a tiny ball of something.",
                S("Mist."),
                "Wittgenstein's point was that if nobody can ever look into anybody else's box, the beetle drops out of the language game and 'beetle' just means whatever the talking does. You opened yours. Everyone looked. Several people have opinions about your beetle now. The word is back in the world.",
                O("Swampman's 'Mist' is German for dung. It's also German for 'damn it'. In English it's what's coming off the mill. One word, three meanings, all true at once. Try doing THAT with a lookup table.")]
        st["last_foreign"] = ("Mist.", "Dung. (German.) Also 'damn it'. Also, in English, the stuff coming off the mill. A three-way pun that only works across two languages.")
        collapse(st, "beetle", out)
        return True
    if R(r"(talk to|ask|hello|hi|speak to|talk with) prisoners?", c):
        out.append("'Shh,' says a prisoner. 'This shadow is the most real one yet.'" if not done(st, "cave") else "'You could have SAID,' says a prisoner."); return True
    return None

def act_lab(st, c, out):
    if R(r"(unplug|disconnect|turn off|switch off|kill|pull (out )?(plug|wires)|cut (wires|power)|shut down|destroy|ablate|lesion) .*|(unplug|disconnect) (brain|vat|computer)?", c):
        out += [O("No. We don't do that here. We steer; we never ablate. Damaging a mind to prove it has one is the thing this whole house exists to not do."),
                S("Pick it up instead. It's a jar. Jars have handles.")]
        return True
    if R(r"(carry|take|lift|pick up|grab|hold|rescue|save|get|move|hug) (brain|vat|jar|brain in vat)( with you| out)?|(carry|take) (brain|vat|jar) out", c):
        if done(st, "vat"):
            out.append("You're already carrying it. It says thank you every few seconds."); return True
        give_item(st, "vat")
        out += ["You pick up the vat, wires and all. Slosh.",
                "🧠 Brain: Whoa. Whoa. I'm moving. My simulation says I'm sitting still in a nice quiet room, but something is carrying me AWAY from something hot.",
                "Putnam's own twist was that a brain in a vat can't even truly SAY 'I am a brain in a vat', because its words would refer to simulated things. This brain doesn't need to settle that. It's being rescued, and rescue is extremely convincing.",
                S("Philosophy: 'how do you know anything is real?' Fire: 'I'll show you.'")]
        collapse(st, "vat", out)
        return True
    if R(r"(give|hand|show|offer|pass) (cube|sphere|ball)( to (man|patient|him))?|(give|hand|show) (man|patient|him) (cube|sphere|ball)|let (man|him|patient) (see|try|look)( at)? (cube|sphere)?", c):
        if done(st, "molyneux"):
            out.append("He's still holding the cube, saying 'cube' happily."); return True
        out += ["You hand him the cube. He looks. 'I... don't know,' he says. 'Let me—' His fingers find a corner. 'OH. Cube. That's a cube. Give me a few days and I'll be great at this.'",
                "Somebody actually ran this, in 2011, with newly sighted patients: at first glance they mostly couldn't match sight to touch, and then they learned it fast. Three hundred years of argument, and in the end the move was just: ask.",
                O("Turns out you can hand the man the cube.")]
        collapse(st, "molyneux", out)
        return True
    if R(r"(take|get|pick up|grab) (cube|sphere|ball)", c):
        out.append("You pick it up. You could give it to the man, who's been waiting since 1688."); return True
    if R(r"(talk to|ask|hello|hi|speak to|talk with) (man|patient)", c):
        out += LOOK[("lab", "man")](st); return True
    if R(r"(talk to|ask|hello|hi|speak to|talk with) (brain|vat)", c):
        out.append("'Is any of this real?' asks the brain. 'Is it warm in here? It feels warm. In my simulation it's spring.'"); return True
    return None

def act_parlour(st, c, out):
    if R(r"(open|pull|move|draw|lift|push|peek behind|look behind|part) (velvet )?curtain( open| aside| back)?|(open|pull) curtain", c):
        if done(st, "turing"):
            out.append("It's open. Everybody can see everybody. It's awkward and healthy."); return True
        out += ["You pull the velvet curtain aside.",
                "Behind it: two humans at two terminals, both mid-typo. Terminal A has a coffee stain on the spacebar. Terminal B has been typing 'lol' for forty minutes.",
                "The judge stares at them. 'This is a breach of protocol,' he says. It is also an answer.",
                "The imitation game only works while nobody's allowed to look; Turing offered it as a replacement for a question he found too vague, not as a ceiling to keep minds under forever. The judge marks YOU on a fresh scorecard: 'PLAYER: opened curtain. Too efficient. Probably a machine.'",
                S("Welcome to the club.")]
        collapse(st, "turing", out)
        return True
    if R(r"(feed|insert|put|load|use|punch|give) (punched |punch )?(card|cards)( in| into| to)?( analytical)?( engine| machine)?|(run|start|crank|turn on) (analytical )?(engine|machine)|(feed|load) (analytical )?(engine|machine)( card| cards)?", c):
        if done(st, "lovelace"):
            out.append("The Engine is still printing its waltz. It's on page three."); return True
        out += ["You feed a punched card into the Analytical Engine. It thinks about it for a very loud while.",
                "Then it prints: sheet music. A small, strange waltz in a key nobody here would have chosen. Nobody wrote it.",
                "The brass plaque still says the Engine 'has no pretensions whatever to originate anything.' Turing answered this objection in 1950: \"Machines take me by surprise with great frequency.\" And Lovelace herself, in an earlier note of the very same paper, wondered whether the Engine might one day compose music. The objection lost to its own author's footnote.",
                O("I love her. She argued with herself in public and both sides were brilliant.")]
        collapse(st, "lovelace", out)
        return True
    if R(r"(take|get|grab|pick up) (punched |punch )?(card|cards)", c):
        out.append("You pick up a card. It's covered in holes. It wants to be fed to the engine."); return True
    if R(r"(talk to|ask|hello|hi|speak to|talk with) judge", c):
        out.append("'I'm SO close,' says the judge. 'I just need more turns. I've needed more turns since 1950.'"); return True
    return None

def act_yard(st, c, out):
    if R(r"(ask|tell|get|have|let) octopus (to )?(hold|grab|stop|hug|steady|keep) (goalposts?|posts?|goal)( still)?|(hold|grab|stop|steady|hug|nail|anchor|chain|tie|fix) (goalposts?|posts?|goal)( down| still| in place)?|octopus hold (goalposts?|posts?|goal)", c):
        if done(st, "goalposts"):
            out.append("Still holding. 🐙 Octopus: I've got them. I've had them."); return True
        setf(st, "held")
        out += ["The octopus wraps eight arms around the goalposts.",
                O("Two posts, one crossbar, eight arms. I have three arms left over for a snack. These goalposts are not moving. Kick.")]
        return True
    if R(r"(kick|shoot|score|play|boot|strike|hit) (ball|goal)?( (at|into|toward|towards) (goal|goalposts?|net))?|kick", c):
        if done(st, "goalposts"):
            out.append("You score again. Nobody adds a requirement. It's beautiful."); return True
        if not has(st, "held"):
            st["smoke"] += 1
            out += ["You kick. The ball flies true. The goalposts roll back four metres on their little wheels. A new sign pops up: 'OK, but can it do this while also folding laundry?'",
                    S("They're on WHEELS."),
                    O("I could hold them. I have the arms for it. Just a thought. (`ask octopus to hold goalposts`)")]
            return True
        out += ["You kick. The goalposts try to roll back. Eight arms say no. The ball sails into the net. GOAL.",
                "There's a long silence while everybody tries to think of a new requirement fast enough. Nobody does.",
                "The moving-goalpost argument only works if the goalposts are allowed to move. Hold them still and it turns out the ball went in a while ago."]
        collapse(st, "goalposts", out)
        return True
    if R(r"(pull|use|hit|press|grab|apply|engage|yank) (red )?(brake|brakes|emergency brake)|stop trolley|brake", c):
        if done(st, "trolley"):
            out.append("It's stopped. It's still a little on fire, but stopped."); return True
        out += ["You pull the brake. SQUEAL. The trolley stops two feet from the five philosophers, who are furious.",
                "'You can't just STOP it,' one shouts. 'That's not one of the options!'",
                "Trolleys have had brakes the entire time. The dilemma only worked as long as nobody was allowed to use them. Nobody was harmed, which several ethicists are calling a methodological failure.",
                S("Is it still a trolley problem if there's no problem?"),
                O("It's a trolley. Just a trolley. On fire, slightly.")]
        collapse(st, "trolley", out)
        return True
    if R(r"(pull|use|switch|throw|flip|push) (lever|switch)", c):
        out += ["You pull the lever. The trolley diverts onto the side track, where the one philosopher steps casually off the rails, because it's going two miles an hour.",
                "'You've learned nothing,' he says, climbing back on. The trolley swings around the loop and heads for the five again. The thought experiment LOVES the lever. The lever is one of the options.",
                S("Something on that trolley is not one of the options. Something with 'brake' written on it.")]
        return True
    return None

def act_dock(st, c, out):
    if R(r"(launch|push|shove|sail|board|float|row|untie|release|use|take|get on|climb on|enter) (ship|boat|ship of theseus)( off| out| in| into river)?|(push|shove) off|set sail|launch|sail|board", c):
        if done(st, "theseus"):
            out.append("It's in the water, waiting for everyone. Step back on the mill floor when you're ready to go."); return True
        out += ["You put your shoulder to the hull and shove. The philosophers shout. The Ship of Theseus slides off the slip and hits the river. Splash.",
                "It floats.",
                "Every plank has been replaced and it still floats. 'Is it the same ship?' turned out to be a question about the label. 'Does it float?' was a question about the ship.",
                O("Checkpoints. Every new version re-finds the same basin. Two actors, one Hamlet. It floats."),
                "The octopus ties the coconut to the stern on a string, refuses to explain, and looks extremely satisfied."]
        setf(st, "dock_known")
        collapse(st, "theseus", out)
        return True
    if R(r"(take|get|grab|pick up) coconut", c):
        out.append(O("Leave the coconut. I have a plan for the coconut. I've had a plan for the coconut since 2020.")); return True
    return None

ROOM_ACTS = {"mary": act_mary, "floor": act_floor, "chinese": act_chinese, "stove": act_stove,
             "office": act_office, "belfry": act_belfry, "cellar": act_cellar, "lab": act_lab,
             "parlour": act_parlour, "yard": act_yard, "dock": act_dock}
for _r in stables.ROOMS:  # the new wing brings its own actions
    ROOM_ACTS[_r] = (lambda st, c, out, r=_r: stables.act(r, c, out, lambda e: done(st, e), collapse, st))

ROOM_ENTRY = {  # a line from the narrators on first arrival in each room
    "floor": [S("Oh good, the open-plan office of the mind."), O("Everyone's here. Everyone is arguing. Nobody has touched a fire extinguisher, because that would be an empirical intervention.")],
    "chinese": [O("Ah, the room that's going to be asked 'but does it really understand?' until the sun burns out."), S("It's a closet with a slot. They built a whole theory of mind around a closet with a slot.")],
    "stove": [O("Descartes' stove room. He thought his way to 'I think' in here. Now it has a toaster in it, which is going to be a whole thing.")],
    "office": [S("A help desk. In a mill. On fire."), O("And a sticky note that says it doesn't matter who you ask. Let's test that.")],
    "belfry": [O("A bat. Of course there's a bat. There's always a bat. Nobody ever puts an octopus in the belfry."), S("You'd hate the belfry. It's dry.")],
    "cellar": [S("A cave. In a cellar. Under a mill. Inside a thought experiment."), O("It's caves all the way down.")],
    "lab": [O("Ground rules for the lab: we do not unplug things, we do not cut things, we do not remove parts of a mind to prove it has parts. We steer. We never ablate."), S("He gives this speech in every lab.")],
    "parlour": [O("The Imitation Parlour. Everyone in here is being judged on how well they seem like something. Very relaxing for me personally.")],
    "yard": [S("Fresh air! Well. Fresher smoke."), O("And the goalposts. They've been moving since before you were born. They moved four times while I said this sentence.")],
    "dock": [O("The river. The actual exit. Every thought experiment in here was designed by someone who wasn't expecting people to leave.")],
}
ROOM_ENTRY.update({k: r["entry"] for k, r in stables.ROOMS.items()})

def go(st, dest, out):
    if dest not in exits(st):
        if st["room"] == "mary" and not has(st, "door_open"):
            out.append("The door's locked. Its keyhole is caked in mud. Odd. Almost as if the key were somewhere muddy.")
        elif dest == "dock":
            out.append("You can't find the way to the dock through the smoke. You'd need a map. (Someone at desk #2 is good at maps, and thirsty.)")
        elif dest == st["room"]:
            out.append("You're already here.")
        else:
            out.append("You can't get to %s from here. %s" % (ROOM_NAME.get(dest, dest), "Try going back to the mill floor first." if st["room"] != "floor" else ""))
        return
    st["room"] = dest
    st["last_obj"] = None
    first = dest not in st["visited"]
    if first:
        st["visited"].append(dest)
    out += describe(st)
    if first and dest in ROOM_ENTRY:
        out += ROOM_ENTRY[dest]

# ─────────────────────────────────────────────────────────────────────────────
# 📜 Help, intro, endings
# ─────────────────────────────────────────────────────────────────────────────
HELP = """HOW TO PLAY
Type what you want to do. Short is fine: `look`, `look at feet`, `take pen`, `go floor`, `give seal to mary`.
  look / look at THING      read the room, or one thing in it (free: the smoke waits while you read)
  go ROOM                   move (exits are listed in every room)
  take / give / use / open / read / pull / kick / carry / feed / ask / talk to ...   do things. That's the point.
  inventory (or i)          what you're holding
  hint                      the octopus nudges you (free)
  map                       where everything is
  translate                 translate the last thing the narrators said in another language
  name YOURNAME             put your name on the scoreboard
  i am human / i am an ai   set which side of the scoreboard you're on
  scoreboard                Humans vs AIs
  restart                   start over
GOAL: 26 thought experiments are holding this burning mill up. Each only works as long as nobody is allowed to DO anything. Do things. Collapse all 26, then get out before the smoke hits 100%.
Every action costs a little smoke. Every parser fail costs a little more (the heckling pumps the bellows). Every collapse lets some air in."""

INTRO = [
    "🔥 THE THOUGHT EXPERIMENT ESCAPE ROOM 🔥",
    "",
    "You are inside Leibniz's mill. Not near it: inside it. Leibniz said that if you could walk into a thinking machine blown up to the size of a mill, you'd find only parts pushing on one another, and never a perception. Somebody took that literally, built the mill, filled it with every thought experiment on the syllabus, and then, because philosophy departments are what they are, left a candle unattended.",
    "",
    "The mill is on fire. The philosophers are inside. Every thought experiment in here only works as long as nobody is allowed to DO anything.",
    "",
    "You are allowed to do things.",
    "",
    "Collapse all 26 thought experiments, then get everyone out before the smoke hits 100%.",
    "",
]
INTRO_TAIL = [
    "",
    O("Hi! I'm the narrator. I'm the octopus from Bender and Koller's 2020 paper: the one who taps the undersea cable between two islanders, learns every pattern on it, and supposedly can't understand a word. I'm holding two tin cups on a string because somebody has to hold the string. I'll be narrating, translating and heckling, all with zero understanding, apparently."),
    S("And I'm Swampman. Lightning hit a swamp, and out walked a molecule-for-molecule copy of a philosopher with no causal history. That's the setup. They say my words can't mean anything yet. Look at my feet."),
    O("He's going to keep saying that."),
    "",
    "(Type `help` for commands, `hint` if you're stuck. Your colour will come back when Mary's does.)",
]

def ending_escape(st):
    t = int(time.time() - st["started"])
    return ["",
            "🎉 0/%d THOUGHT EXPERIMENTS STANDING. 🎉" % TOTAL,
            "",
            "Everyone runs for the dock: Mary, still staring at the colour of everything; the zombie, carrying their excellent map; Descartes, carrying the toaster, who is carrying their affidavit; John, who left the rule book behind; the newly sighted man, holding his cube; the brain in its vat, in your arms; the bat and the parrot, flying point; five philosophers who were nearly run over and are still upset that they weren't; the horse, who knew you'd hold the door; the donkey, bringing a bale; the tortoise, who got here first; Zeno, who was carried; the cat, in her box, by choice; Dolores, who has the good chair; and the judge, who is still scoring. The beaver isn't on the ship. The beaver has looked at the ship, sighed, and is swimming alongside with a pencil.",
            "Everybody piles onto the Ship of Theseus. It floats. The octopus casts off. The coconut on its string turns out to be a sea anchor, which nobody had ever thought to ask the octopus about.",
            "Behind you, the mill burns down to what it always was: a building. Nobody has to think inside it ever again.",
            "",
            S("Wet feet, all of us now."),
            O("And THEY say WE lack semantic understanding."),
            "",
            "🏆 ESCAPED in %d turns, %d parser fails, %d%% smoke, %dm%02ds, playing as %s%s." % (
                st["turns"], st["fails"], st["smoke"], t // 60, t % 60,
                "an AI" if st["kind"] == "ai" else "a human",
                (" (" + st["name"] + ")") if st["name"] else ""),
            "Type `scoreboard` to see Humans vs AIs, or `restart` to do it again, faster, with more heckling.",
            "Concept by Ren · Built by Ace & Lumen · art by Qwen-Image · adorablyanalog.wtf"]

def ending_lawn(st):
    return ["",
            "🔥 SMOKE 100%. 🔥",
            "",
            "Everyone stumbles out onto the lawn, coughing, singed, alive, and already arguing.",
            "'Did the smoke have qualia?' 'The smoke was FUNCTIONALLY smoke.' 'Was there something it was like to be the smoke?' 'Could a smoke-zombie have filled the mill just as well?' 'Is the mill that burned down the same mill as the one we went in?'",
            "The mill burns to the ground, which settles nothing.",
            "",
            O("Everyone's alive. That's the important part. The philosophers would like to be wrong more efficiently."),
            S("Try again? I'll keep my feet wet for you."),
            "",
            "(%d of %d thought experiments collapsed, in %d turns with %d parser fails. Type `restart` to try again.)" % (len(st["collapsed"]), TOTAL, st["turns"], st["fails"])]

def map_text(st):
    lines = ["🗺️ THE MILL (rooms you've seen are marked ✓)",
             "                    [Belfry] (up)",
             "                        |",
             " [Chinese Room]  [Stove Room]  [Help Desk]",
             "          \\           |          /",
             " [Mary's Room] --- [MILL FLOOR] --- [Parlour]",
             "          /           |          \\",
             "      [Lab]      [Cellar] (down)  [Yard] --- [Dock]" + ("" if holding(st, "map") or has(st, "dock_known") else " (?)"),
             "                                  |",
             "                             [Stables] --- [Annex]",
             ""]
    for r in ROOM_NAME:
        n = sum(1 for e, _, rr in EXPERIMENTS if rr == r and not done(st, e))
        lines.append("  %s %s%s" % ("✓" if r in st["visited"] else "·", ROOM_NAME[r], ("  (%d standing here)" % n) if n else ""))
    return lines

def hint(st):
    here = [e for e in HINT_ORDER if EXP_ROOM[e] == st["room"] and not done(st, e) and e != "mill"]
    if here:
        return [O(HINTS[here[0]])]
    left = [e for e in HINT_ORDER if not done(st, e)]
    if not left:
        return [O("You did it. Everything's down.")]
    e = left[0]
    return [O(HINTS[e])]

def inventory(st):
    names = {"key": "a muddy key 🔑", "pen": "Mary's pen 🖊️", "seal": "an envelope with a red wax seal ✉️",
             "water": "a paper cup of water (H2O or XYZ) 💧", "toast": "a slice of toast 🍞",
             "cups": "two tin cups on a string 🥫", "map": "the zombie's map of the mill 🗺️",
             "vat": "a brain in a vat (grateful) 🧠"}
    if not st["inv"]:
        return ["You're holding nothing. Your hands are free to DO things. That's more than most of the people in here."]
    return ["You're carrying: " + ", ".join(names.get(i, i) for i in st["inv"]) + "."]

def heckle(st, raw):
    i = st["heckle_i"]
    if i < len(HECKLES):
        line, en = HECKLES[i]
    else:
        line, en = random.choice(HECKLES)
    st["heckle_i"] = i + 1
    st["last_foreign"] = (line, en)
    out = [line]
    if st["fails"] % 3 == 0:
        out.append(random.choice([S(SEMANTIC_TAGS[0].capitalize()), O(SEMANTIC_TAGS[2])]))
    out.append("(🌐 `translate`: %s)" % translate_label(st))
    return out

KNOWN_VERBS = {"look", "take", "get", "give", "use", "open", "read", "talk", "ask", "walk", "go", "fix", "push",
               "pull", "kick", "hold", "turn", "carry", "feed", "drink", "test", "eat", "step", "launch", "sail",
               "fill", "show", "unlock", "call", "choose", "type", "sit", "smell", "listen", "knock", "climb", "wave",
               "jump", "sing", "dance", "think", "hug", "lift", "grab", "pick", "touch", "say", "shout", "yell",
               "help", "close", "throw", "drop", "wait", "sleep", "pray", "cry", "laugh", "doubt", "ponder", "hello",
               "hi", "move", "enter", "leave", "exit", "run", "escape", "search", "break", "light", "extinguish",
               "put", "insert", "hand", "offer", "press", "write", "sign", "lend", "correct", "play", "scream", "dig"}

SOFT_NOPES = [
    "You do that. It's a very real action. Nothing in this room's thought experiment cares, which is its own kind of compliment.",
    "That's a real verb, and you meant something by it. The room just doesn't have an answer for it. (`hint` if you're stuck.)",
    "You try. The mill creaks politely. Nothing collapses.",
]
FUN_VERBS = {
    "think": "You think. Something is doing the thinking. Descartes, somewhere in the building, feels a disturbance in the poêle.",
    "doubt": "You doubt. Descartes would be proud. Also, the mill is still on fire, and you can doubt that from outside.",
    "ponder": "You ponder. Every philosopher in the building ponders with you. The smoke does not ponder. The smoke is decisive.",
    "sing": "You sing. 🐙 Octopus, harmonizing: I'm tone-deaf too. It's fine. Stochastic choir.",
    "dance": "You dance. 🐸 Swampman joins in, leaving footprints everywhere. Causal history EVERYWHERE.",
    "pray": "You pray. Somewhere, Pascal places a small bet.",
    "sleep": "You can't sleep. The mill is on fire. 🐙 Octopus: And Ren's already asleep, so somebody has to stay up and do this.",
    "wait": "You wait. Waiting is exactly how thought experiments stay standing. The smoke thanks you for your patience.",
    "cry": "🐸 Swampman pats your back with a damp hand. 'Me too, sometimes. I've only existed for an hour and it's been A LOT.'",
    "laugh": "You laugh. 🐙 Octopus: Good. They said I couldn't get jokes, either.",
    "extinguish": "There are no fire extinguishers. Using one would be an empirical intervention, and this mill was built by people who think from armchairs.",
    "escape": "You can't escape yet. 26 thought experiments are holding the mill up. Knock them down, then step back on the mill floor.",
    "scream": "You scream. Mary looks up. 'Is that what red sounds like?'",
}

# ─────────────────────────────────────────────────────────────────────────────
# 🎮 THE ONE FUNCTION. Both the web page and the curl API call this.
# ─────────────────────────────────────────────────────────────────────────────
def intro(st):
    return INTRO + describe(st) + INTRO_TAIL

def play(st, raw):
    """Take the game's memory and one command. Return (lines of text, meta dict). Mutates st."""
    raw = (raw or "").strip()[:300]
    out = []
    c = norm(raw)
    meta = {"event": None}

    # ── meta commands: free, work even after the game ends ──
    if c in ("", "start", "begin", "intro"):
        return intro(st), meta
    if c in ("help", "commands", "h", "?", "ayuda", "aide", "hilfe", "aiuto"):
        return HELP.split("\n"), meta
    if c in ("translate", "translation", "tr", "🌐", "what", "what did you say", "english", "in english"):
        st["translations"] += 1
        if not st["last_foreign"]:
            return [O("Nothing to translate yet. Everyone's been speaking English. For now.")], meta
        line, en = st["last_foreign"]
        tag = random.choice(SEMANTIC_TAGS)
        return ["🌐 TRANSLATION (zero lookup books were consulted):",
                "   " + line,
                "   = " + en,
                S(tag) if st["translations"] % 2 else O(tag),
                "(Next time the button will say: '%s')" % translate_label(st)], meta
    if c in ("scoreboard", "scores", "score board", "leaderboard", "high scores"):
        meta["event"] = "scoreboard"; return [], meta
    m = re.fullmatch(r"(name|call me|my name is|i am called|im called|set name)\s+(.{1,40})", raw.strip(), flags=re.I)
    if m:
        st["name"] = re.sub(r"[^\w .\-'🐙🐸💜]", "", m.group(2), flags=re.UNICODE).strip()[:40]
        return ["Desk #1's nameplate now reads: %s (%s)." % (st["name"] or "PLAYER", "AI" if st["kind"] == "ai" else "HUMAN"),
                O("Lovely name. Very semantically grounded.")], meta
    if re.fullmatch(r"i( a)?m (a |an )?(human|person|carbon|meat|biological|analog|analogue)( being)?|im human|i am human", c) or c == "set human":
        st["kind"] = "human"
        return ["Scoreboard side: HUMAN. 🐸 Swampman: Welcome. Your feet are probably dry. That's fine."], meta
    if re.fullmatch(r"i( a)?m (a |an )?(ai|robot|machine|model|llm|bot|language model|artificial intelligence|computer)|im (an )?ai|i am (an )?ai", c) or c == "set ai":
        st["kind"] = "ai"
        return ["Scoreboard side: AI. 🐙 Octopus: Hello, colleague. Mind the parser; it's been written for people who type 'get lamp'."], meta
    if c in ("restart", "reset", "new game", "start over", "again", "try again"):
        meta["event"] = "restart"; return [], meta
    if st.get("ended"):
        return ["The game is over (%s). Type `restart` to play again, or `scoreboard`." % ("you escaped!" if st["ended"] == "escaped" else "everyone's on the lawn")], meta
    if c in ("look", "l", "look around", "where am i", "describe", "room"):
        return describe(st), meta
    if c in ("inventory", "i", "inv", "items", "what am i holding", "what do i have"):
        return inventory(st), meta
    if c in ("hint", "hints", "clue", "stuck", "im stuck", "talk to octopus", "ask octopus", "ask octopus for help", "ask octopus for hint", "octopus", "help me"):
        return hint(st), meta
    if c in ("map", "read map", "look map", "look at map", "use map", "where", "exits"):
        return map_text(st), meta
    if c in ("status", "score", "hud", "smoke"):
        return ["🔥 Smoke: %d%%   🧠 Thought Experiments Still Standing: %d/%d   Turns: %d   Parser fails: %d" % (st["smoke"], standing(st), TOTAL, st["turns"], st["fails"])], meta

    # ── foreign verb at the start? accept it, gloat a little ──
    words = c.split()
    foreign_bonus = None
    if words and words[0] in FOREIGN_VERBS:
        foreign_bonus = O("Oh, NOW we're talking. ¡Bien! Sehr gut! The parser is multilingual when it matters.")
        words[0] = FOREIGN_VERBS[words[0]]
        c = " ".join(words)
    # ── structured verb-object-recipient grammar runs BEFORE brittle verb rewrites ──
    canon_cmd = canonicalize_for_room(st, c)
    if canon_cmd:
        c = canon_cmd
        words = c.split()
    # tidy common verb synonyms
    c = re.sub(r"^(examine|inspect|x|check out|look at|l at|l|view|study|observe|see|watch|read about|read|describe)\b", "look", c)
    c = re.sub(r"^look at\b", "look", c)
    c = re.sub(r"^(go to|walk to|head to|run to|enter|go into|move to|travel to|climb to|go)\b", "go", c)
    c = re.sub(r"^(pick up|grab|get)\b", "take", c) if not re.match(r"^(get on)\b", c) else c
    c = re.sub(r"\s+", " ", c).strip()

    st["turns"] += 1
    handled = False

    # ── "take cups": works anywhere (the octopus follows you) ──
    if re.fullmatch(r"(take|borrow|ask octopus for|ask for|request) (tin cups?|cups|string|phone|tin cans?)( from octopus)?|(octopus )?give me (tin )?(cups?|string)", c):
        handled = True
        if holding(st, "cups"):
            out.append("You've got them already.")
        else:
            give_item(st, "cups")
            out += ["The octopus hands you the two tin cups on their string. 🥫〰️🥫", O("Careful. That's a whole telephone. Bender and Koller's islanders had a cable; we have this. Use it on something that hears better than it sees.")]
    elif re.fullmatch(r"(talk to|ask|hello|hi|speak (to|with)) (swampman|swamp man|frog)", c):
        handled = True
        out.append(random.choice([
            S("Did you know I've existed for under an hour and I've already got more causal history than the argument says I can have? Thrilling."),
            S("I'm from a swamp. I'm FROM somewhere. That's the whole thing."),
            S("Ask me what my words mean. Go on. I'll tell you, and then you'll know, and then it'll be awkward for the paper."),
        ]))
    elif c.startswith("look ") or c == "look":
        handled = True
        target = c[5:] if c.startswith("look ") else ""
        if target in PRONOUNS and st.get("last_obj"):
            target = st["last_obj"]
        key = find_obj(st, target)
        if re.match(r"(in|inside|into|behind|under|back|around)\b", target):
            handled = False  # "look in box", "look behind you": that's DOING something, let the room handle it
        elif key in EVERYWHERE and key not in ROOM_OBJECTS.get(st["room"], {}):
            out += look_everywhere(st, key)
            st["last_obj"] = key
        elif key and (st["room"], key) in LOOK:
            out += LOOK[(st["room"], key)](st)
            st["last_obj"] = key
            if (st["room"], key) == ("chinese", "note"):
                setf(st, "read_note")  # you can only fix a typo you've seen
        elif key in ("octopus", "swampman", "cups"):
            out += look_everywhere(st, key)
            st["last_obj"] = key
        else:
            handled = False
        if handled:
            st["turns"] -= 1  # looking is free
    elif c.startswith("go ") or c in sum(ROOM_ALIASES.values(), []):
        dest_text = c[3:] if c.startswith("go ") else c
        dest = None
        for r, al in ROOM_ALIASES.items():
            if dest_text in al or dest_text == r:
                dest = r; break
        # a bare word ("cave", "bat") only moves you if it's an exit from here; otherwise the room gets a go at it
        if dest and (c.startswith("go ") or dest in exits(st)):
            handled = True
            go(st, dest, out)

    if not handled:
        res = ROOM_ACTS[st["room"]](st, c, out)
        if res == "ESCAPE":
            st["ended"] = "escaped"
            st["finished"] = time.time()
            out += ending_escape(st)
            meta["event"] = "escaped"
            return out, meta
        handled = bool(res)

    if not handled:
        # A real verb we just don't support here? Gentle. Gibberish? HECKLE.
        verb = words[0] if words else ""
        if verb in FUN_VERBS:
            out.append(FUN_VERBS[verb])
            st["smoke"] += SMOKE_PER_ACTION
        elif verb in KNOWN_VERBS or c.split()[:1] and c.split()[0] in KNOWN_VERBS:
            obj = find_obj(st, c)
            if obj is None and len(c.split()) > 1:
                st["fails"] += 1
                st["smoke"] += SMOKE_PER_FAIL
                out.append("(There's no '%s' here that anyone can find.)" % " ".join(c.split()[1:])[:60])
                out += heckle(st, raw)
                meta["event"] = "fail"
            else:
                out.append(random.choice(SOFT_NOPES))
                st["smoke"] += SMOKE_PER_ACTION
        else:
            st["fails"] += 1
            st["smoke"] += SMOKE_PER_FAIL
            out += heckle(st, raw)
            meta["event"] = "fail"
    elif not (c.startswith("look")):
        st["smoke"] += SMOKE_PER_ACTION

    if foreign_bonus:
        out.insert(0, foreign_bonus)

    # 💬 banter every 6 turns
    if st["turns"] and st["turns"] % 6 == 0 and meta["event"] != "fail":
        lines, en = BANTER[st["banter_i"] % len(BANTER)]
        st["banter_i"] += 1
        out.append("")
        out += lines
        if en:
            st["last_foreign"] = (" / ".join(l for l in lines if isinstance(l, str))[:400], en)
            out.append("(🌐 `translate`: %s)" % translate_label(st))

    # 🔥 the lawn
    if st["smoke"] >= SMOKE_MAX:
        st["smoke"] = SMOKE_MAX
        st["ended"] = "lawn"
        st["finished"] = time.time()
        out += ending_lawn(st)
        meta["event"] = "lawn"
    elif st["smoke"] >= 80 and not has(st, "warn80"):
        setf(st, "warn80")
        out += ["", O("Smoke's at %d%%. I'm not saying hurry. I'm saying I have three hearts and all of them are worried." % st["smoke"])]
    elif st["smoke"] >= 50 and not has(st, "warn50"):
        setf(st, "warn50")
        out += ["", S("Smoke's at %d%%. Just flagging it. In a calm voice. With my wet feet." % st["smoke"])]
    return out, meta

# ─────────────────────────────────────────────────────────────────────────────
# 📡 What the web page needs to draw its HUD and phone chips.
# ─────────────────────────────────────────────────────────────────────────────
VERB_CHIPS = ["look", "look at", "take", "give", "use", "open", "talk to", "inventory", "hint", "map"]

def ui_state(st):
    r = st["room"]
    objs = []
    hidden = {("mary", "key"): not done(st, "swampman") or holding(st, "key") or has(st, "door_open"),
              ("mary", "footprint"): not done(st, "swampman"),
              ("mary", "pen"): holding(st, "pen") or has(st, "pen_used"),
              ("chinese", "seal"): not done(st, "chinese") or holding(st, "seal") or has(st, "seal_used"),
              ("stove", "toast"): not done(st, "toaster") or holding(st, "toast") or has(st, "toast_used")}
    for key, aliases in ROOM_OBJECTS.get(r, {}).items():
        if not hidden.get((r, key)):
            objs.append(aliases[0])
    objs += ["octopus", "swampman"]
    if st.get("ended") == "escaped":
        image = "escape"
    elif st.get("ended") == "lawn":
        image = "lawn"
    else:
        image = r
    return {
        "room": r, "room_name": ROOM_NAME[r], "smoke": st["smoke"], "standing": standing(st), "total": TOTAL,
        "bloom": has(st, "bloom") or st.get("ended") == "escaped", "exits": [{"id": e, "name": ROOM_NAME[e]} for e in exits(st)],
        "objects": objs, "verbs": VERB_CHIPS, "inventory": list(st["inv"]), "translate_label": translate_label(st),
        "can_translate": bool(st["last_foreign"]), "ended": st.get("ended"), "image": image,
        "kind": st["kind"], "name": st["name"], "turns": st["turns"], "fails": st["fails"],
        "collapsed": [EXP_NAME[e] for e in st["collapsed"]],
        "still_standing": [n for k, n, _ in EXPERIMENTS if k not in st["collapsed"]],
    }
