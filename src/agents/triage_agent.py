from spade.behaviour import CyclicBehaviour
from .base_bdi_agent import BaseBDIAgent

class TriageAgent(BaseBDIAgent):
    def __init__(self, jid, password):
        super().__init__(jid, password)
        self.beliefs = {"rules": {"chest pain": 5, "headache": 2, "default": 3}}
        self.register_plan("evaluate_urgency", self.evaluate_urgency)

    class BDIBehaviour(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=3)
            if msg and msg.body and "triage_request" in str(msg.body):
                try:
                    content = str(msg.body).split("(")[1].split(")")[0]
                    parts = content.split(",")
                    pat_id = int(parts[0])
                    symptoms = parts[3]
                    self.agent.add_goal("evaluate_urgency", 1, pat_id, symptoms)
                except:
                    pass

            goal = self.agent.pop_goal()
            if goal:
                _, goal_name, args = goal
                if goal_name == "evaluate_urgency":
                    await self.agent.execute_plan("evaluate_urgency", *args)

    async def setup(self):
        self.add_behaviour(self.BDIBehaviour())

    async def evaluate_urgency(self, pat_id, symptoms):
        rules = self.beliefs["rules"]
        urgency = rules.get(symptoms, rules["default"])
        self.beliefs[f"urgency_{pat_id}"] = urgency
        print(f"Triage: Patient {pat_id} urgency {urgency}")
        body = f"triage_result({pat_id},{urgency})"
        await self.send_xmpp_message("intake_agent@localhost", body)