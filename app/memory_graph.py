
import sqlite3
from pathlib import Path
from threading import Lock
from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver

from app.agent import new_conversation, chat_turn


# Information LangGraph will save for each conversation.
class ConversationState(TypedDict):
    question: str
    answer: str
    history: list[dict[str, str]]


def answer_question(state: ConversationState) -> dict:
    """Run our existing Qwen3 agent with previous history."""

    previous = state.get("history", [])

    # Rebuild the agent's messages using earlier turns.
    messages = new_conversation() + previous.copy()

    # Reuse the existing Jira-aware agent.
    answer = chat_turn(messages, state["question"])

    # Save only plain user/assistant messages.
    # The next question can refer to previous answers.
    history = previous + [
        {"role": "user", "content": state["question"]},
        {"role": "assistant", "content": answer},
    ]

    # Limit saved history for our small local model.
    return {
        "answer": answer,
        "history": history[-20:],
    }


# Create our first graph.
builder = StateGraph(ConversationState)

builder.add_node("answer_question", answer_question)
builder.add_edge(START, "answer_question")
builder.add_edge("answer_question", END)


# Keep the conversation checkpoints in local SQLite.
db_path = Path(".local/conversations.db")
db_path.parent.mkdir(parents=True, exist_ok=True)

connection = sqlite3.connect(
    db_path,
    check_same_thread=False,
)

checkpointer = SqliteSaver(connection)
graph = builder.compile(checkpointer=checkpointer)

# Serialize graph execution for this local learning project.
# This also avoids overlapping requests using one connection.
graph_lock = Lock()


def ask_with_memory(question: str, thread_id: str) -> dict:
    """Ask a question and continue the selected conversation."""

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    with graph_lock:
        result = graph.invoke(
            {"question": question},
            config=config,
        )

    return {
        "thread_id": thread_id,
        "answer": result["answer"],
        "messages_remembered": len(result["history"]),
    }
