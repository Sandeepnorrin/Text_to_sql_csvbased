"""
app.py
------
Text-to-SQL Streamlit app powered by a local CSV → SQLite + Ollama (Llama 3).

Pre-requisites:
  1. pip install langchain langchain-community langchain-ollama streamlit
  2. Install Ollama: https://ollama.com  →  ollama pull llama3
  3. Run the loader first:  python load_csv.py
  4. Start the app:         streamlit run app.py

To use a DIFFERENT CSV, edit the three CONFIG constants below and
re-run load_csv.py before restarting the app.
"""

import os
import sqlite3
import pandas as pd
import streamlit as st
from langchain_community.utilities import SQLDatabase
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# ── CONFIG ────────────────────────────────────────────────────────────────────
DB_FILE   = "orders.db"       # must match what load_csv.py created
TABLE     = "orders"          # must match what load_csv.py created
LLM_MODEL = "llama3"          # any model you have pulled via Ollama
# ─────────────────────────────────────────────────────────────────────────────


# ── Page setup ────────────────────────────────────────────────────────────────
st.set_page_config(page_title="Text-to-SQL App", layout="centered")
st.title("📊 Talk to Your CSV Data")
st.write("Ask questions in plain English — AI writes the SQL and fetches the answer.")


# ── Guard: make sure the DB exists ───────────────────────────────────────────
if not os.path.exists(DB_FILE):
    st.error(
        f"Database '{DB_FILE}' not found.\n\n"
        "Run `python load_csv.py` first to load your CSV into SQLite."
    )
    st.stop()


# ── Show CSV preview (cached so it only reads once per session) ──────────────
@st.cache_data
def get_preview(db_file: str, table: str, n: int = 5) -> pd.DataFrame:
    conn = sqlite3.connect(db_file)
    df   = pd.read_sql_query(f'SELECT * FROM "{table}" LIMIT {n}', conn)
    conn.close()
    return df

with st.expander("🗂️ Preview: first 5 rows of your data", expanded=False):
    st.dataframe(get_preview(DB_FILE, TABLE), use_container_width=True)


# ── LangChain setup (cached so LLM is not re-instantiated on every rerun) ────
@st.cache_resource
def build_chain(db_file: str, model: str):
    db  = SQLDatabase.from_uri(f"sqlite:///{db_file}")
    llm = ChatOllama(model=model, temperature=0)

    prompt = ChatPromptTemplate.from_template("""
You are a senior data analyst and SQL expert working with SQLite.

Given the database schema below, write a SINGLE correct SQLite SQL query
that answers the user's question.

Rules:
- Use ONLY the tables and columns present in the schema.
- Do NOT use backticks; use double-quotes for identifiers if needed.
- Do NOT add any explanation, markdown, or extra text.
- Return ONLY the raw SQL query, nothing else.

Schema:
{schema}

Question:
{question}
""")

    chain = prompt | llm | StrOutputParser()
    return db, chain

db, sql_chain = build_chain(DB_FILE, LLM_MODEL)
schema = db.get_table_info()


# ── Suggested questions ───────────────────────────────────────────────────────
st.markdown("#### 💡 Try asking:")
suggestions = [
    "Which city has the highest total revenue?",
    "What is the average order value per category?",
    "How many orders were cancelled?",
    "Who are the top 3 customers by total spending?",
    "List all delivered Electronics orders.",
]
for s in suggestions:
    st.markdown(f"- *{s}*")

st.markdown("---")


# ── User input ────────────────────────────────────────────────────────────────
question = st.text_input(
    "Your question:",
    placeholder="e.g., Which city has the highest total revenue?",
)

if question:
    with st.spinner("🤖 Generating SQL with Ollama…"):
        try:
            raw_sql = sql_chain.invoke({"schema": schema, "question": question})

            # Strip markdown fences Ollama sometimes adds despite instructions
            sql_query = raw_sql.strip().removeprefix("```sql").removeprefix("```").removesuffix("```").strip()

            st.subheader("🧠 Generated SQL")
            st.code(sql_query, language="sql")

            st.subheader("📈 Result")
            # Use pandas for a nicer table output
            conn   = sqlite3.connect(DB_FILE)
            result = pd.read_sql_query(sql_query, conn)
            conn.close()

            if result.empty:
                st.info("Query ran successfully but returned no rows.")
            else:
                st.dataframe(result, use_container_width=True)

        except Exception as e:
            st.error(f"❌ Error: {e}")
            st.info(
                "If Ollama is not running, start it with: `ollama serve`\n"
                f"If the model is missing, pull it with: `ollama pull {LLM_MODEL}`"
            )

st.markdown("---")
st.caption(f"Powered by LangChain • Ollama ({LLM_MODEL}) • SQLite • Streamlit")
