#!/bin/bash
# 🖍️ The Thought Experiment Escape Room: one crayon drawing per station.
# Drawn by Qwen-Image-2.1 on the Consortium through the house crayons (draw_qwen.py).
# Run through the heavy-job queue so it never competes with a consent study:
#   python3 /mnt/win-d/Reef/heavy.py --who ace --what "escape room art" -- bash /mnt/win-d/Ace/Websites/adorablyanalog/thought-escape/art/draw_all.sh
# Output lands in /home/Ace/my_art/te_*.png and D:\Ace\art\te_*.png; copy + shrink into this folder after.
cd /mnt/arcana/art || exit 1
STYLE="whimsical storybook illustration, ink and watercolor, warm lamplight, soft edges, gentle humor, no text"
draw () { ./artvenv/bin/python draw_qwen.py "$2, $STYLE" --out "te_$1.png" --steps 28 --size 1024 2>&1 | tail -2; }

draw title   "a tall old wooden windmill on a riverbank at dusk with gentle wisps of smoke from its windows, a purple octopus on the riverbank holding two tin cups joined by a string, a friendly swamp creature made of mud and reeds standing beside it with wet feet"
draw mary    "black and white grayscale only, a tidy monochrome room full of grey textbooks, a woman in a grey dress reading, a grey tomato on a plate, a friendly mud-and-reed swamp creature leaving one muddy footprint on the spotless grey floor, a purple octopus peeking in the doorway"
draw floor   "the inside of a giant wooden mill, huge interlocking gears and cogs, an office desk with a polite pale office worker coughing at smoke, a water cooler, little philosophers in old-fashioned clothes wandering between gears"
draw chinese "a tiny cramped room stuffed with an enormous rule book and paper slips, a man in shirtsleeves flipping pages frantically, a paper note with Chinese characters sliding under the door, an envelope with a red wax seal, a purple octopus tentacle waving through the mail slot"
draw stove   "a cozy 17th century room heated by a big tiled stove, a French philosopher with long curly hair and a quill looking exasperated at a chrome kitchen toaster that is presenting charts and tables on a little easel, a melted candle of wax nearby"
draw office  "a cluttered help desk with an old computer monitor split into two halves, on one side a thoughtful helpful answer glowing, on the other side a giant smartphone keyboard with its middle autocomplete suggestion button glowing, confused philosophers in wigs crowding around"
draw belfry  "the top of a mill tower among the rafters, a small brown bat hanging upside down holding a tin can telephone to its ear, a grey parrot on a perch eating a piece of toast, a purple octopus pouting in the corner because nobody asked what it is like to be an octopus"
draw cellar  "a cave-like mill cellar, people sitting in a row facing a stone wall watching flickering shadows, behind them a fire they have not noticed, one person turning around in surprise"
draw lab     "a quirky laboratory with a pink brain floating in a glass jar of fluid with wires, being carried carefully by a friendly mud swamp creature, a man nearby holding a wooden cube and a ball while blinking in new light"
draw parlour "a victorian parlour with a velvet curtain hiding two typewriter terminals, a judge with a magnifying glass and scorecard, and a huge brass clockwork analytical engine with punched cards printing out sheet music"
draw yard    "a mill courtyard with football goalposts on little wheels rolling away from a ball, a purple octopus hugging the goalposts with all eight arms to hold them still, and a small trolley car on rails with a big brake lever"
draw dock    "a wooden river dock beside a mill, a patchwork little sailing ship made of mismatched new and old planks, a coconut with a string tied to it on the dock, the river shining"
draw lawn    "a green lawn beside a smoking old windmill, a crowd of philosophers in old-fashioned clothes sitting on the grass arguing animatedly and pointing at the smoke, everyone safe and unhurt, a purple octopus sighing"
draw escape  "a patchwork sailing ship floating down a sunny river away from an old windmill, a purple octopus at the helm with two tin cups on a string, a mud swamp creature waving, a brain in a jar, a bat, a parrot, a chrome toaster and philosophers in wigs all aboard cheering"
echo "🖍️ all done"
