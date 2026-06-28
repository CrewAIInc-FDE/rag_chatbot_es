#!/usr/bin/env python
from crewai.flow import Flow, persist, start

from policy_rag_chat_flow.agents import PolicyRagAgent
from policy_rag_chat_flow.types import Conversation, Message


@persist()
class PolicyRagChatFlow(Flow[Conversation]):
    @start()
    def chat(self):
        self.state.messages.append(self.state.user_message)
        reply = PolicyRagAgent().answer(self.state.messages)
        self.state.messages.append(Message(role="assistant", content=reply))

        return self.state.model_dump()


def kickoff():
    PolicyRagChatFlow().kickoff(
        inputs={
            "user_message": {
                "role": "user",
                "content": "¿Cuántos días tengo para devolver un producto?",
            }
        }
    )


def plot():
    PolicyRagChatFlow().plot()


def run_with_trigger():
    """Run the chat flow (trigger payload is not used here)."""
    kickoff()


if __name__ == "__main__":
    kickoff()
