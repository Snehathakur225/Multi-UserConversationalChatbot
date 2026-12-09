import gradio as gr
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import create_agent
from langgraph.checkpoint.postgres import PostgresSaver
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage,AIMessage
import psycopg
import os
from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
import uuid

load_dotenv()
DATABASE_URL=os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL .env file mein set karein")
if not os.getenv("GOOGLE_API_KEY") and not os.getenv("GEMINI_API_KEY"):
    raise RuntimeError(".env file mein GOOGLE_API_KEY ya GEMINI_API_KEY set karein")
pool = ConnectionPool(conninfo=DATABASE_URL,min_size=1,max_size=10,
                      kwargs={"autocommit": True,"row_factory": dict_row})
pool.wait()

def initialize_database():
    with pool.connection() as conn:
        # conn.execute("CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY,username VARCHAR(100) UNIQUE NOT NULL,password TEXT NOT NULL)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_threads (
                thread_id VARCHAR(100) PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                title TEXT DEFAULT 'New conversation',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
initialize_database()

def authenticate(username,password):
    with pool.connection() as conn:
        user=conn.execute("select * from users where username=%s and password=%s",(username,password)).fetchone()
    if not user:
        return False
    else:
        return True

def get_user_id(username):
    with pool.connection() as conn:
        user = conn.execute("SELECT id FROM users WHERE username = %s",(username,)).fetchone()
    if not user:
        raise PermissionError("User not found")
    return user["id"]

def create_conversation(user_id):
    thread_id = str(uuid.uuid4())
    with pool.connection() as conn:
        conn.execute("INSERT INTO chat_threads (thread_id, user_id, title) VALUES (%s, %s, %s)",
                     (thread_id, user_id, "New conversation"))
    return thread_id

def get_user_conversations(user_id):
    with pool.connection() as conn:
        rows = conn.execute("SELECT thread_id, title FROM chat_threads WHERE user_id = %s ORDER BY created_at DESC",
            (user_id,)).fetchall()
    return [(row["title"], row["thread_id"]) for row in rows]

def intialize_session(request:gr.Request):
    user_id=get_user_id(request.username)
    thread_id=create_conversation(user_id)
    conversations=get_user_conversations(user_id)
    return thread_id,gr.update(choices=conversations,value=thread_id)

# agent creation
checkpointer = PostgresSaver(pool)
checkpointer.setup()

llm = ChatGoogleGenerativeAI(
    model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
    temperature=0.7,
)
agent = create_agent(model=llm,tools=[],system_prompt=(
        "You are a helpful AI teaching assistant. "
        "Answer questions clearly and provide examples."
    ),
    checkpointer=checkpointer
)
#end agent creation
# sending question to chatbot and fetching response
def update_conversation_title(thread_id,user_id,message):
    title = message.strip().replace("\n", " ")[:40]
    with pool.connection() as conn:
        conn.execute("UPDATE chat_threads SET title = %s WHERE thread_id = %s AND user_id = %s AND title = 'New conversation'",
            (title, thread_id, user_id))

def chatbot_response(user_message,chat_history,thread_id,request: gr.Request):
    user_id = get_user_id(request.username)
    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }
    response = agent.invoke({
            "messages": [{"role": "user","content": user_message}]},config=config)
    answer = response["messages"][-1].content

    update_conversation_title(thread_id,user_id,user_message)

    chat_history = chat_history or []
    chat_history.append({"role": "user","content": user_message})
    chat_history.append({"role": "assistant","content": answer})
    conversations = get_user_conversations(user_id)
    return ("",chat_history,gr.update(choices=conversations,value=thread_id))


def newchat(request: gr.Request):
    user_id = get_user_id(request.username)
    thread_id = create_conversation(user_id)
    conversations = get_user_conversations(user_id)
    return ([],thread_id,gr.update(choices=conversations,value=thread_id))
#end

#load previous conversations
def load_conversation(thread_id,request: gr.Request):
    if not thread_id:
        return [], thread_id
    user_id = get_user_id(request.username)
    config = {"configurable": {
            "thread_id": thread_id   }}
    state = agent.get_state(config)
    messages = state.values.get("messages", [])
    chat_history = []
    for message in messages:
        if isinstance(message, HumanMessage):
            chat_history.append({"role": "user","content": message.content})
        elif isinstance(message, AIMessage):
            chat_history.append({"role": "assistant","content": message.content})
    return chat_history, thread_id

#end
with gr.Blocks(title="Multi User AI Chatbot") as demo:
    gr.Markdown("# Multi User Conversational AI Chatbot")
    thread_state = gr.State()
    with gr.Row():
        conversation_dropdown = gr.Dropdown(label="Your Conversations", choices=[], interactive=True)
        new_chat_button = gr.Button("New Chat", variant="primary")
    chatbot = gr.Chatbot(height=450, label="AI Assistant")
    user_input = gr.Textbox(placeholder="Ask something...", label="Your message")
    send_button = gr.Button("Send", variant="primary")
    demo.load(fn=intialize_session,inputs=[],outputs=[thread_state,conversation_dropdown])
    send_button.click(fn=chatbot_response, inputs=[user_input, chatbot, thread_state],
                      outputs=[user_input, chatbot, conversation_dropdown])
    user_input.submit(fn=chatbot_response, inputs=[user_input, chatbot, thread_state],
                      outputs=[user_input, chatbot, conversation_dropdown])
    new_chat_button.click(fn=newchat,inputs=[],outputs=[chatbot,thread_state,conversation_dropdown])

    conversation_dropdown.change(fn=load_conversation,inputs=[conversation_dropdown],
        outputs=[chatbot,thread_state])


demo.launch(auth=authenticate,server_name="127.0.0.1",server_port=7860)
