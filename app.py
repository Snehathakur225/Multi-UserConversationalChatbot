
import streamlit as st

from agent import app
from langchain_core.messages import HumanMessage
from langgraph.types import Command

def extract_text(content):
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        text = ""
        for item in content:
            if isinstance(item, dict):
                text += item.get("text", "")
            elif isinstance(item, str):
                text += item
        return text

    return str(content)


st.set_page_config(
    page_title="ShopEase AI Support",
    page_icon="🛍️"
)

st.title("🛍️ ShopEase AI Customer Support")

st.caption(
    "Powered by Gemini + LangGraph + PDF RAG"
)


# Conversation thread
if "thread_id" not in st.session_state:

    st.session_state.thread_id = "shopease_customer_101"

config = {
    "configurable": {
        "thread_id": st.session_state.thread_id
    }
}


# Customer input
query = st.chat_input(
    "Ask about orders, refunds or company policies..."
)


if query:

    with st.spinner("Gemini is thinking..."):

        result = app.invoke(
            {
                "messages": [HumanMessage(content=query)],
                "approval": ""
            },
            config=config
        )

        st.session_state.result = result
        st.session_state.query = query


# Display result
if "result" in st.session_state:

    result = st.session_state.result

    st.chat_message("user").write(
        st.session_state.query
    )

    # Human approval
    if result.get("__interrupt__"):

        st.warning("Human approval required!")

        col1, col2 = st.columns(2)

        with col1:

            if st.button("Approve"):

                with st.spinner("Submitting approval..."):

                    result = app.invoke(
                        Command(resume="approved"),
                        config=config
                    )

                    st.session_state.result = result

                st.rerun()

        with col2:

            if st.button("Reject"):

                with st.spinner("Submitting rejection..."):

                    result = app.invoke(
                        Command(resume="rejected"),
                        config=config
                    )

                    st.session_state.result = result

                st.rerun()

    else:

        answer = result["messages"][-1].content

        st.chat_message("assistant").write(answer)
