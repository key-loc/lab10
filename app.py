import sqlite3
import pandas as pd
import streamlit as st
import mysql.connector

TABLE = "twitch_games"
COLS = ["game", "month", "year", "hours_watched", "peak_viewers", "streamers"]


def get_connection(db):
    if db == "SQLite":
        return sqlite3.connect("twitch.db")
    return mysql.connector.connect(**st.session_state["mysql"])


def mark(db):
    # SQLite uses ? and MySQL uses %s as the placeholder
    return "?" if db == "SQLite" else "%s"


def run_query(db, sql, params=(), fetch=False):
    conn = get_connection(db)
    try:
        cur = conn.cursor()
        try:
            cur.execute(sql, params)
            if fetch:
                names = [d[0] for d in cur.description]
                return pd.DataFrame(cur.fetchall(), columns=names)
            conn.commit()
            return cur.rowcount
        finally:
            cur.close()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def create_table(db):
    key = "INTEGER PRIMARY KEY AUTOINCREMENT" if db == "SQLite" else "INT AUTO_INCREMENT PRIMARY KEY"
    run_query(db, f"""CREATE TABLE IF NOT EXISTS {TABLE} (
        id {key},
        game VARCHAR(100) NOT NULL,
        month INT NOT NULL,
        year INT NOT NULL,
        hours_watched BIGINT,
        peak_viewers INT,
        streamers INT)""")


def insert_record(db, values):
    marks = ",".join([mark(db)] * len(COLS))
    return run_query(db, f"INSERT INTO {TABLE} ({','.join(COLS)}) VALUES ({marks})", values)


def read_records(db, game="", year=None, min_viewers=0):
    sql = f"SELECT * FROM {TABLE} WHERE peak_viewers >= {mark(db)}"
    params = [min_viewers]
    if game:
        sql += f" AND LOWER(game) LIKE {mark(db)}"
        params.append(f"%{game.lower()}%")
    if year:
        sql += f" AND year = {mark(db)}"
        params.append(year)
    return run_query(db, sql + " ORDER BY id", params, fetch=True)


def get_record(db, rid):
    return run_query(db, f"SELECT * FROM {TABLE} WHERE id = {mark(db)}", (rid,), fetch=True)


def update_record(db, rid, values):
    sets = ",".join(f"{c} = {mark(db)}" for c in COLS)
    return run_query(db, f"UPDATE {TABLE} SET {sets} WHERE id = {mark(db)}", [*values, rid])


def delete_record(db, rid):
    return run_query(db, f"DELETE FROM {TABLE} WHERE id = {mark(db)}", (rid,))


def record_inputs(prefix, old=None):
    game = st.text_input("Game", value=old["game"] if old else "", max_chars=100, key=prefix + "game")
    month = st.number_input("Month", 1, 12, int(old["month"]) if old else 1, key=prefix + "month")
    year = st.number_input("Year", 2016, 2030, int(old["year"]) if old else 2023, key=prefix + "year")
    hours = st.number_input("Hours watched", 0, value=int(old["hours_watched"]) if old else 0, key=prefix + "hours")
    peak = st.number_input("Peak viewers", 0, 2000000000, int(old["peak_viewers"]) if old else 0, key=prefix + "peak")
    streamers = st.number_input("Streamers", 0, 2000000000, int(old["streamers"]) if old else 0, key=prefix + "str")
    return [game.strip(), month, year, hours, peak, streamers]


st.title("Twitch Viewership Management System")

db = st.sidebar.selectbox("Database", ["SQLite", "MySQL"])
if db == "MySQL":
    st.session_state["mysql"] = {
        "host": st.sidebar.text_input("Host", "localhost"),
        "port": st.sidebar.number_input("Port", 1, 65535, 3306),
        "user": st.sidebar.text_input("User", "root"),
        "password": st.sidebar.text_input("Password", type="password"),
        "database": st.sidebar.text_input("Database name", "twitch_db"),
    }
page = st.sidebar.radio("Navigation", ["Create", "Read", "Update", "Delete"])

try:
    create_table(db)
    st.sidebar.success("Connected")

    # message saved before a rerun
    if "msg" in st.session_state:
        st.success(st.session_state.pop("msg"))

    data = read_records(db)
    c1, c2, c3 = st.columns(3)
    c1.metric("Total records", f"{len(data):,}")
    c2.metric("Total hours watched", f"{int(data['hours_watched'].sum()):,}")
    c3.metric("Highest peak viewers", f"{int(data['peak_viewers'].max()) if len(data) else 0:,}")
    st.divider()

    if page == "Create":
        st.subheader("Add New Record")
        with st.form("add", clear_on_submit=False):
            values = record_inputs("c_")
            submitted = st.form_submit_button("Insert Record")
        if submitted:
            if not values[0]:
                st.error("Game name cannot be empty.")
            else:
                insert_record(db, values)
                st.session_state["msg"] = "Record inserted successfully."
                st.rerun()

    elif page == "Read":
        st.subheader("View and Search Records")
        game = st.text_input("Search by game name")
        year = st.selectbox("Year", ["All"] + list(range(2016, 2031)))
        min_viewers = st.number_input("Minimum peak viewers", 0, value=0)
        df = read_records(db, game.strip(), None if year == "All" else year, min_viewers)
        if df.empty:
            st.info("No records found.")
        else:
            st.dataframe(df, hide_index=True)
            st.download_button("Download results as CSV", df.to_csv(index=False), "results.csv", "text/csv")
            st.subheader("Top 10 games by hours watched")
            st.bar_chart(df.groupby("game")["hours_watched"].sum().nlargest(10))

    else:
        df = read_records(db)
        if df.empty:
            st.info("No records found.")
        else:
            rid = st.selectbox("Select record ID", df["id"].tolist())
            old = get_record(db, rid).to_dict("records")[0]

            if page == "Update":
                st.subheader("Update Record")
                with st.form("edit"):
                    values = record_inputs(f"u_{db}_{rid}_", old)
                    submitted = st.form_submit_button("Update Record")
                if submitted:
                    if not values[0]:
                        st.error("Game name cannot be empty.")
                    else:
                        update_record(db, rid, values)
                        st.session_state["msg"] = f"Record {rid} updated successfully."
                        st.rerun()
            else:
                st.subheader("Delete Record")
                st.dataframe(pd.DataFrame([old]), hide_index=True)
                confirm = st.checkbox(f"I confirm I want to delete record {rid}", key=f"del_{db}_{rid}")
                if st.button("Delete Record"):
                    if not confirm:
                        st.warning("Tick the confirmation box first.")
                    elif delete_record(db, rid):
                        st.session_state["msg"] = f"Record {rid} deleted successfully."
                        st.rerun()
                    else:
                        st.error("Record not found.")
except Exception as e:
    st.error(f"Database error: {e}")