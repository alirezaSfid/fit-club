"""Sharing between the two phones (templates/sync.js).

SYNC_URL is the address of a Firebase Realtime Database, like "https://<name>-default-rtdb.europe-west1.firebasedatabase.app".
Empty = no sharing: each phone keeps its own memory and the Guide tab shows no "Both phones" block.

The address is not a secret. What guards the data is the household code, which the first phone makes up and the
second phone types in; it lives on the phones only. The database rules allow reading and writing one household
document to whoever knows its code, and nothing else:

    { "rules": { "homes": { "$home": {
      ".read": "$home.length >= 24",
      ".write": "$home.length >= 24"
    } } } }

What is stored there: dish picks, shopping ticks, "had it" ticks and the kind of day moved (circuit or walk). No names, weights or other details.
"""
SYNC_URL = "https://our-table-e3ae9-default-rtdb.europe-west1.firebasedatabase.app"
