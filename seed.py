# Adds dummy (made-up) records to the SQLite database. Run once: python seed.py
import sqlite3

rows = [
    ("League of Legends", 1, 2023, 98000, 62000, 2100),
    ("Valorant", 2, 2023, 87000, 54000, 1900),
    ("Grand Theft Auto V", 3, 2022, 76000, 48000, 1500),
    ("Counter-Strike", 4, 2022, 69000, 71000, 1300),
    ("Fortnite", 5, 2021, 58000, 39000, 2400),
    ("Minecraft", 6, 2021, 47000, 33000, 1700),
    ("Apex Legends", 7, 2023, 36000, 28000, 950),
    ("World of Warcraft", 8, 2020, 31000, 22000, 700),
    ("Call of Duty", 9, 2020, 27000, 25000, 880),
]

conn = sqlite3.connect("twitch.db")
try:
    conn.executemany(
        "INSERT INTO twitch_games (game, month, year, hours_watched, peak_viewers, streamers) VALUES (?,?,?,?,?,?)",
        rows)
    conn.commit()
    print(len(rows), "dummy records added.")
except Exception as e:
    conn.rollback()
    print("Error:", e)
finally:
    conn.close()
