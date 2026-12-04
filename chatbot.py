import os
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from ddgs import DDGS

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    try:
        api_key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        api_key = None

MODEL = "gemini-3.5-flash"

st.set_page_config(page_title="World Info Chatbot", page_icon="🌍")
st.title("🌍 World Information Chatbot")
st.caption("Kisi bhi topic par sawal poochein. Jawab internet se research karke milega.")

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("Options")
    if st.button("🗑️ New chat"):
        st.session_state.messages = []
        st.rerun()


def web_search(query, n=6):
    """DuckDuckGo se free web search. Fail ho to khali list."""
    try:
        return DDGS().text(query, max_results=n) or []
    except Exception:
        return []


for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

question = st.chat_input("Ask anything...")

if question:
    if not api_key:
        st.error("API key nahi mili. .env file check karein.")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching the web..."):
            try:
                results = web_search(question)

                # Search ke nateeje sirf is sawal ke saath AI ko bhejna
                if results:
                    context = "\n\n".join(
                        f"[{i}] {r.get('title', '')}\n{r.get('body', '')}\nURL: {r.get('href', '')}"
                        for i, r in enumerate(results, 1)
                    )
                    final_question = (
                        f"Question: {question}\n\n"
                        f"Web search results:\n{context}\n\n"
                        "Answer the question using these results where relevant. "
                        "Mention the source numbers like [1], [2] next to facts you "
                        "take from them. If the results are not relevant, say so "
                        "and answer from your general knowledge."
                    )
                else:
                    final_question = (
                        f"{question}\n\n(Web search returned nothing, so answer "
                        "from your general knowledge and say that it may not be "
                        "fully up to date.)"
                    )

                history = st.session_state.messages[:-1]
                contents = [
                    types.Content(
                        role="user" if m["role"] == "user" else "model",
                        parts=[types.Part(text=m["content"])],
                    )
                    for m in history
                ]
                contents.append(
                    types.Content(role="user", parts=[types.Part(text=final_question)])
                )

                client = genai.Client(api_key=api_key)
                response = client.models.generate_content(
                    model=MODEL,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=(
                            "You are a helpful assistant that answers questions "
                            "about any topic in the world. Reply in the same "
                            "language the user writes in. Be clear and accurate, "
                            "and do not invent facts or links."
                        ),
                    ),
                )

                answer = response.text

                if results:
                    answer += "\n\n**Sources:**\n"
                    for i, r in enumerate(results, 1):
                        answer += f"{i}. [{r.get('title', 'Link')}]({r.get('href', '')})\n"

                st.markdown(answer)
                st.session_state.messages.append(
                    {"role": "assistant", "content": answer}
                )

            except Exception as e:
                st.error(f"Error: {e}")