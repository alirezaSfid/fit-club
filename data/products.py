# Product data for the shopping list. Pack sizes and drained weights verified on AH product pages where marked.
# P: food -> (aisle, pack grams or None (by weight), pack label, shop, piece weight for counting)
# Shops are generic labels on purpose: this repository is public. Which butcher, baker and fish shop they are
# is in the project's food-quality guide. The list is walked shop by shop, in this order:
SHOPS = ["Butcher", "Fish shop", "Baker", "AH", "Iranian shop"]
SHOP_LABELS = {"AH": "Albert Heijn", "Iranian shop": "Iranian shop · check the freezer first"}
P = {
 "Skyr 0%":("Zuivel & eieren",500,"500 g tub","AH",None),
  "Hüttenkäse":("Zuivel & eieren",200,"200 g tub","AH",None),
 "Halfvolle melk":("Zuivel & eieren",1000,"1 L","AH",None),
 "Ei":("Zuivel & eieren",None,"","AH",55),
 "Feta":("Zuivel & eieren",200,"200 g (AH Griekse feta)","AH",None),
 "Parmezaan":("Zuivel & eieren",150,"150 g block","AH",None),
 "Mozzarella light":("Zuivel & eieren",125,"125 g drained ball","AH",None),
 "Roomboter":("Zuivel & eieren",250,"250 g","AH",None),
 "Kipfilet":("Vlees & vis",None,"","AH",None),
 "Kipdijfilet":("Vlees & vis",None,"","AH",None),
 "Lamsbout mager":("Vlees",None,"","Butcher",None),
 "Runderpoulet mager":("Vlees",None,"","Butcher",None),
 "Kogelbiefstuk":("Vlees",None,"","Butcher",None),
 "Zalmfilet ASC":("Vis",None,"","Fish shop",None),
 "Tomaat":("Groente & fruit",None,"","AH",100), "Komkommer":("Groente & fruit",None,"","AH",400),
 "Sla":("Groente & fruit",None,"","AH",400), "Ui":("Groente & fruit",None,"","AH",150),
 "Paprika":("Groente & fruit",None,"","AH",160), "Champignons":("Groente & fruit",250,"250 g box","AH",None),
 "Broccoli":("Groente & fruit",None,"","AH",450), "Spinazie":("Groente & fruit",300,"300 g bag","AH",None),
 "Verse kruiden":("Groente & fruit",None,"","AH",None), "Wortel":("Groente & fruit",None,"","AH",100),
 "Aardappel":("Groente & fruit",None,"","AH",None), "Appel":("Groente & fruit",None,"","AH",180),
 "Sinaasappel":("Groente & fruit",None,"","AH",150), "Granaatappelpitjes":("Groente & fruit",None,"","AH",250),
 "Sabzi (ghormeh-kruiden)":("Diepvries",None,"","Iranian shop",None),
 "Iraans/Turks brood":("Brood",None,"","Baker",None),
 "Bosvruchten (diepvries)":("Diepvries",500,"500 g bag","AH",None),
 "Kikkererwten (tin, drained)":("Voorraad — tins",265,"400 g tin (265 g drained)","AH",None),
 "Witte bonen (tin, drained)":("Voorraad — tins",265,"400 g tin (265 g drained)","AH",None),
 "Kidneybonen (tin, drained)":("Voorraad — tins",250,"400 g tin (250 g drained)","AH",None),
 "Linzen (tin, drained)":("Voorraad — tins",265,"400 g tin (265 g drained)","AH",None),
 "Tomatenpuree":("Voorraad — tins",70,"70 g tin","AH",None),
}

# Pantry: food -> (pack grams, label). Bought when it runs out.
PANTRY = {  # weekly use -> pack; bought when it runs out
 "Havermout":(1000,"1 kg"),"Zilvervliesrijst (dry)":(1000,"1 kg"),"Quinoa (dry)":(500,"500 g"),"Volkoren pasta (dry)":(500,"500 g"),
 "Zelfrijzend bakmeel":(1000,"1 kg"),"Rode linzen (dry)":(500,"500 g"),"Gort (dry)":(500,"500 g"),"Maizena":(400,"400 g"),
 "Popcornmais":(350,"350 g (AH Valle del Sole)"),"Chiazaad":(250,"250 g"),"Walnoten":(200,"200 g (Lidl)"),"Pindakaas 100%":(350,"350 g, 100% pinda"),
 "Tahin":(300,"300 g jar"),"Pistache":(150,"150 g, shelled, unsalted"),"Dadels":(500,"500 g"),"Honing":(350,"350 g"),
 "Pure chocolade 70%+":(100,"100 g bar"),"Olijfolie":(460,"500 ml"),"Whey (ON Gold Standard)":(899,"899 g (AH)"),
 "Berberis (zereshk)":(100,"100 g — Persian pantry"),
 "Spinazie (diepvries)":(450,"450 g bag"),"Tomatenpuree":(70,"70 g tin — 2 a week"),
 "Feta":(200,"200 g (AH Griekse feta)"),"Parmezaan":(150,"150 g block"),"Roomboter":(250,"250 g"),
}

# A short hint shown under an item on the shopping list, whatever the week looks like.
HINTS = {
 "Sabzi (ghormeh-kruiden)": "frozen chopped sabzi, plain, not fried",
 "Verse kruiden": "parsley, coriander, dill, chives",
 "Iraans/Turks brood": "a fresh wholegrain loaf, sliced and frozen the same day; or sangak from the freezer",
 "Kogelbiefstuk": "one thick piece each, about 3 cm",
 "Lamsbout mager": "lean and trimmed",
 "Runderpoulet mager": "lean and trimmed",
 "Zalmfilet ASC": "buy it the day you cook it, or the day before",
}

PERSIAN = [
 ("Berberis (zereshk)", "zereshk polo", "100 g bag"),
 ("Dried fenugreek (shanbalileh)", "ghormeh sabzi, 1 tbsp a pot", "1 bag (months)"),
 ("Limoo amani", "ghormeh sabzi, 2 a pot", "1 bag (months)"),
 ("Saffron", "zereshk polo, chelo goosht, jujeh, frozen skyr", "1 g"),
 ("Frozen ghormeh-sabzi herb mix (optional)", "instead of fresh herbs", "1 bag"),
 ("Sangak or barbari", "breakfasts and soups", "1 large bread, portioned into the freezer"),
]
SPICES = "turmeric, cumin, paprika, cinnamon, oregano, dried mint, black pepper, nutmeg, iodised salt"
AISLES = ["Vlees","Vis","Brood","Groente & fruit","Vlees & vis","Zuivel & eieren","Diepvries","Voorraad — tins"]
