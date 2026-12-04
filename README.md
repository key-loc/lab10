# Twitch Viewership Management System

Streamlit CRUD application using Python DB-API with SQLite and MySQL.

## Setup
1. `pip install -r requirements.txt`
2. For MySQL, create the database first: `CREATE DATABASE twitch_db;`
3. `streamlit run app.py`
4. Open http://localhost:8501

## Database schema (table `twitch_games`)
| Column | Type |
|---|---|
| id | integer, primary key, auto increment |
| game | VARCHAR(100), not null |
| month | INT, not null |
| year | INT, not null |
| hours_watched | BIGINT |
| peak_viewers | INT |
| streamers | INT |

The table is created automatically. The SQLite file is `twitch.db`.

## Extra features
- Summary metrics at the top of every page
- Bar chart of the top 10 games by hours watched (Read page)
- Download search results as CSV
