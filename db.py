from sqlalchemy import create_engine
import streamlit as st
import pandas as pd


# 資料庫查詢函式
@st.cache_data(show_spinner=True)
def connection_db():
    server = '192.168.1.39\\SQLEXPRESS'
    database = 'NobuSystem_Mobile'
    username = 'sa'
    password = '000000'

    connection_string = (
        f"mssql+pyodbc://{username}:{password}@{server}/{database}"
        "?driver=ODBC+Driver+17+for+SQL+Server"
    )

    return connection_string

# 資料庫查詢函式
def get_data():
    try:
        connection = connection_db()
        engine = create_engine(connection)
        sql = "SELECT * FROM NobuSystem_Mobile.dbo.exceed;"
        df = pd.read_sql(sql, engine)
        return df
    except Exception as e:
        st.error(f"❌ 資料庫連線失敗: {e}")
        return pd.DataFrame()