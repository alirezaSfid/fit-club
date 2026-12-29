"""The dish library. Every dish in a moment is interchangeable; the app proposes a week and the clients swap freely.

STATUS
  "sample"  the v4 dishes re-filed by moment so the app can be designed. The grams are the v4 grams, so a free
            combination is NOT guaranteed to land inside the day band. The app shows a "sample menu" ribbon.
  "final"   the dietitian's library. tests/test_library.py then enforces: any one-dish-per-moment combination
            lands inside each client's day band and above the protein floor. build.py refuses to build otherwise.

A dish
  D(id, moment, name, rows, ...)
  id        stable, never reused: the phones store picks by id
  rows      (food, Alireza g, Ana g): meat and fish raw, grains dry, tins drained, eggs as n x 55 g
  budget    instead of rows, for a meal that is a budget: ((kcal, protein, fibre) Alireza, (...) Ana)
  fa        the name in Persian script (optional)
  icon      one emoji, shown on the plate
  about     one appetising line
  tip       one short cooking tip (Ana cooks; she does not need a full recipe on the page)
  tags      "skyr" (skyr is the main thing, at most one such dish a day), "social", "treat"
            red meat, fish and legumes are derived from the foods, never typed
  suits     "weekend" or "workday": the proposal follows it, the picker still offers the dish
  days      offered on these days only, e.g. ("Sunday",)
  cook      "sunday": a slow dish made in the Sunday cook-up; it is bought on Saturday whatever day it is eaten
  ahead     what to do the evening before
  family    links the dinner and lunch versions of one dish
  leftover  True on a lunch that is the second portion of last night's dinner of the same family (cook double)
  guide     the lines shown for a budget meal
"""

STATUS = "sample"

# id, label, time, weekend time
MOMENTS = [
    ("breakfast", "Breakfast", "07:30", "08:30"),
    ("lunch", "Lunch", "12:30", "12:30"),
    ("tea", "Tea", "16:30", "16:30"),
    ("dinner", "Dinner", "19:30", "19:30"),
    ("tv", "TV snack", "21:30", "21:30"),
]

DAYS = ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]   # the shopping week

# Foods that make a dish count towards a week counter.
FOOD_TAGS = {
    "red_meat": {"Lamsbout mager", "Runderpoulet mager", "Kogelbiefstuk"},
    "fish": {"Zalmfilet ASC"},
    "legumes": {"Rode linzen (dry)", "Linzen (tin, drained)", "Witte bonen (tin, drained)",
                "Kidneybonen (tin, drained)", "Kikkererwten (tin, drained)"},
}

# The week counters (decisions of 7 Nov and 18 Dec 2026). The app keeps count; the clients never do.
#   max_week / min_week  dishes per week          max_day  dishes per day
#   max_grams            raw grams per week, per client (Alireza, Ana)
#   show                 False = a rule the picker enforces without a counter on screen
COUNTERS = [
    dict(tag="red_meat", label="Red meat", max_week=3, max_grams=(300, 300), show=True),
    dict(tag="fish", label="Fish", min_week=1, show=True),
    dict(tag="legumes", label="Legumes", min_week=4, max_day=1, show=True),
    dict(tag="social", label="Social dinner", max_week=1, show=True),
    dict(tag="skyr", label="Skyr", max_day=1, show=False),
]

# Shopping trips: the moments each one covers, first to last, inside the Saturday-to-Friday week.
TRIPS = [
    dict(id="sat", day="Saturday", label="Saturday shop", first=("Saturday", "breakfast"), last=("Tuesday", "lunch"),
         covers="Saturday to Tuesday lunch, and the Sunday cook-up"),
    dict(id="tue", day="Tuesday", label="Tuesday shop", first=("Tuesday", "tea"), last=("Friday", "tv"),
         covers="Tuesday dinner to Friday"),
]

SOCIAL_DAY = "Saturday"     # where the proposal puts the social dinner; the clients move it when the party is elsewhere
LEFTOVER_LUNCHES = 2        # the proposal plans at most this many "cook double" lunches a week

DISHES = []


def D(id, moment, name, rows=None, **kw):
    DISHES.append(dict(id=id, moment=moment, name=name, rows=rows or [], **kw))


# ---------------------------------------------------------------- breakfast
D("spread", "breakfast", "Persian breakfast spread",
  [("Iraans/Turks brood", 50, 30), ("Feta", 30, 25), ("Ei", 110, 55), ("Hüttenkäse", 110, 90), ("Walnoten", 5, 5),
   ("Komkommer", 100, 100), ("Tomaat", 100, 100), ("Verse kruiden", 20, 20)],
  fa="صبحانه ایرانی", icon="🫓", about="Warm bread, feta, eggs, walnuts, herbs and tea.", suits="weekend",
  tip="Warm the bread from frozen, 3 minutes in the air fryer.")
D("omelet", "breakfast", "Ana's omelet with Iranian bread",
  [("Ei", 165, 110), ("Roomboter", 5, 4), ("Iraans/Turks brood", 70, 45), ("Feta", 20, 15),
   ("Tomaat", 100, 100), ("Komkommer", 100, 50), ("Verse kruiden", 20, 20)],
  fa="املت آنا", icon="🍳", about="In butter, covered, on low heat. Feta and herbs on top.", suits="weekend")
D("skyrbowl", "breakfast", "Skyr bowl with berries",
  [("Skyr 0%", 330, 210), ("Havermout", 45, 25), ("Bosvruchten (diepvries)", 125, 100), ("Walnoten", 10, 6), ("Chiazaad", 10, 5)],
  icon="🫐", about="Skyr, oats, warm berries, walnuts.", suits="workday", tags=["skyr"])
D("oats", "breakfast", "Overnight oats",
  [("Havermout", 55, 35), ("Whey (ON Gold Standard)", 30, 18), ("Halfvolle melk", 150, 100),
   ("Bosvruchten (diepvries)", 125, 100), ("Chiazaad", 10, 5)],
  icon="🥣", about="A jar from the fridge. Packs for an office day.", suits="workday",
  ahead="mix the oats jars for breakfast")

# ---------------------------------------------------------------- lunch
D("pasta", "lunch", "Creamy chicken and mushroom pasta",
  [("Volkoren pasta (dry)", 65, 35), ("Kipfilet", 130, 80), ("Champignons", 150, 100), ("Ui", 40, 40),
   ("Halfvolle melk", 150, 100), ("Maizena", 7, 5), ("Parmezaan", 15, 8), ("Skyr 0%", 80, 40), ("Olijfolie", 3, 2),
   ("Spinazie (diepvries)", 50, 50), ("Sla", 150, 150)],
  icon="🍝", about="A sauce that really thickens, with parmesan and nutmeg.",
  tip="Brown the mushrooms in a dry pan first. Parmesan and skyr go in off the heat.")
D("jujeh", "lunch", "Jujeh kabab with quinoa",
  [("Kipdijfilet", 200, 120), ("Quinoa (dry)", 50, 30), ("Ui", 50, 40), ("Skyr 0%", 130, 80), ("Olijfolie", 4, 3),
   ("Komkommer", 80, 80), ("Sla", 150, 150), ("Tomaat", 100, 100)],
  fa="جوجه‌کباب", icon="🍗", about="Saffron and lemon chicken thighs, mast-o-khiar on the side.",
  ahead="marinate the jujeh (thighs, half the skyr, onion, saffron, lemon)",
  tip="Air fryer, 15 minutes at 200 °C, turned once.")
D("zereshk-lunch", "lunch", "Zereshk polo ba morgh",
  [("Kipfilet", 200, 115), ("Zilvervliesrijst (dry)", 60, 30), ("Berberis (zereshk)", 8, 5), ("Ui", 60, 40),
   ("Tomatenpuree", 15, 10), ("Olijfolie", 7, 4), ("Sla", 150, 150), ("Skyr 0%", 100, 60), ("Komkommer", 80, 80)],
  fa="زرشک‌پلو با مرغ", icon="🍚", about="The second portion of last night's pot: saffron chicken, barberries, rice.", family="zereshk", leftover=True)
D("pizza-lunch", "lunch", "Homemade pizza",
  [("Zelfrijzend bakmeel", 80, 50), ("Skyr 0%", 90, 55), ("Tomatenpuree", 25, 15), ("Mozzarella light", 75, 50),
   ("Kipfilet", 120, 70), ("Paprika", 100, 70), ("Ui", 30, 20), ("Olijfolie", 3, 2), ("Sla", 100, 100)],
  icon="🍕", about="A thin yoghurt-dough base, mozzarella, chicken, peppers.", family="pizza",
  tip="Roll the dough thin and bake at 220 °C for about 12 minutes. Rocket on top after baking.")

# ---------------------------------------------------------------- tea
D("dates", "tea", "Dates, walnuts and dark chocolate",
  [("Dadels", 30, 20), ("Walnoten", 12, 8), ("Pure chocolade 70%+", 10, 6)],
  icon="🌰", about="With tea.")
D("applepb", "tea", "Apple, peanut butter and dark chocolate",
  [("Appel", 180, 150), ("Pindakaas 100%", 20, 12), ("Pure chocolade 70%+", 10, 6)],
  icon="🍎", about="With tea.")
D("dessert", "tea", "Weekend dessert",
  budget=((250, 5, 1), (180, 4, 1)), icon="🍰", about="Ana's baking or bastani.", days=("Sunday",), tags=["treat"],
  guide=["One portion, with tea.", "Ana's baking or bastani: whichever you look forward to most."])

# ---------------------------------------------------------------- dinner
D("social", "dinner", "Social dinner",
  budget=((900, 40, 6), (550, 28, 4)), icon="🥂", about="Out, with friends, or a takeaway.", tags=["social"],
  guide=["One plate, with meat or fish on it.",
         "Then one dessert, or drinks. Drinks are every other week: Alireza 2, Ana 1.",
         "Vegetables and protein first.",
         "Breakfast and lunch were eaten as usual. Tomorrow is a normal day."])
D("chelo", "dinner", "Chelo goosht",
  [("Lamsbout mager", 150, 90), ("Zilvervliesrijst (dry)", 60, 30), ("Ui", 60, 40), ("Tomaat", 150, 120),
   ("Tomatenpuree", 15, 10), ("Olijfolie", 6, 4), ("Komkommer", 100, 100), ("Sla", 100, 100)],
  fa="چلو گوشت", icon="🍖", about="Slow-cooked lamb on saffron rice.", cook="sunday",
  tip="Low heat, 1.5 to 2 hours. Halved tomatoes go in for the last 15 minutes.")
D("zereshk", "dinner", "Zereshk polo ba morgh",
  [("Kipfilet", 200, 115), ("Zilvervliesrijst (dry)", 60, 35), ("Berberis (zereshk)", 8, 5), ("Ui", 60, 40),
   ("Tomatenpuree", 15, 10), ("Olijfolie", 7, 4), ("Sla", 150, 150), ("Skyr 0%", 100, 60), ("Komkommer", 80, 80)],
  fa="زرشک‌پلو با مرغ", icon="🍚", about="Saffron chicken, barberries, rice, mast-o-khiar.", family="zereshk",
  tip="Warm the barberries for one minute only, with a few drops of saffron water.")
D("mahi", "dinner", "Sabzi polo ba mahi",
  [("Zalmfilet ASC", 150, 100), ("Zilvervliesrijst (dry)", 55, 35), ("Verse kruiden", 60, 50), ("Olijfolie", 3, 2),
   ("Sla", 150, 150), ("Tomaat", 100, 100)],
  fa="سبزی‌پلو با ماهی", icon="🐟", about="Herb rice with salmon and lemon.",
  tip="Salmon with turmeric, lemon and garlic: 8 minutes in the air fryer at 200 °C.")
D("ghormeh", "dinner", "Ghormeh sabzi",
  [("Runderpoulet mager", 140, 85), ("Kidneybonen (tin, drained)", 150, 100), ("Sabzi (ghormeh-kruiden)", 150, 120),
   ("Ui", 50, 40), ("Olijfolie", 6, 5), ("Zilvervliesrijst (dry)", 45, 20), ("Sla", 150, 150)],
  fa="قورمه‌سبزی", icon="🍲", about="The herb stew, with beef and kidney beans.", cook="sunday",
  tip="Fry the herbs for 15 minutes until dark green. That is where the flavour comes from.")
D("pizza", "dinner", "Homemade pizza",
  [("Zelfrijzend bakmeel", 90, 55), ("Skyr 0%", 100, 60), ("Tomatenpuree", 25, 15), ("Mozzarella light", 75, 50),
   ("Kipfilet", 100, 60), ("Paprika", 100, 70), ("Ui", 30, 20), ("Olijfolie", 3, 2), ("Sla", 150, 150)],
  icon="🍕", about="A thin yoghurt-dough base, mozzarella, chicken, peppers.", family="pizza",
  tip="Roll the dough thin and bake at 220 °C for about 12 minutes. Rocket on top after baking.")
D("steak", "dinner", "Steak night",
  [("Kogelbiefstuk", 200, 110), ("Aardappel", 220, 120), ("Olijfolie", 6, 4), ("Broccoli", 250, 200),
   ("Sla", 150, 150), ("Tomaat", 100, 100)],
  icon="🥩", about="Steak, air-fryer potatoes, broccoli.",
  tip="A very hot pan, 2 minutes a side, then rest for 5.")
D("ash", "dinner", "Ash",
  [("Gort (dry)", 40, 25), ("Rode linzen (dry)", 40, 25), ("Witte bonen (tin, drained)", 160, 105), ("Verse kruiden", 80, 60),
   ("Spinazie (diepvries)", 70, 60), ("Ui", 60, 40), ("Olijfolie", 7, 4), ("Skyr 0%", 170, 110)],
  fa="آش", icon="🍜", about="Thick herb, barley and bean soup, with mint and fried onion.", cook="sunday",
  tip="Skyr goes on top in place of kashk.")
D("mercimek", "dinner", "Red lentil soup",
  [("Rode linzen (dry)", 70, 45), ("Ui", 50, 40), ("Wortel", 80, 60), ("Olijfolie", 6, 4), ("Tomatenpuree", 15, 10),
   ("Skyr 0%", 200, 130), ("Iraans/Turks brood", 30, 15)],
  icon="🥘", about="Mercimek: blended, with lemon, chili flakes and mint yoghurt.")
D("adasi", "dinner", "Adasi",
  [("Linzen (tin, drained)", 320, 210), ("Ui", 50, 40), ("Olijfolie", 6, 4), ("Skyr 0%", 200, 120), ("Komkommer", 150, 150)],
  fa="عدسی", icon="🫘", about="Lentils with cumin and lemon. Fifteen minutes from the tin.",
  tip="Mash a third of it. Finish with lemon or golpar.")
D("chickpea", "dinner", "Chickpea bowl with chicken",
  [("Kipfilet", 150, 90), ("Kikkererwten (tin, drained)", 160, 105), ("Spinazie", 165, 135), ("Tomaat", 150, 120),
   ("Komkommer", 100, 100), ("Skyr 0%", 60, 40), ("Tahin", 10, 5), ("Olijfolie", 5, 3)],
  icon="🥗", about="Warm chickpeas and spinach, spiced chicken, tahini-yoghurt dressing.")

# ---------------------------------------------------------------- TV snack
D("saffron", "tv", "Frozen saffron skyr",
  [("Skyr 0%", 250, 150), ("Honing", 10, 6), ("Pistache", 5, 3)],
  icon="🍨", about="Bastani-style, with rose water and pistachio.", tags=["skyr"],
  tip="Into the freezer about 2 hours before. Stir once.")
D("popcorn", "tv", "Popcorn",
  [("Popcornmais", 40, 30), ("Olijfolie", 4, 3)],
  icon="🍿", about="From the pan, with salt or cinnamon.")
D("fruit", "tv", "Orange and pomegranate",
  [("Sinaasappel", 150, 120), ("Granaatappelpitjes", 100, 80)],
  icon="🍊", about="A fruit bowl with tea.")
