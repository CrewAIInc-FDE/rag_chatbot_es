from pathlib import Path

from crewai import LLM, Agent

from policy_rag_chat_flow.tools import PolicyVectorSearchTool
from policy_rag_chat_flow.types import Message

_SKILLS_DIR = Path(__file__).resolve().parent.parent / "skills"


class PolicyRagAgent:
    """Conversational RAG agent over the policy vector store."""

    def __init__(self) -> None:
        self._agent = Agent(
            role="Asistente conversacional de políticas",
            goal=(
                "Answer user questions about company policies accurately, "
                "grounding every answer in passages retrieved from the policy "
                "vector store while keeping a clear, helpful conversation."
            ),
            backstory=(
                "You help customers and support teams understand synthetic "
                "e-commerce policies. You make your research visible, ground "
                "every claim in retrieved policy passages, keep prior turns in "
                "mind, and follow the policy conversation and search playbook."
            ),
            tools=[PolicyVectorSearchTool()],
            skills=[str(_SKILLS_DIR)],
            llm=LLM(model="anthropic/claude-haiku-4-5", stream=True),
            verbose=False,
        )

    @staticmethod
    def _build_prompt(messages: list[Message]) -> str:
        history = "\n".join(f"{m.role}: {m.content}" for m in messages[:-1])
        question = messages[-1].content
        return (
            "Here is the conversation so far:\n"
            f"{history}\n\n"
            "Now answer the latest user message, taking the conversation "
            f"into account:\n{question}\n\n"
        )

    def answer(self, messages: list[Message]) -> str:
        """Answer the latest message given the full conversation history."""
        result = self._agent.kickoff(self._build_prompt(messages))
        return result.raw
