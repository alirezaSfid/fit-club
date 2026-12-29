# Product data for the shopping list.
# P: food -> (aisle, pack grams or None (by weight), pack label, shop, piece weight for counting)
# Shops are generic labels on purpose: this repository is public. Which butcher and fish shop they are
# is in the project's own plan. The list is walked shop by shop, in this order:
SHOPS = ["Butcher", "Fish shop", "AH", "Iranian shop"]
SHOP_LABELS = {"AH": "Albert Heijn", "Iranian shop": "Iranian shop · check the freezer first"}
# A shop that is visited on one trip only: everything from it goes on that trip's list, whatever day it is eaten.
# What is eaten after that trip's days is marked "freeze" on the list.
SHOP_TRIP = {"Butcher": "sat", "Fish shop": "sat"}
# One extra stop a week. The proposal plans for one of those shops, week by week from STOP_START (a Saturday):
# that week uses the shop for at least one dinner and nothing from the others. Picking by hand is always free.
STOP_ROTA = ["Butcher", "Butcher", "Fish shop"]
STOP_START = "2027-01-02"
# Days an opened pack keeps in the fridge. What is left of Saturday's pack counts toward Tuesday's list when the dish
# that uses it is eaten within that many days after the pack was opened. A food that is not listed never carries over.
KEEPS = {
    "Griekse yoghurt 5%": 5,    # on the label: once opened, consume within 5 days
    "Skyr 0%": 3,               # an estimate, kept short on purpose: correct it from the pack
    "Halfvolle melk": 3,        # an estimate, kept short on purpose: correct it from the pack
    "Hüttenkäse": 2,            # an estimate, kept short on purpose: correct it from the pack
}

P = {
 # butcher: the red meat, lean and trimmed
 "Kogelbiefstuk":("Vlees",None,"","Butcher",None),
 "Lamsbout mager":("Vlees",None,"","Butcher",None),
 "Runderpoulet mager":("Vlees",None,"","Butcher",None),
 "Rundergehakt mager":("Vlees",None,"","Butcher",None),
 # fish shop
 "Zalm, zeebaars of dorade":("Vis",None,"","Fish shop",None),
 "Witvis (kabeljauw, heek, schelvis)":("Vis",None,"","Fish shop",None),
 # Albert Heijn
 "Kipfilet":("Vlees & vis",None,"","AH",None),
 "Kipdijfilet":("Vlees & vis",None,"","AH",None),
 "Skyr 0%":("Zuivel & eieren",500,"500 g tub (AH Skyr IJslandse stijl)","AH",None),
 "Hüttenkäse":("Zuivel & eieren",200,"200 g tub","AH",None),
 "Griekse yoghurt 5%":("Zuivel & eieren",500,"500 g tub (Fage Total 5%)","AH",None),
 "Halfvolle melk":("Zuivel & eieren",1000,"1 L","AH",None),
 "Ei":("Zuivel & eieren",None,"","AH",55),
 "Mozzarella light":("Zuivel & eieren",125,"125 g drained ball","AH",None),
 "Tomaat":("Groente & fruit",None,"","AH",100), "Komkommer":("Groente & fruit",None,"","AH",400),
 "Sla":("Groente & fruit",None,"","AH",400), "Ui":("Groente & fruit",None,"","AH",150),
 "Paprika":("Groente & fruit",None,"","AH",160), "Champignons":("Groente & fruit",250,"250 g box","AH",None),
 "Broccoli":("Groente & fruit",None,"","AH",450), "Spinazie":("Groente & fruit",300,"300 g bag","AH",None),
 "Sperziebonen":("Groente & fruit",None,"","AH",None), "Wortel":("Groente & fruit",None,"","AH",100),
 "Aardappel":("Groente & fruit",None,"","AH",None), "Verse kruiden":("Groente & fruit",None,"","AH",None),
 "Appel":("Groente & fruit",None,"","AH",180), "Sinaasappel":("Groente & fruit",None,"","AH",150),
 "Banaan":("Groente & fruit",None,"","AH",120), "Granaatappelpitjes":("Groente & fruit",None,"","AH",250),
 "Tonijn in water (tin, drained)":("Voorraad — tins",112,"160 g tin (112 g drained)","AH",None),
 "Kikkererwten (tin, drained)":("Voorraad — tins",265,"400 g tin (265 g drained)","AH",None),
 "Kidneybonen (tin, drained)":("Voorraad — tins",250,"400 g tin (250 g drained)","AH",None),
 "Passata":("Voorraad — tins",500,"500 g carton","AH",None),
 # Iranian shop, about once a month, kept in the freezer
 "Sabzi (diepvries)":("Diepvries",None,"","Iranian shop",None),
 "Sangak of barbari":("Brood",None,"","Iranian shop",None),
}

# Cupboard and freezer: food -> (pack grams, label). Bought when it runs out, so not on the weekly list.
PANTRY = {
 "Volkorenbrood":(800,"1 whole loaf (AH Liefde & Passie Volkoren), sliced and frozen the day you buy it"),
 "Roomijs vanille":(400,"460 ml tub (Häagen-Dazs Vanilla)"),
 "Bosvruchten (diepvries)":(500,"500 g bag, freezer"),
 "Basmati volkoren (dry)":(500,"500 g (Tilda Wholegrain Basmati)"),"Quinoa (dry)":(500,"500 g"),
 "Volkoren pasta (dry)":(500,"500 g"),"Havermout":(1000,"1 kg"),"Gort (dry)":(500,"500 g"),
 "Tarwebloem":(1000,"1 kg"),"Zelfrijzend bakmeel":(1000,"1 kg"),"Maizena":(400,"400 g"),
 "Rode linzen (dry)":(500,"500 g"),"Gele spliterwten (dry)":(500,"500 g"),
 "Popcornmais":(350,"350 g (AH Valle del Sole)"),"Chiazaad":(250,"250 g"),
 "Walnoten":(200,"200 g, kept in the fridge"),"Pistache":(150,"150 g, shelled, unsalted"),
 "Pindakaas 100%":(350,"350 g, 100% pinda"),"Tahin":(300,"300 g jar"),"Dadels":(500,"500 g"),"Honing":(350,"350 g"),
 "Pure chocolade 70%+":(100,"100 g bar, the best you can find"),
 "Olijfolie":(460,"500 ml (AH Excellent Griekse extra vierge)"),
 "Tomatenpuree":(70,"70 g tin"),
 "Feta":(200,"200 g (AH Griekse feta)"),"Parmezaan":(150,"a piece of Parmigiano Reggiano"),"Roomboter":(250,"250 g"),
 "Granaatappelmelasse":(130,"100 ml bottle"),
 "Berberis (zereshk)":(100,"100 g — Persian pantry"),
}

# A short hint shown under an item on the shopping list, whatever the week looks like.
HINTS = {
 "Sabzi (diepvries)": "frozen chopped herbs, plain, not fried: ghormeh mix for the stew, sabzi polo mix for the rice",
 "Sangak of barbari": "portioned into the freezer",
 "Verse kruiden": "parsley, coriander, dill, chives, mint",
 "Kogelbiefstuk": "one thick piece each, about 3 cm",
 "Lamsbout mager": "lean and trimmed, off the bone",
 "Runderpoulet mager": "lean and trimmed",
 "Rundergehakt mager": "lean, ground fresh",
 "Zalm, zeebaars of dorade": "fillets, weighed without the head and bones; whichever looks best today. Cook it within a day",
 "Witvis (kabeljauw, heek, schelvis)": "thick fillets; whichever looks best today. Cook it within a day",
 "Tonijn in water (tin, drained)": "skipjack in water (Fish Tales)",
 "Ei": "AH Biologisch",
 "Kipfilet": "AH Scharrel",
 "Kipdijfilet": "AH Scharrel",
}

PERSIAN = [
 ("Frozen sabzi", "ghormeh sabzi and sabzi polo", "2 bags of each"),
 ("Sangak or barbari", "Ana's omelet, the breakfast plate", "1 large bread, portioned into the freezer"),
 ("Berberis (zereshk)", "zereshk polo", "100 g bag"),
 ("Limoo amani", "ghormeh sabzi and gheymeh, 2 a pot", "1 bag (months)"),
 ("Dried fenugreek (shanbalileh)", "ghormeh sabzi, 1 tbsp a pot", "1 bag (months)"),
 ("Saffron", "rice, zereshk polo, jujeh, bastani", "1 g"),
 ("Pomegranate molasses (rob-e anar)", "fesenjan", "1 bottle"),
 ("Dried shallot (musir)", "mast-o-musir with the chips", "1 small bag"),
 ("Sumac, golpar, rose water", "koobideh, crunchy chickpeas, bastani", "when they run out"),
]
SPICES = "turmeric, cumin, paprika, cinnamon, oregano, dried mint, chili flakes, black pepper, nutmeg, mustard, capers, iodised salt"
AISLES = ["Vlees","Vis","Brood","Groente & fruit","Vlees & vis","Zuivel & eieren","Diepvries","Voorraad — tins"]
