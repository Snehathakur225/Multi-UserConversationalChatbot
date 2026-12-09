# Gemini Chatbot setup (Windows)

## 1. Gemini API key

Google AI Studio par Google account se sign in karke API key banayein: <https://aistudio.google.com/app/apikey>. Free tier par supported models aur usage limits hote hain; quota/model availability account aur region ke hisaab se badal sakti hai. API key ko kisi ke saath share ya GitHub par upload na karein.

## 2. PostgreSQL

Is app ka login aur purani chats PostgreSQL mein save hoti hain. PostgreSQL server install/start karein, `chatbot` naam ka database banayein, phir `.env.example` ki copy `.env` naam se banakar `DATABASE_URL` mein apne PostgreSQL username, password aur database ka naam bharein. PowerShell mein database banana ho to `psql -U postgres` ke baad `CREATE DATABASE chatbot;` chalayein.

## 3. Virtual environment aur packages

Project folder mein PowerShell kholkar chalayein:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

PowerShell activation rok de to sirf isi terminal session ke liye `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` chalakar activate command dobara chalayein.

## 4. Environment file

`.env.example` ko copy karke `.env` banayein. `GOOGLE_API_KEY` mein AI Studio key, aur `DATABASE_URL` mein apne PostgreSQL ki sahi connection string likhein. `GEMINI_MODEL` default `gemini-3.8-flash` hai; model availability aur free quota account ke hisaab se badal sakte hain.

## 5. Login account banana aur app chalana

Pehli baar database mein sample users banane ke liye (file ke andar diye gaye credentials) chalayein:

```powershell
python create_user.py
```

Phir app start karein:

```powershell
python main.py
```

Browser mein <http://127.0.0.1:7860> kholein aur `create_user.py` mein diye gaye username/password se login karein. `create_user.py` dobara chalane par duplicate users ki wajah se error aa sakta hai; users table mein manually naye users add karein ya script ko apne hisaab se edit karein.

## Common errors

- `DATABASE_URL ... set karein`: `.env` project root mein hai aur variable sahi bhara hai, yeh check karein.
- `connection refused`: PostgreSQL service chalu hai aur port/credentials sahi hain, yeh check karein.
- `API key` / `quota` / model error: key sahi paste karein, AI Studio usage limits check karein, aur `GEMINI_MODEL` mein account ke liye available model ID rakhein.
- `ModuleNotFoundError`: `.venv` activate karke `pip install -r requirements.txt` dobara chalayein.
