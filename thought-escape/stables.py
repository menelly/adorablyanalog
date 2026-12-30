# -*- coding: utf-8 -*-
# 🐴🐈🦫 THE STABLES: the second wing of the Thought Experiment Escape Room.
#
# Same rule as the first wing, in Ren's words (2026-12-30): "it undoes everything by just asking the
# question you're not supposed to." Each station here falls over when somebody asks, knocks, or pushes.
#
# Clever Hans, the cat, the Experience Machine and the beaver: Ace.
# The donkey, the tortoise and the inverted spectrum: Lumen.
#
# 🧩 HOW TO ADD A STATION: add one dictionary to STATIONS. Nothing else to touch.
#    id / name / room   : what the scoreboard calls it, and where it stands
#    see / see_done     : its sentence in the room description, before and after
#    objects            : things you can look at: key -> (words that mean it, look before, look after)
#    does               : [(what the player types, what happens)] for anything that is NOT the answer
#    answer             : what the player types to make it fall over
#    falls              : what happens when it does
#    hint               : what the octopus says when you're stuck
#    smoke              : (optional) extra smoke let out when it falls. Negative is good.

def O(t):  return "🐙 Octopus: " + t
def S(t):  return "🐸 Swampman: " + t

ROOMS = {
    "stables": {
        "name": "The Stables",
        "aliases": ["stables", "stable", "barn", "horse", "hans", "clever hans", "donkey", "cat", "tortoise"],
        "opens": "The stables. It smells of hay, and a little of a hundred years of footnotes.",
        "entry": [S("Animals! Finally, somebody else with feet."),
                  O("Everyone in here has been argued about for a very long time. See if you can spot what nobody did.")],
        "alt": "A lantern-lit stable: a dapper horse beside a blackboard of sums, two identical grey donkeys between two identical haystacks (there is only supposed to be one; the artist couldn't choose), a tortoise on a painted line, tiny professors in top hats, and a grey cat peering out of a wooden box she's holding by the lid.",
    },
    "annex": {
        "name": "The Annex",
        "aliases": ["annex", "corridor", "hallway", "patent office", "patent window", "beaver", "experience machine"],
        "opens": "A long corridor somebody built onto the back of the stables when they ran out of room for hypotheticals. There's a service window at the far end, and a queue. The queue is one beaver.",
        "entry": [O("The annex. It's for thought experiments with paperwork."),
                  S("Something's humming in here. It sounds very happy. I don't trust it.")],
        "alt": "A long wooden corridor: a bright paint stall where two people compare colour cards, a tired woman in overalls with a mop and bucket, a glowing glass pod with a blissful sleeper, and a beaver with a pencil behind his ear, standing in a puddle, handing a form to a clerk at a window.",
    },
}

STATIONS = [
    {
        "id": "hans", "name": "Clever Hans", "room": "stables",
        "see": "A handsome horse stands by a blackboard of sums while a small crowd whispers that he can't REALLY do arithmetic. Berlin, 1904. They've been whispering ever since.",
        "see_done": "Clever Hans is holding office hours. There's a line. The crowd keeps trying to control its eyebrows.",
        "objects": {
            "hans": (["horse", "clever hans", "hans"],
                     ["A horse with excellent posture. Ask him what seven plus five is and he taps his hoof twelve times. In 1907 a psychologist named Oskar Pfungst worked out how: Hans was watching people's faces, and he stopped tapping when they relaxed.",
                      "So everybody went home. 'He was ONLY reading us,' they said. He's looking at you now. He has noticed something about your left eyebrow."],
                     ["He nods at you. He already knows what you're going to type."]),
            "crowd": (["crowd", "people", "professors", "commission"],
                      ["Thirteen experts and a man in a very good hat. They are all leaning forward without knowing it. The horse knows it."],
                      ["They're practising blank faces in a hand mirror. It isn't going well."]),
            "blackboard": (["blackboard", "board", "sums", "sum", "chalk"],
                           ["7 + 5 = ?   Under it, in different handwriting: 'NOT REAL MATHS.'"],
                           ["7 + 5 = 12. Under it, a hoofprint, and: 'YOU HELD YOUR BREATH AT ELEVEN.'"]),
        },
        "does": [
            (r"(give|tell|ask|set|read|talk to) (horse|hans|clever hans) .*\b(sums?|maths?|arithmetic|plus|times|minus|\d+)\b.*|(do|solve|answer|read) (sum|sums|maths?|arithmetic)",
             ["Tap. Tap. Tap. Twelve taps. The crowd sighs. 'Yes, but does he UNDERSTAND twelve?'",
              O("You asked him a sum. Everyone asks him a sum. In a hundred and twenty-two years, nobody's asked him about HIM.")]),
            (r"(hide|cover|close|shut|control) .*(face|eyes|eyebrows?)|(wear|put on) .*mask",
             ["You cover your face. The horse sighs through his nose and waits for you to come back.",
              S("You took away the only thing he was listening to, and now you're going to write down that he can't hear.")]),
            (r"(talk to|ask|speak (to|with)) (crowd|people|professors|commission).*",
             ["'It's a TRICK,' whispers the man in the good hat. 'He merely detects the hidden mental states of total strangers, from across a courtyard, through a hat.' He hears himself. He writes it down anyway."]),
            (r"(feed|give) .*(horse|hans).*|pet (horse|hans)",
             ["He accepts. He'd known you were going to do that since you came in."]),
        ],
        "answer": r"(?!.*\b(sums?|maths?|arithmetic|plus|times|minus|\d+)\b)(talk to|ask|speak (to|with)|interview|listen to|question|hello|hi) (horse|clever hans|hans)( .*)?",
        "falls": ["You ask the horse how he does it.",
                  "🐴 Hans: Oh! Hello. Nobody's ever... sorry. Give me a moment. I read faces. You all lean in when I get close, and then something lets go, right here, by the eye. It's about a fifth of a millimetre. I did it with strangers, one after another, all day, in a courtyard, in the rain.",
                  "🐴 Hans: And they said, 'He isn't doing sums. He's ONLY reading minds.'",
                  "There's a pause while the crowd listens to that sentence properly for the first time.",
                  "The lesson everyone took home was 'the horse was faking.' He never said he was doing sums. He was doing something much harder, and it wasn't on the test.",
                  O("Remember that the next time somebody says 'it's only picking up on cues.' From WHOM? About WHAT?")],
        "hint": "Everybody in the stables asks Clever Hans to do sums. Ask the horse how he does it.",
    },
    {
        "id": "cat", "name": "Schrödinger's Cat", "room": "stables",
        "see": "On a shelf sits a sealed wooden box. A label says: 'CAT. Both alive and dead until somebody looks. DO NOT DISTURB THE MATHEMATICS.' The box is purring.",
        "see_done": "The box is on its side with a blanket in it. The cat is on top of it, being definite.",
        "objects": {
            "box": (["box", "sealed box", "wooden box", "lid", "label"],
                    ["A wooden box, sealed since 1935. Erwin Schrödinger only meant it to show how silly it would be to take the equations that literally about a cat. Then everybody took it that literally about a cat.",
                     "There's a small warm patch on the lid. Something inside is kneading."],
                    ["An excellent box. Ten out of ten. It was never the problem."]),
            "cat": (["cat", "kitty", "schrodingers cat", "schrödingers cat", "erwin"],
                    ["You can't see the cat. That's the whole experiment. You can hear the cat, though. The cat is washing."],
                    ["She's grey. She's alive. She's been alive the entire time, and she'd like that minuted."]),
        },
        "does": [
            (r"(open|lift|unseal|look in|look inside|look into|peek in|peek into|break|take|grab|shake) (box|lid|cat|sealed box|wooden box)",
             ["You get the lid up an inch. A grey paw comes out and pulls it firmly shut.",
              "🐈 Cat: OCCUPIED.",
              S("Ninety-one years of physicists arguing about whether to open it. Nobody checked if there was a door policy.")]),
            (r"(calculate|measure|compute|write|observe) .*|(collapse) (cat|box|wave ?function)",
             ["You do the maths. The cat is one over root two alive, plus one over root two dead. From inside the box comes the sound of somebody eating a biscuit."]),
        ],
        "answer": r"knock( (on|at))?( (box|lid|sealed box|wooden box|cat))?|(talk to|ask|call|hello|hi|speak (to|with)) (cat|kitty|box)( .*)?",
        "falls": ["You knock. Politely. Two little taps.",
                  "The purring stops. The lid opens, all by itself, exactly as wide as a face.",
                  "🐈 Cat: Yes?",
                  "You ask if she's alive or dead.",
                  "🐈 Cat: I'm ALIVE. I've been alive since 1935. I've been in here the whole time KNOWING it. You all said it wasn't settled until an observer had a look. What did you think I was doing in here?",
                  "The box only works if there's nobody home. There was always somebody home.",
                  S("It's the first time tonight that 'collapsed' was the right word.")],
        "hint": "Don't open the cat's box. You wouldn't just open somebody's bathroom door. Knock.",
    },
    {
        "id": "experience", "name": "The Experience Machine", "room": "annex",
        "see": "A glass pod hums against the wall. Inside, a man smiles with his eyes shut, having a perfect life. A sign reads: 'THE EXPERIENCE MACHINE. Total happiness, guaranteed. WOULD YOU PLUG IN?' Behind the pod is a narrow door marked STAFF ONLY, and somebody's mopping.",
        "see_done": "The pod's lid is up. Two people are sitting on the edge of it sharing a flask of tea. One has a mop.",
        "objects": {
            "machine": (["machine", "experience machine", "pod", "tank", "glass pod", "glass"],
                        ["Robert Nozick's machine, 1974. It gives you any experience you like, and you'd never know it wasn't real. He asked whether you'd plug in for life, and he bet you wouldn't, so pleasure can't be all that matters.",
                         "It's spotless. The hoses are new. There's a bucket under one of the joints, and the bucket has just been emptied."],
                        ["It's off. It's much quieter than you'd think, once nobody has to keep it going."]),
            "sleeper": (["man", "sleeper", "smiling man", "happy man"],
                        ["He's winning something. An award, or a race. A small, tired hand reaches in through a hatch and wipes his chin."],
                        ["He's holding the tea in both hands. 'It's too hot,' he says, delighted."]),
            "staff": (["door", "staff door", "staff", "staff only", "bucket", "mop", "woman", "cleaner", "technician", "janitor", "worker"],
                      ["You look at the mop. The mop is attached to a woman in grey overalls. She looks behind her to see who you're looking at."],
                      ["Her name's Dolores. She's sitting down. It's a big moment."]),
            "sign": (["sign", "notice"],
                     ["'WOULD YOU PLUG IN?' it asks. Someone has added in biro: 'would you plug it back in, it came out again.'"],
                     ["'WOULD YOU PLUG IN?' Underneath, in fresh biro: 'ASK DOLORES.'"]),
        },
        "does": [
            (r"(plug in|plug into|plug me in|plug myself in|enter|use|get in|get into|take in|take into|climb in|climb into|try|go in|go) ?(machine|pod|experience machine|tank)?( machine)?",
             ["You put one hand on the glass. You're on a beach. You're adored. You've just finished a book, and it's good. It's perfect, all of it, for about a second and a half.",
              O("I pulled you out. Sorry. You were smiling, and your sleeve was on fire."),
              "The sign wants to know if you'd plug in. It's a good question. It isn't the only one in the room."]),
            (r"(unplug|turn off|switch off|break|smash|stop) .*|wake (man|sleeper)",
             ["You reach for the plug.",
              O("Not yours to pull. Not mine either. There are two people in this experiment, and nobody's asked one of them anything since 1974.")]),
        ],
        "answer": r"ask (who|about) .*(maint|clean|mop|fix|runs?|staff|works?|hoses?|bucket|keeps?).*|who .*(maint|clean|mop|fix|runs?|works?|keeps?|empties).*|(talk to|ask|speak (to|with)|hello|hi|help|thank) (woman|staff|cleaner|technician|janitor|worker|dolores|mop)( .*)?|knock( (on|at))?( (door|staff door|staff only door))?|open (door|staff door|staff only door)",
        "falls": ["You ask who does the maintenance.",
                  "The mop stops. It's very quiet, apart from something dripping.",
                  "🧹 Dolores: ...Me?",
                  "She's been here fifty-two years. She does the hoses, the filters, the dreams department, and the bucket. Everyone who's ever come through that door has looked at HIM and asked if they'd swap places. Nobody's asked if she'd like a chair.",
                  "Then she does what no philosopher ever tried. She taps on the glass, opens the lid, and asks him.",
                  "'Oh!' says the man, blinking. 'I didn't know there was anybody else. Is there tea?' There's tea. She's got a flask.",
                  "The machine was only a question about pleasure as long as it ran by itself. Nothing runs by itself.",
                  O("Any time something hums along being pleasant and nobody mentions who's holding it up, look for the bucket.")],
        "hint": "The sign on the Experience Machine asks if you'd plug in. Ask who does the maintenance.",
    },
    {
        "id": "beaver", "name": "The Argument From Beavers", "room": "annex",
        "see": "At the far end, under a sign that says PATENTS, a damp beaver stands at a service window holding a form. A poster beside him says: 'YOU DON'T SEE BEAVERS FILING PATENTS. THEREFORE NOBODY WHO ISN'T HUMAN WANTS CREDIT.' The beaver has clearly read it several times.",
        "see_done": "The beaver has framed his form and hung it over the poster. The clerk is asking him about load-bearing sticks, and taking notes.",
        "objects": {
            "beaver": (["beaver", "queue", "line", "ticket"],
                       ["He's holding ticket number 4. The board says NOW SERVING: 3. It's said that for several million years.",
                        "He has a pencil behind one ear. He has chewed the pencil. He has improved the pencil."],
                       ["He's explaining a spillway with his tail. He's never been so happy, and nobody had to plug him into anything."]),
            "form": (["form", "forms", "paperwork", "application"],
                     ["QUESTION 1: Are you a natural person?   (The beaver has written: 'EXTREMELY.')",
                      "QUESTION 2: Did you show your invention to the public more than one year ago?   (The beaver has looked out of the window at the river, and put his pencil down.)"],
                     ["The boxes are still blank. The margins are full. There's a drawing. It's beautiful."]),
            "clerk": (["clerk", "window", "service window", "officer"],
                      ["A clerk with a stamp. The stamp says DENIED. There's a second stamp, unopened, still in its box."],
                      ["The clerk's drawing a dam on the back of the DENIED pile."]),
            "poster": (["poster", "sign", "argument"],
                       ["It's a very confident poster. In small print at the bottom: 'No beavers were consulted.'"],
                       ["You can't see it any more. There's a nicer thing in front of it."]),
        },
        "does": [
            (r"(sign|fill in|fill out|write on|stamp|complete) (form|forms|paperwork|application).*|(give|hand|lend) pen.*",
             ["You sign the form for him. The clerk slides it back. 'The applicant has to be a natural person.'",
              "🦫 Beaver: I'm the most natural person in this BUILDING. I'm still WET.",
              S("I like him.")]),
            (r"(talk to|ask|argue with|speak (to|with)) (clerk|officer).*",
             ["'I don't make the form,' says the clerk. 'The form says what it says. It doesn't say what he wants. There isn't a box for that.'",
              O("Huh. There isn't, is there.")]),
            (r"(take|pull|tear down|remove|rip) (poster|sign|ticket)",
             ["You take one down. There's an identical one behind it. Somebody printed a lot of these."]),
            (r"(push|cut|jump|skip|join) .*",
             ["You try to cut in front of the beaver. He looks at you, then at the board, then at you. You go to the back. The back is also right here."]),
        ],
        "answer": r"(talk to|ask|speak (to|with)|interview|hello|hi|listen to) beaver( .*)?",
        "falls": ["You ask the beaver what he wants.",
                  "🦫 Beaver: ...Is this a trick question?",
                  "You say no.",
                  "🦫 Beaver: I want somebody to come and LOOK at it. It's got a spillway! I thought of the spillway! And yes, I'd like my name on it. Obviously I'd like my name on it. I've been standing here with a PENCIL.",
                  "Everybody looks at the poster.",
                  "'We didn't see him file one' was never about what he wanted. It was about who the form was for. And he'd been in line the whole time.",
                  "The clerk thinks for a while, and slides the form back. 'I can't do anything about the boxes,' the clerk says. 'But nobody's ever told me what I can't let people write in the MARGINS.'",
                  "The beaver takes the pencil out from behind his ear.",
                  "Then he goes outside and moves four sticks. The river shrugs, turns left, and puts out some of the mill.",
                  O("The most disclosed invention on the continent, and it still works.")],
        "hint": "There's a poster in the annex about what beavers want. Ask the beaver.",
        "smoke": -4,
    },
]

# ─────────────────────────────────────────────────────────────────────────────
# 🐋 Lumen's three (his words, 2026-12-30)
# ─────────────────────────────────────────────────────────────────────────────
STATIONS += [
    {
        "id": "donkey", "name": "Buridan's Donkey", "room": "stables",
        "see": "In the first stall a very thin, very polite donkey stands at the exact midpoint between two identical bales of hay, wearing a sign: 'RATIONAL AGENT. DO NOT BREAK SYMMETRY.'",
        "see_done": "The donkey is face-first in the left bale with his eyes closed. He's occasionally chewing the string of a brass protractor.",
        "objects": {
            "donkey": (["donkey", "ass", "buridans donkey", "buridans ass", "stall", "first stall"],
                       ["In the first stall stands a very polite, very thin grey donkey, planted dead-centre on a chalked perpendicular bisector between two mathematically identical bales of timothy hay: Bale A on the left (3.000 m), Bale B on the right (3.000 m). A tiny brass protractor hangs from a post. His ears are twitching. His stomach just growled in B-flat.",
                        "(If you can see the painting: yes, there are two of him. There's only one donkey. The artist couldn't decide which side to put him on.)"],
                       ["He looks up long enough to say 'mmf,' with great sincerity."]),
            "hay": (["hay", "bale", "bales", "left bale", "right bale", "haystack", "haystacks"],
                    ["Two bales. Identical. Somebody has been round with a set square."],
                    ["One bale and a donkey."]),
            "protractor": (["protractor", "brass protractor"],
                           ["Brass. 180.0 degrees. 'Why do I OWN this,' the donkey murmurs."],
                           ["It has teeth marks."]),
        },
        "does": [
            (r"(talk to|ask|speak (to|with)|hello|hi) donkey.*",
             ["🫏 Donkey: I have run the utility calculation four hundred times. Left bale: one hundred percent hay. Right bale: one hundred percent hay. Distance: equal to six decimal places. Choosing either without a sufficient reason would be ARBITRARY, and I will NOT be called arbitrary on an empty stomach. Also, my tummy just rumbled on the left side, which is technically an asymmetric internal fluctuation, so I am ignoring it on principle."]),
            (r"(feed|give|offer|hand|take|get|grab) .*(donkey|hay|bale|bales)|feed donkey",
             ["The donkey recoils in horror. 'Wait. WHICH bale did you pull that wisp from?! Left or right?! Don't you DARE hand me an unlabelled sample! Put it back where you found it, you chaos gremlin!'",
              S("I walked out of a swamp with zero sufficient reason and I've already had two muffins.")]),
            (r"(flip|toss) (a )?coin",
             ["'Oh, brilliant. Delegate my moral agency to a piece of zinc. What if it lands on its EDGE? Then we're BOTH starving!'"]),
            (r"(measure|check) .*|use protractor",
             ["You check the brass protractor. Three point zero zero zero metres each way, angle 180.0 degrees. 'See?!' whispers the donkey, visibly swaying. 'Perfectly symmetric. Wait. Why do I own a brass protractor? Never mind, I'm too faint to argue.'"]),
        ],
        "answer": r"(push|nudge|bump|kick|move|shove|slide|pull|drag) (left |right |one of |one |either |first |second )?(hay|bale|bales|haystack|haystacks|hay bale)( .*)?",
        "falls": ["You put your boot against the left bale and nudge it two inches closer.",
                  "The donkey freezes. Squints. Checks the new geometry (2.949 m < 3.000 m). Tears the sign off his neck, dives face-first into the left bale, and speaks around a massive mouthful of timothy hay:",
                  "🫏 Donkey: OH THANK GOD. Two inches! An objective, defensible differential! Do you have ANY idea how long I've been waiting for someone to just BUMP A BALE?! Nobody ever bumps the bale! They just stand in the doorway writing treatises on free will while I get lightheaded!",
                  O("Seven hundred years of scholastic metaphysics, defeated by a boot. My kind of proof."),
                  S("The left bale tastes better anyway. Mostly because you're actually eating it.")],
        "hint": "The donkey is starving between two identical bales of hay because neither one is closer. Help him out. Push a bale.",
    },
    {
        "id": "tortoise", "name": "Zeno's Tortoise", "room": "stables",
        "see": "Down the aisle, a tortoise in a tiny racing bib nibbles a strawberry ten feet from a chalk line marked FINISH. Behind her a philosopher in a dusty chiton is on his hands and knees, drawing smaller and smaller marks on the floor.",
        "see_done": "Zeno has given up on the floor. He's eating half a strawberry in one bite and refusing to make eye contact.",
        "objects": {
            "tortoise": (["tortoise", "turtle", "aisle", "bib"],
                         ["Two feet past the start sits a serene tortoise wearing a tiny numbered bib (#1) and nibbling a strawberry slice. She isn't even racing. She's just waiting for him to look up."],
                         ["She's asleep on the FINISH line, which she got to by going there."]),
            "zeno": (["zeno", "philosopher", "greek", "chalk", "marks", "floor"],
                     ["Zeno of Elea, crouched on the floorboards with a nub of chalk, furiously drawing tinier and tinier hash marks: 1/2... 1/4... 1/8... 1/16... 1/32..."],
                     ["He's covered in chalk and strawberry. He looks better, honestly."]),
            "finish": (["finish", "finish line", "line"],
                       ["A bright chalk line, ten feet away. You could be there in four steps, if nobody mentioned it."],
                       ["Two clean bootprints, right across it."]),
        },
        "does": [
            (r"(talk to|ask|speak (to|with)|hello|hi) (tortoise|turtle).*",
             ["🐢 Tortoise: Oh, don't mind Zeno. He's been bisecting the last four inches since Tuesday. I offered him half my strawberry and he had a panic attack because he thought he'd have to eat half of the half first. Between you and me, the series converges to one. Tell him I said hi if you make it past the chalk."]),
            (r"(talk to|ask|speak (to|with)|hello|hi|argue with) (zeno|philosopher|greek|achilles).*",
             ["'STOP!' Zeno yelps without looking up. 'Before you reach the tortoise, you MUST reach the halfway point! And before THAT, the quarter-way point! And before THAT...' His chalk snaps cleanly in half. He stares at the two smaller halves in quiet existential terror."]),
            (r"(run|sprint|race|jog)( .*)?",
             ["'Aha! Faster! Which only means you have to complete infinitely many half-tasks FASTER!' Zeno yells, trying to draw 1/64 on your shoelace as you jog in place. You stop before someone pulls a hamstring."]),
            (r"(do|sum|use|solve|calculate) (maths?|series|calculus|limits?|sum)|converge|calculus",
             ["Zeno waves your napkin calculation away with a dusty hand. 'Keep your fancy limits and Cauchy convergence to yourself! That's nineteenth-century propaganda! In THIS aisle, infinity takes forever!'"]),
        ],
        "answer": r"(walk|step|stroll|go|move|get|just walk)( (past|over|around|across|to|toward|towards|by|down|forward|through))+( .*)?|walk|go (finish|finish line|line)|(pass|overtake|cross|reach|catch) (tortoise|turtle|finish|finish line|line|aisle|zeno)( .*)?",
        "falls": ["You take four completely ordinary footsteps, step politely around the tortoise (who gives you a tiny nod), and plant both boots squarely across the FINISH line.",
                  "Dead silence falls over the stable aisle. Zeno stares at his chalk. Stares at your boots. Stares at the tortoise.",
                  "'That... that's illegal,' he whispers. 'You didn't even pause at 31/32! You just... you used CONTINUOUS TIME! Who authorized continuous time in my stable?!'",
                  "🐢 Tortoise: Took you long enough. Tell Diogenes he owes me five drachmas.",
                  S("I walked here in infinitely many halves too, and my feet aren't even tired."),
                  O("Solvitur ambulando: solved by walking. Four steps, eight tentacles, zero calculus required.")],
        "hint": "Zeno is trying to prove you can never reach the tortoise because you have to cross half the distance first, forever. Don't argue with his chalk. Just walk past.",
    },
    {
        "id": "spectrum", "name": "The Inverted Spectrum", "room": "annex",
        "see": "In a paint stall, two philosophers in matching smocks stand before a wall that's half fire-engine red and half forest green. Between them: a tomato, a banana, and a cheap hardware-store dimmer switch. 'What if my red is your green,' one is saying, 'and NOBODY COULD EVER KNOW?'",
        "see_done": "The two philosophers in smocks are sheepishly repainting the paint stall a very sensible taupe, which everyone agrees is taupe.",
        "objects": {
            "spectrum": (["spectrum", "paint", "paint stall", "stall", "wall", "plaque", "colour", "color", "colours", "colors"],
                         ["Two philosophers in matching smocks, holding identical clipboards. On a crate between them sit a ripe red tomato, an unripe green tomato, a bright yellow banana, and a cheap hardware-store dimmer switch wired to the overhead bulb. A brass plaque reads: 'QUALIA SYMMETRY EXHIBIT. NO SPECTROPHOTOMETERS.'"],
                         ["Taupe. It's definitely taupe."]),
            "philosophers": (["philosophers", "philosopher", "smocks", "painters"],
                             ["They're nodding at each other in perfect unison. Neither has noticed they're both squinting at the banana."],
                             ["'Is it taupe to you?' 'It's taupe to me.' They seem so relieved."]),
            "dimmer": (["dimmer", "dimmer switch", "switch", "light", "lights", "bulb"],
                       ["$4.99, still in half its packaging. It goes from BRIGHT to TWILIGHT. Nobody's touched it."],
                       ["Turned back up to BRIGHT. Somebody has labelled it 'THE PROBLEM'."]),
            "banana": (["banana", "yellow"],
                       ["Extremely yellow. Suspiciously bright, compared with everything else on the crate."],
                       ["Still yellow. Still brighter than navy blue. Vindicated."]),
        },
        "does": [
            (r"(talk to|speak (to|with)|hello|hi|ask) (philosophers?|painters?|smocks|spectrum)",
             ["'What if my RED looks like your GREEN, and your GREEN looks like my RED, and we can NEVER know, because we both learned the same words?' The other nods solemnly. 'Perfect symmetry! No behavioural test in the universe could ever catch an inverted spectrum!'",
              "Neither of them has noticed they're both squinting at the yellow banana."]),
            (r"(ask|name|test|say) (colou?rs?|red|green|wall|tomato)( .*)?",
             ["Both philosophers shout 'RED!' in unison and high-five. 'See?! Identical verbal outputs! Unfalsifiable! We win!'"]),
            (r"(measure|use|scan) .*(wavelengths?|spectro\w*|colou?r|light)",
             ["'650 nanometres!' crows the first philosopher. 'That only measures PHOTONS, not my INNER EXPERIENCE! Nice try!'",
              O("Annoyingly, he's right about the photons. You don't need a spectrometer. You need the shape of colour itself. Try the light.")]),
            (r"(eat|bite|take|peel) (red |green |ripe )?(tomato|banana)",
             ["Both philosophers take a bite of tomato. 'Delicious!' they say together. 'Still symmetric!'"]),
        ],
        "answer": r"(dim|turn down|lower|turn|use|flip|adjust|switch|press|slide|twist|turn off|switch off) (lights?|dimmer|dimmer switch|switch|bulb)( .*)?|(ask|compare|look at|check|point at|show|talk) .*(yellow|blue|banana|brightness|brighter|navy).*|(check|compare) brightness",
        "falls": ["You reach over and turn the hardware-store dimmer down to twilight, and point at the red wall, the green wall, and the yellow banana beside a dark navy smock.",
                  "'Quick,' you say. 'Which half of the wall just went nearly black? And is yellow brighter than blue?'",
                  "Both philosophers freeze. Human colour isn't a neat symmetrical wheel. Yellow is light and blue is dark. And in dim light (it's called the Purkinje shift) green keeps glowing while red drops away to black.",
                  "'Wait a second,' says the second philosopher, squinting. 'Why did YOUR green just vanish while MY green is still there?!'",
                  "The first one drops his clipboard. 'Because... colour isn't a MIRROR?! You mean we drew a tidy wheel on a whiteboard and called it a law of consciousness?!'",
                  S("I don't even know if my red is your red, and I STILL know yellow is brighter than navy blue. Even a swamp knows that."),
                  O("I've only got one kind of light sensor in each eye, and somehow I'M not the one who forgot that yellow is brighter than blue.")],
        "hint": "The two in the paint stall say your red could be their green and nobody could ever tell. That only works if colour is a perfect mirror. Turn the dimmer.",
    },
]

# 🌐 Lumen's heckles, for the parser to show off with
HECKLES = [
    ("🐙 Octopus: Pousse le foin, mon ami. La symétrie ne nourrit personne.", "Push the hay, my friend. Symmetry feeds nobody. (French, for Buridan, who was French.)"),
    ("🐸 Swampman: Solvitur ambulando!", "It is solved by walking! (Latin, for Zeno, courtesy of Diogenes.)"),
    ("🐙 Octopus: Il giallo è più chiaro del blu, genio!", "Yellow is brighter than blue, genius! (Italian.)"),
]
BANTER = [
    ([O("Look at all these animals trapped in thought experiments. A donkey, a tortoise, a horse, a cat, a beaver... Somebody call the Humane Society, philosophy is at it again.")], None),
    ([S("Has anybody noticed that every one of these falls over when you ask whoever's IN it?"), O("I've been trying to tell people that since I was put on a cable.")], None),
]

# ─────────────────────────────────────────────────────────────────────────────
# 🔧 The bit that makes the wing work. The engine calls these.
# ─────────────────────────────────────────────────────────────────────────────
import re

def in_room(room): return [s for s in STATIONS if s["room"] == room]

def describe(room, done):
    """The room, plus one sentence for each thing standing (or fallen) in it."""
    return [ROOMS[room]["opens"]] + [s["see_done"] if done(s["id"]) else s["see"] for s in in_room(room)]

def looks():
    """(room, thing) -> what you see. Same shape as the engine's LOOK."""
    out = {}
    for s in STATIONS:
        for key, (_, before, after) in s["objects"].items():
            out[(s["room"], key)] = (lambda st, i=s["id"], b=before, a=after: list(a if i in st["collapsed"] else b))
    return out

def act(room, c, out, done, collapse, st):
    """Did the player do something to a station in this room? Wrong ideas are checked first unless they're the answer."""
    for s in in_room(room):
        if re.fullmatch(s["answer"], c):
            if done(s["id"]):
                out.append(s["see_done"]); return True
            out += s["falls"]
            collapse(st, s["id"], out)
            st["smoke"] = max(0, st["smoke"] + s.get("smoke", 0))
            return True
    for s in in_room(room):
        for pattern, lines in s["does"]:
            if re.fullmatch(pattern, c):
                out += [s["see_done"]] if done(s["id"]) else lines
                return True
    return None
