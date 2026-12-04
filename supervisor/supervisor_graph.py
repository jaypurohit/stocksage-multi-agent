from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, END

from supervisor.state import SupervisorState
from agents.financial_agent import FinancialAgent
from agents.medical_agent import MedicalAgent
from agents.quant_agent import QuantAgent
from shared.llm_utils import extract_text


load_dotenv()


class Supervisor:
    """Collaborative multi-agent orchestrator. A financial question with a ticker
    FANS OUT to both the news agent and the quant agent, then the synthesizer
    merges their outputs into one answer. Medical questions route to one agent."""

    def __init__(self):
        self.specialists = {
            "medical": MedicalAgent(),
            "financial": FinancialAgent(),   # news RAG
            "quant": QuantAgent(),           # computes from gold analytics
        }
        self.router_llm = ChatAnthropic(model="claude-sonnet-5-5", max_tokens=20)
        self.synth_llm = ChatAnthropic(model="claude-sonnet-5-5", max_tokens=3000)  # NEW
        self.graph = self._build()

    # ---------- NODES ----------

    def _route(self, state: SupervisorState) -> SupervisorState:
        # 1) classify domain (medical vs financial) — quant isn't routed directly,
        #    it joins financial as a collaborator.
        options = "\n".join(
            f"- {n}: {a.description}"
            for n, a in self.specialists.items() if n != "quant"
        )
        prompt = (
            f"Route this question to the best domain.\n\n{options}\n\n"
            f"Question: {state['query']}\n\nReply with ONLY the name, one word."
        )
        choice = extract_text(self.router_llm.invoke([("human", prompt)])).strip().lower()
        if choice not in ("medical", "financial"):
            choice = "financial"

        # 2) FAN-OUT: a financial question WITH a ticker goes to BOTH news + quant
        if choice == "financial" and state.get("ticker"):
            route = ["financial", "quant"]
        else:
            route = [choice]

        print(f"🧭 [ROUTE] → {route}")
        return {**state, "route": route}

    def _dispatch(self, state: SupervisorState) -> SupervisorState:
        answers = []
        for name in state["route"]:
            print(f"🔧 [DISPATCH] {name}")
            answers.append(self.specialists[name].answer(state["query"], ticker=state.get("ticker")))
        return {**state, "answers": answers}

    def _synthesize(self, state: SupervisorState) -> SupervisorState:
        answers = state["answers"]
        # one answer → pass through
        if len(answers) == 1:
            return {**state, "final_answer": answers[0]["answer"]}

        # multiple answers → an LLM SYNTHESIZES them into one coherent response.
        # This is the real synthesis: combine news + numbers without repetition,
        # preserving citations.
        print("🧪 [SYNTHESIZE] merging", [a["specialist"] for a in answers])
        parts = "\n\n".join(f"[{a['specialist']} specialist]\n{a['answer']}" for a in answers)
        prompt = (
            "You combine the outputs of specialist agents into ONE coherent answer. "
            "Merge the information below without repeating yourself, keep any citations, "
            "and present a unified response. Do not give investment advice.\n\n"
            f"User question: {state['query']}\n\n"
            f"Specialist outputs:\n{parts}\n\nWrite one combined answer."
        )
        final = extract_text(self.synth_llm.invoke([("human", prompt)]))
        return {**state, "final_answer": final}

    # ---------- WIRING ----------

    def _build(self):
        g = StateGraph(SupervisorState)
        g.add_node("route", self._route)
        g.add_node("dispatch", self._dispatch)
        g.add_node("synthesize", self._synthesize)
        g.set_entry_point("route")
        g.add_edge("route", "dispatch")
        g.add_edge("dispatch", "synthesize")
        g.add_edge("synthesize", END)
        return g.compile()

    def answer(self, query, ticker=None):
        initial = {"query": query, "route": [], "ticker": ticker, "answers": [], "final_answer": ""}
        final = self.graph.invoke(initial)
        return final["final_answer"], final["answers"]

if __name__ == "__main__":
    sup = Supervisor()

    tests = [
        ("What's the full picture on NVDA — news and the numbers?", "NVDA"),  # FAN-OUT
        ("What are common treatments for type 2 diabetes?", None),            # medical, route-to-one
    ]
    for q, t in tests:
        print("=" * 70, "\nQ:", q)
        ans, answers = sup.answer(q, ticker=t)
        print("\nFINAL:\n", ans, "\n")