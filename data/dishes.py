"""The dish library (diet plan v5, 29 Dec 2026). Every dish in a moment is interchangeable; the app proposes a week and
the clients swap freely.

How the day stays in the band with free choice: every dish of a moment has the same size.
                 breakfast   lunch   tea   dinner   TV snack
  Alireza kcal      495       640    180     640      240       day 2,174 to 2,220 (band 2,130 to 2,250)
  Ana kcal          320       400    125     400      167       day 1,390 to 1,434 (band 1,370 to 1,480)
Protein is carried by breakfast and lunch (Alireza at least 39 g and 70 g, Ana 25 g and 41 g), so dinner and the two treats
are free to be what they like best. Lunch and dinner are the same size, so a leftover lunch is last night's exact portion.
Red meat differs per dish (100 to 150 g raw for Alireza): the 300 g a week decides whether two or three fit.
Nothing depends on a Sunday cook-up, so no dish uses cook="sunday".
The social dinner is a budget for dinner and the TV snack together: on that day no TV snack is planned.
The Sunday dessert (a budget on the TV snack) is 10 kcal above the largest TV snack, so the day still lands in the band.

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
            (a dinner with fresh fish is "weekend": the fish shop is a Saturday stop)
  days      offered on these days only, e.g. ("Sunday",)
  cook      "sunday": a slow dish made in the Sunday cook-up; it is bought on Saturday whatever day it is eaten
  ahead     what to do the evening before
  family    links the dinner and lunch versions of one dish
  leftover  True on a lunch that is the second portion of last night's dinner of the same family (cook double)
  goes_with the id of another dish: this one fills its own moment on the day that dish is on the menu, and only
            then. It cannot be picked. (The social dinner is dinner and the TV snack in one.)
  guide     the lines shown for a budget meal
"""

STATUS = "final"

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
    "red_meat": {"Lamsbout mager", "Runderpoulet mager", "Kogelbiefstuk", "Rundergehakt mager"},
    "fish": {"Zalm, zeebaars of dorade", "Witvis (kabeljauw, heek, schelvis)", "Tonijn in water (tin, drained)"},
    "legumes": {"Rode linzen (dry)", "Gele spliterwten (dry)", "Kidneybonen (tin, drained)", "Kikkererwten (tin, drained)"},
    "skyr": {"Skyr 0%"},
}

# The week counters (decisions of 7 Nov, 18 Dec and 29 Dec 2026). The app keeps count; the clients never do.
#   max_week / min_week  dishes per week          max_day  dishes per day
#   max_grams            raw grams per week, per client (Alireza, Ana)
#   show                 False = a rule the picker enforces without a counter on screen
#   plan_dinners         the proposal plans at most this many dinners with the tag, so the favourites keep their
#                        evenings; the rest of the week's minimum comes from the other moments (the legume TV snacks)
#   plan_max             the proposal plans at most this many dishes with the tag in a week (the picker does not mind)
COUNTERS = [
    dict(tag="red_meat", label="Red meat", max_week=3, max_grams=(300, 300), show=True),
    dict(tag="fish", label="Fish", min_week=1, plan_max=2, show=True),
    dict(tag="legumes", label="Legumes", min_week=4, max_day=1, plan_dinners=2, show=True),
    dict(tag="social", label="Social dinner", max_week=1, show=True),
    dict(tag="skyr", label="Skyr", max_day=1, show=False),
]

# Shopping trips: the moments each one covers, first to last, inside the Saturday-to-Friday week.
TRIPS = [
    dict(id="sat", day="Saturday", label="Saturday shop", first=("Saturday", "breakfast"), last=("Tuesday", "lunch"),
         covers="Saturday to Tuesday lunch"),
    dict(id="tue", day="Tuesday", label="Tuesday shop", first=("Tuesday", "tea"), last=("Friday", "tv"),
         covers="Tuesday dinner to Friday"),
]

SOCIAL_DAY = "Saturday"     # where the proposal puts the social dinner; the clients move it when the party is elsewhere
LEFTOVER_LUNCHES = 3        # the proposal plans at most this many "cook double" lunches a week

# The day the menu starts. Before it the app shows nothing to follow or tick: only the first week to look at and
# the first shopping list. None when the menu simply runs.
START = "2027-01-04"

# A week that was planned by hand: for that Saturday's week the app proposes exactly this instead of its own week.
# Seven days, Saturday to Friday; the five moments in order. Swapping stays free. Remove a week when it is over.
# A day before START is None. The weekly rules are counted over the days that are left, so those must meet them.
PLANNED = {
    "2027-01-02": [     # the first week of the menu: it starts on Monday
        None,
        None,
        ("cottage-toast", "salad-nicoise", "applepb", "steak", "chickpeas"),
        ("pb-banana", "soup-jo", "dates", "zereshk", "hummus-dip"),
        ("spread", "zereshk-lunch", "ardeh", "tacos", "chips"),
        ("smoothie", "salad-chicken", "fruit-pistachio", "fesenjan", "chickpeas"),
        ("cottage-toast", "tuna-toast", "chocolate", "pizza", "icecream"),
    ],
}

DISHES = []


def D(id, moment, name, rows=None, **kw):
    DISHES.append(dict(id=id, moment=moment, name=name, rows=rows or [], **kw))


# ---------------------------------------------------------------- breakfast   Alireza ~495 kcal, Ana ~320
D("spread", "breakfast", "Bread, feta, walnuts and herbs",
  [("Volkorenbrood", 45, 25), ("Feta", 20, 15), ("Ei", 110, 55), ("Hüttenkäse", 120, 90), ("Walnoten", 6, 4),
   ("Komkommer", 100, 100), ("Tomaat", 100, 100), ("Verse kruiden", 20, 20)],
  fa="نان و پنیر و گردو", icon="🫓", about="The Persian breakfast plate, with boiled eggs and tea.", suits="weekend",
  ahead="boil the eggs for breakfast (8 minutes)",
  tip="Sangak from the freezer instead of the loaf: same grams, 3 minutes in the air fryer. With eggs boiled the evening before it is a workday breakfast too.")
D("omelet", "breakfast", "Ana's omelet with Iranian bread",
  [("Ei", 165, 110), ("Roomboter", 5, 3), ("Sangak of barbari", 33, 20), ("Hüttenkäse", 120, 70), ("Tomaat", 100, 100), ("Komkommer", 50, 50), ("Verse kruiden", 20, 20)],
  fa="املت آنا", icon="🍳", about="In butter, covered, on low heat. Cottage cheese, herbs and tomato beside it.", suits="weekend")
D("cottage-toast", "breakfast", "Toast with cottage cheese, tomato and egg",
  [("Volkorenbrood", 75, 52), ("Hüttenkäse", 130, 100), ("Ei", 110, 55), ("Tomaat", 100, 100), ("Komkommer", 100, 50), ("Olijfolie", 2, 1)],
  icon="🍅", about="Five minutes, with black pepper and a little olive oil.", suits="workday",
  ahead="boil the eggs for breakfast (8 minutes)")
D("pb-banana", "breakfast", "Peanut butter and banana toast",
  [("Volkorenbrood", 55, 38), ("Pindakaas 100%", 20, 12), ("Banaan", 100, 70), ("Skyr 0%", 250, 160)],
  icon="🍌", about="With a small bowl of skyr and cinnamon.", suits="workday")
D("smoothie", "breakfast", "Banana and berry smoothie",
  [("Skyr 0%", 250, 170), ("Halfvolle melk", 250, 150), ("Banaan", 120, 80), ("Bosvruchten (diepvries)", 150, 100),
   ("Pindakaas 100%", 8, 5)],
  icon="🥤", about="One minute in the blender. Goes in a bottle on an office day.", suits="workday")
D("skyrbowl", "breakfast", "Skyr bowl with berries",
  [("Skyr 0%", 330, 210), ("Havermout", 35, 22), ("Bosvruchten (diepvries)", 125, 100), ("Walnoten", 10, 6), ("Chiazaad", 8, 5)],
  icon="🫐", about="Skyr, oats, warm berries, walnuts. Packs in a jar.", suits="workday")

# ---------------------------------------------------------------- lunch   Alireza ~640 kcal, Ana ~400
D("salad-chicken", "lunch", "Big chicken salad",
  [("Kipfilet", 230, 130), ("Sla", 200, 200), ("Tomaat", 150, 100), ("Komkommer", 100, 100), ("Volkorenbrood", 60, 35), ("Parmezaan", 15, 10), ("Griekse yoghurt 5%", 40, 30), ("Olijfolie", 9, 5)],
  icon="🥗", about="Warm chicken, crisp croutons, parmesan and a lemon-garlic dressing.",
  tip="Dressing: the yoghurt, the oil, lemon, garlic, mustard and half the parmesan, whisked.")
D("salad-nicoise", "lunch", "Big salad with egg and tuna",
  [("Tonijn in water (tin, drained)", 205, 131), ("Ei", 165, 55), ("Aardappel", 100, 100), ("Sperziebonen", 150, 100), ("Sla", 150, 150), ("Tomaat", 100, 100), ("Olijfolie", 4, 4)],
  icon="🥚", about="Niçoise: soft eggs, tuna, warm potatoes and green beans.",
  tip="Dress the potatoes while they are warm: oil, lemon, mustard, capers if you have them.")
D("soup-jo", "lunch", "Soup-e jo with bread",
  [("Kipfilet", 220, 125), ("Gort (dry)", 35, 20), ("Wortel", 100, 80), ("Ui", 50, 40), ("Champignons", 100, 80),
   ("Halfvolle melk", 150, 100), ("Olijfolie", 3, 3), ("Volkorenbrood", 40, 25)],
  fa="سوپ جو", icon="🍲", about="The creamy barley and chicken soup, with lemon and parsley.",
  tip="Pressure cooker: barley and chicken together, 20 minutes. Milk goes in at the end.")
D("soup-tomato", "lunch", "Tomato soup with a cheese toastie",
  [("Passata", 290, 210), ("Paprika", 100, 80), ("Ui", 50, 40), ("Wortel", 60, 50), ("Kipfilet", 200, 110), ("Volkorenbrood", 60, 35), ("Mozzarella light", 40, 25), ("Olijfolie", 6, 3)],
  icon="🍅", about="Roasted pepper and tomato soup with shredded chicken, and bread with melted mozzarella.",
  tip="Roast the pepper and onion in the air fryer first; it makes the soup.")
D("tuna-toast", "lunch", "Tuna and egg on toast",
  [("Tonijn in water (tin, drained)", 205, 131), ("Ei", 55, 55), ("Volkorenbrood", 90, 48), ("Griekse yoghurt 5%", 50, 30), ("Komkommer", 150, 150), ("Tomaat", 150, 150), ("Olijfolie", 7, 1)],
  icon="🐟", about="Tuna with yoghurt, lemon and herbs on warm toast. Nothing to cook but an egg.",
  ahead="boil the eggs for lunch (8 minutes)")
D("nocook", "lunch", "No-cook plate",
  [("Ei", 110, 55), ("Hüttenkäse", 200, 100), ("Skyr 0%", 230, 150), ("Volkorenbrood", 50, 40), ("Tomaat", 250, 250)],
  icon="🧺", about="Boiled eggs, cottage cheese, bread, tomatoes and a bowl of skyr. For a day when nobody cooks.")
D("sandwich", "lunch", "Chicken sandwich, Tehran style",
  [("Kipfilet", 220, 125), ("Volkorenbrood", 100, 65), ("Griekse yoghurt 5%", 50, 30), ("Tomaat", 150, 100), ("Sla", 100, 100), ("Komkommer", 100, 100), ("Olijfolie", 7, 4)],
  fa="ساندویچ مرغ", icon="🥪", about="Shredded chicken, pickles, tomato and a yoghurt-mustard sauce in toasted bread.")
D("zereshk-lunch", "lunch", "Zereshk polo ba morgh",
  [("Kipfilet", 220, 120), ("Basmati volkoren (dry)", 54, 32), ("Berberis (zereshk)", 8, 5), ("Ui", 60, 40), ("Tomatenpuree", 15, 10), ("Olijfolie", 5, 3), ("Griekse yoghurt 5%", 70, 50), ("Komkommer", 100, 100), ("Sla", 100, 100), ("Tomaat", 100, 100)],
  fa="زرشک‌پلو با مرغ", icon="🍚", about="The second portion of last night's pot.", family="zereshk", leftover=True)
D("pasta-lunch", "lunch", "Creamy chicken and mushroom pasta",
  [("Volkoren pasta (dry)", 50, 35), ("Kipfilet", 170, 90), ("Champignons", 150, 100), ("Ui", 40, 30), ("Halfvolle melk", 120, 80), ("Maizena", 6, 4), ("Parmezaan", 12, 8), ("Hüttenkäse", 60, 30), ("Olijfolie", 3, 2), ("Spinazie", 85, 65)],
  icon="🍝", about="The second portion of last night's pan.", family="pasta", leftover=True)
D("loobia-lunch", "lunch", "Loobia polo with chicken",
  [("Kipfilet", 225, 120), ("Basmati volkoren (dry)", 50, 30), ("Sperziebonen", 200, 150), ("Ui", 50, 40), ("Tomatenpuree", 20, 15), ("Olijfolie", 5, 3), ("Griekse yoghurt 5%", 50, 30), ("Komkommer", 100, 100), ("Tomaat", 100, 100)],
  fa="لوبیاپلو", icon="🍛", about="The second portion of last night's pot.", family="loobia", leftover=True)

# ---------------------------------------------------------------- tea   Alireza ~180 kcal, Ana ~125
D("dates", "tea", "Dates and walnuts",
  [("Dadels", 30, 20), ("Walnoten", 14, 10)],
  icon="🌰", about="With tea.")
D("applepb", "tea", "Apple and peanut butter",
  [("Appel", 180, 130), ("Pindakaas 100%", 14, 9)],
  icon="🍎", about="With tea.")
D("chocolate", "tea", "Dark chocolate and orange",
  [("Pure chocolade 70%+", 25, 17), ("Sinaasappel", 80, 60)],
  icon="🍫", about="The best bar you can find, slowly, with tea.")
D("ardeh", "tea", "Tahini and honey on warm bread",
  [("Volkorenbrood", 30, 20), ("Tahin", 12, 8), ("Honing", 12, 9)],
  fa="ارده و عسل", icon="🍯", about="Ardeh-shireh, the quick way.")
D("yoghurt-honey", "tea", "Yoghurt, honey and walnuts",
  [("Griekse yoghurt 5%", 120, 80), ("Honing", 10, 8), ("Walnoten", 5, 4)],
  icon="🥛", about="Thick yoghurt with a spoon of honey.")
D("fruit-pistachio", "tea", "Pomegranate, orange and pistachios",
  [("Granaatappelpitjes", 100, 70), ("Sinaasappel", 100, 70), ("Pistache", 9, 6)],
  icon="🍊", about="A small bowl with tea.")

# ---------------------------------------------------------------- dinner   Alireza ~640 kcal, Ana ~400
D("social", "dinner", "Social dinner",
  budget=((900, 40, 6), (550, 28, 4)), icon="🥂", about="Out, with friends, or a takeaway.", tags=["social"],
  guide=["One plate, with meat or fish on it.",
         "Then one dessert, or drinks. Drinks are every other week: Alireza 2, Ana 1.",
         "Vegetables and protein first.",
         "It is dinner and the TV snack in one: nothing after it.",
         "Breakfast and lunch were eaten as usual. Tomorrow is a normal day."])
D("zereshk", "dinner", "Zereshk polo ba morgh",
  [("Kipfilet", 220, 120), ("Basmati volkoren (dry)", 54, 32), ("Berberis (zereshk)", 8, 5), ("Ui", 60, 40), ("Tomatenpuree", 15, 10), ("Olijfolie", 5, 3), ("Griekse yoghurt 5%", 70, 50), ("Komkommer", 100, 100), ("Sla", 100, 100), ("Tomaat", 100, 100)],
  fa="زرشک‌پلو با مرغ", icon="🍚", about="Saffron chicken, barberries, rice, mast-o-khiar.", family="zereshk",
  tip="Warm the barberries for one minute only, with a few drops of saffron water.")
D("fesenjan", "dinner", "Fesenjan",
  [("Kipfilet", 180, 100), ("Walnoten", 33, 20), ("Granaatappelmelasse", 18, 12), ("Ui", 50, 40), ("Basmati volkoren (dry)", 35, 20), ("Sla", 150, 150), ("Komkommer", 100, 100)],
  fa="فسنجان", icon="🌰", about="Chicken in a dark walnut and pomegranate sauce, on saffron rice.",
  tip="Toast the walnuts, grind them fine and simmer them alone for 30 minutes, until their oil rises. Then the chicken.")
D("ghormeh", "dinner", "Ghormeh sabzi",
  [("Runderpoulet mager", 100, 60), ("Kidneybonen (tin, drained)", 150, 100), ("Sabzi (diepvries)", 150, 120), ("Ui", 40, 30), ("Olijfolie", 5, 3), ("Basmati volkoren (dry)", 45, 25), ("Griekse yoghurt 5%", 100, 60), ("Komkommer", 80, 80)],
  fa="قورمه‌سبزی", icon="🍲", about="The herb stew, with beef, kidney beans and dried lime.",
  tip="Fry the herbs until dark green; that is the flavour. Pressure cooker: 35 minutes.")
D("chelo", "dinner", "Chelo goosht",
  [("Lamsbout mager", 140, 85), ("Basmati volkoren (dry)", 50, 28), ("Ui", 60, 40), ("Tomaat", 150, 120), ("Tomatenpuree", 15, 10), ("Olijfolie", 3, 2), ("Griekse yoghurt 5%", 140, 80), ("Komkommer", 100, 100), ("Sla", 100, 100)],
  fa="چلو گوشت", icon="🍖", about="Slow-cooked lamb on saffron rice, with mast-o-khiar.",
  tip="Low heat for 1.5 to 2 hours, or 40 minutes in the pressure cooker.")
D("gheymeh", "dinner", "Khoresht gheymeh",
  [("Runderpoulet mager", 100, 60), ("Gele spliterwten (dry)", 40, 24), ("Aardappel", 70, 50), ("Ui", 50, 40), ("Tomatenpuree", 20, 15), ("Olijfolie", 4, 2), ("Basmati volkoren (dry)", 33, 20), ("Griekse yoghurt 5%", 140, 80), ("Komkommer", 80, 80)],
  fa="خورشت قیمه", icon="🥘", about="Beef and split peas with dried lime and cinnamon, crisp potato sticks on top.",
  tip="Cook the split peas apart for 10 minutes first, so they keep their shape. Potato sticks from the air fryer.")
D("koobideh", "dinner", "Kabab koobideh",
  [("Rundergehakt mager", 150, 90), ("Ui", 40, 30), ("Tomaat", 200, 150), ("Basmati volkoren (dry)", 40, 25), ("Griekse yoghurt 5%", 140, 80), ("Komkommer", 100, 100), ("Verse kruiden", 20, 20), ("Sla", 100, 100)],
  fa="کباب کوبیده", icon="🍢", about="Or kabab tabei, in the pan. Grilled tomato, sumac, rice and a glass of doogh.",
  tip="Grate the onion and squeeze it dry before it goes into the meat. Knead for 5 minutes.")
D("jujeh", "dinner", "Jujeh kabab with quinoa",
  [("Kipdijfilet", 200, 115), ("Quinoa (dry)", 40, 25), ("Ui", 50, 40), ("Griekse yoghurt 5%", 100, 60), ("Olijfolie", 2, 1), ("Komkommer", 80, 80), ("Tomaat", 150, 100), ("Sla", 100, 100)],
  fa="جوجه‌کباب", icon="🍗", about="Saffron and lemon chicken thighs, grilled tomato, mast-o-khiar.",
  ahead="marinate the jujeh (thighs, a spoon of the yoghurt, onion, saffron, lemon)",
  tip="Air fryer, 15 minutes at 200 °C, turned once. Golden, not black.")
D("steak", "dinner", "Steak night",
  [("Kogelbiefstuk", 150, 100), ("Aardappel", 290, 145), ("Olijfolie", 7, 4), ("Broccoli", 250, 200), ("Sla", 100, 100), ("Tomaat", 100, 100), ("Griekse yoghurt 5%", 60, 40)],
  icon="🥩", about="Steak, air-fryer potatoes with a garlic and herb dip, broccoli.",
  tip="Dry it, salt it, a very hot pan, 2 minutes a side, then rest for 5.")
D("burger", "dinner", "Homemade burger",
  [("Rundergehakt mager", 100, 65), ("Volkorenbrood", 80, 50), ("Mozzarella light", 50, 30), ("Aardappel", 90, 40), ("Tomaat", 100, 100), ("Sla", 150, 150), ("Ui", 30, 20), ("Griekse yoghurt 5%", 50, 30), ("Olijfolie", 2, 1)],
  icon="🍔", about="On toasted sourdough with melted mozzarella and pickles, potato wedges and a big salad.",
  tip="Only salt and pepper in the meat. Press a dimple in the middle so it stays flat.")
D("pasta", "dinner", "Creamy chicken and mushroom pasta",
  [("Volkoren pasta (dry)", 50, 35), ("Kipfilet", 170, 90), ("Champignons", 150, 100), ("Ui", 40, 30), ("Halfvolle melk", 120, 80), ("Maizena", 6, 4), ("Parmezaan", 12, 8), ("Hüttenkäse", 60, 30), ("Olijfolie", 3, 2), ("Spinazie", 85, 65)],
  icon="🍝", about="A sauce that really thickens, with parmesan and nutmeg.", family="pasta",
  tip="Brown the mushrooms in a dry pan first. Parmesan goes in off the heat.")
D("pizza", "dinner", "Homemade pizza",
  [("Zelfrijzend bakmeel", 72, 44), ("Griekse yoghurt 5%", 72, 44), ("Tomatenpuree", 25, 15), ("Mozzarella light", 65, 40), ("Kipfilet", 95, 58), ("Paprika", 100, 70), ("Champignons", 80, 60), ("Ui", 30, 20), ("Olijfolie", 2, 1), ("Sla", 100, 100)],
  icon="🍕", about="A thin yoghurt-dough base, mozzarella, chicken, peppers and mushrooms.",
  tip="Roll the dough thin and bake as hot as the oven goes. Rocket on top after baking.")
D("tacos", "dinner", "Chicken tacos",
  [("Kipfilet", 150, 90), ("Tarwebloem", 50, 30), ("Kidneybonen (tin, drained)", 150, 100), ("Paprika", 80, 60), ("Ui", 40, 30), ("Tomaat", 150, 100), ("Sla", 80, 80), ("Griekse yoghurt 5%", 40, 30), ("Olijfolie", 5, 2)],
  icon="🌮", about="Soft homemade tortillas, smoky chicken, beans, fresh salsa and a lime-yoghurt sauce.",
  tip="Tortillas: the flour, a pinch of salt, the oil and warm water. Rest 15 minutes, roll thin, 1 minute a side in a dry hot pan.")
D("mahi", "dinner", "Sabzi polo ba mahi",
  [("Zalm, zeebaars of dorade", 205, 120), ("Basmati volkoren (dry)", 48, 30), ("Sabzi (diepvries)", 80, 60), ("Olijfolie", 3, 2), ("Sla", 100, 100), ("Tomaat", 100, 100)],
  fa="سبزی‌پلو با ماهی", suits="weekend", icon="🐟", about="Herb rice with the best fish of the day: sea bass, sea bream or salmon.",
  tip="Turmeric, lemon and garlic on the fish. Skin side down in a hot pan until crisp, then one minute on the other side.")
D("fish-chips", "dinner", "White fish with crisp potatoes",
  [("Witvis (kabeljauw, heek, schelvis)", 260, 160), ("Aardappel", 330, 200), ("Olijfolie", 12, 7), ("Tarwebloem", 10, 6),
   ("Sla", 100, 100), ("Komkommer", 100, 100)],
  suits="weekend", icon="🍋", about="Cod, hake or haddock in a thin golden crust, air-fryer potatoes, lemon, capers and dill.",
  tip="Dust the fish with the flour only just before it goes into the pan.")
D("tuna-pasta", "dinner", "Pasta with tuna, tomato and lemon",
  [("Tonijn in water (tin, drained)", 200, 136), ("Volkoren pasta (dry)", 68, 35), ("Passata", 300, 200), ("Ui", 40, 30), ("Olijfolie", 8, 5), ("Sla", 150, 150)],
  icon="🍝", about="From the cupboard in 15 minutes: garlic, chili, capers, parsley and lemon.",
  tip="The tuna goes in at the very end, only to warm through.")
D("hummus", "dinner", "Hummus plate with spiced chicken",
  [("Kipfilet", 160, 90), ("Kikkererwten (tin, drained)", 160, 105), ("Tahin", 12, 6), ("Volkorenbrood", 40, 25),
   ("Tomaat", 150, 100), ("Komkommer", 100, 100), ("Sla", 100, 100), ("Olijfolie", 6, 3)],
  icon="🧆", about="Warm hummus from the tin, chicken with cumin and paprika, salad and bread.",
  tip="Blend the chickpeas warm with the tahini, lemon, garlic and two spoons of ice water. Smoother than any tub.")
D("mercimek", "dinner", "Red lentil soup with lemon chicken",
  [("Rode linzen (dry)", 65, 42), ("Kipfilet", 150, 85), ("Ui", 50, 40), ("Wortel", 80, 60), ("Tomatenpuree", 15, 10), ("Olijfolie", 6, 4), ("Volkorenbrood", 40, 25), ("Griekse yoghurt 5%", 40, 25)],
  icon="🥣", about="Mercimek: blended, with lemon, chili flakes and mint yoghurt. Chicken on top.")
D("loobia", "dinner", "Loobia polo with chicken",
  [("Kipfilet", 225, 120), ("Basmati volkoren (dry)", 50, 30), ("Sperziebonen", 200, 150), ("Ui", 50, 40), ("Tomatenpuree", 20, 15), ("Olijfolie", 5, 3), ("Griekse yoghurt 5%", 50, 30), ("Komkommer", 100, 100), ("Tomaat", 100, 100)],
  fa="لوبیاپلو", icon="🍛", about="Green bean and tomato rice with cinnamon, salad shirazi and yoghurt.", family="loobia",
  tip="Steam the rice on a low flame with a cloth under the lid for 30 minutes.")

# ---------------------------------------------------------------- TV snack   Alireza ~240 kcal, Ana ~170
D("icecream", "tv", "Bastani, the quick way",
  [("Roomijs vanille", 85, 58), ("Pistache", 5, 4)],
  fa="بستنی", icon="🍨", about="Real vanilla ice cream with pistachios, a pinch of saffron and a drop of rose water.",
  tip="Weigh it into a small bowl and put the tub back before you sit down.")
D("chips", "tv", "Crisp potato chips with mast-o-musir",
  [("Aardappel", 190, 130), ("Olijfolie", 5, 4), ("Griekse yoghurt 5%", 45, 30)],
  fa="چیپس و ماست موسیر", icon="🥔", about="Thin potato slices from the air fryer, with the yoghurt and shallot dip.",
  tip="Slice 2 mm thin, rinse, dry very well. 160 °C for about 15 minutes, shaken often. Salt after.")
D("popcorn", "tv", "Popcorn",
  [("Popcornmais", 55, 39), ("Olijfolie", 5, 3)],
  icon="🍿", about="A big bowl from the pan, with salt or cinnamon.")
D("chickpeas", "tv", "Crunchy chickpeas",
  [("Kikkererwten (tin, drained)", 160, 105), ("Olijfolie", 5, 5)],
  icon="🫘", about="Salty and crisp from the air fryer, with paprika or golpar.",
  tip="Dry them very well. 200 °C for 15 minutes, shaken twice. Spices after.")
D("hummus-dip", "tv", "Hummus with cucumber",
  [("Kikkererwten (tin, drained)", 160, 105), ("Tahin", 6, 4), ("Komkommer", 100, 100)],
  icon="🥒", about="Blended in two minutes, with lemon, garlic and paprika. Cucumber to scoop.")
D("saffron", "tv", "Frozen saffron skyr",
  [("Skyr 0%", 250, 170), ("Honing", 15, 11), ("Pistache", 7, 5)],
  icon="🍧", about="Bastani-style, with rose water and pistachio.",
  tip="Into the freezer about 2 hours before. Stir once.")
D("fruit", "tv", "Orange and pomegranate",
  [("Sinaasappel", 200, 150), ("Granaatappelpitjes", 120, 75), ("Pistache", 8, 6)],
  icon="🍊", about="A fruit bowl with pistachios and tea.")
D("social-tv", "tv", "Part of the social dinner",
  budget=((0, 0, 0), (0, 0, 0)), icon="🥂", about="The social dinner is dinner and the TV snack in one.", goes_with="social",
  guide=["Nothing after the social dinner.", "Tomorrow is a normal day."])
D("dessert", "tv", "Sunday dessert",
  budget=((250, 5, 1), (180, 4, 1)), icon="🍰", about="Ana's baking, a pastry from a good baker, or bastani from the Iranian shop.",
  days=("Sunday",), tags=["treat"],
  guide=["One piece, something special.", "A large pastry is one to share."])
