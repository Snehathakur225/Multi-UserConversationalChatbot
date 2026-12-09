from dotenv import load_dotenv
import psycopg
import os

load_dotenv()
DATABASE_URL=os.getenv("DATABASE_URL")

def create_data(username,password):
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY,username VARCHAR(100) UNIQUE NOT NULL,password TEXT NOT NULL)")
        conn.execute("insert into users (username,password) values(%s,%s)",(username, password))
        print("User created")

create_data("sneha","abc123#")
create_data("siya","xyz123#")