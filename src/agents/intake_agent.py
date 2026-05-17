import asyncio
from spade.behaviour import CyclicBehaviour, OneShotBehaviour
from .base_bdi_agent import BaseBDIAgent

class IntakeAgent(BaseBDIAgent):
    def __init__(self, jid, password):
        super().__init__(jid, password)
        self.beliefs = {
            "patients": {
                1: {"name": "Alice", "age": 35, "symptoms": "chest pain"},
                2: {"name": "Bob", "age": 40, "symptoms": "headache"},
                3: {"name": "Charlie", "age": 65, "symptoms": "chest pain"}
            }
        }
        self.register_plan("process_patient", self.process_patient)
        self.register_plan("forward_to_scheduler", self.forward_to_scheduler)

    class BDIBehaviour(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=3)
            if msg and msg.body:
                body = str(msg.body)
                if "start_request" in body:
                    try:
                        pat_id = int(body.split("(")[1].split(")")[0])
                        self.agent.add_goal("process_patient", 1, pat_id)
                    except:
                        pass
                elif "triage_result" in body:
                    try:
                        parts = body.split("(")[1].split(")")[0].split(",")
                        pat_id = int(parts[0])
                        urgency = int(parts[1])
                        self.agent.add_goal("forward_to_scheduler", 1, pat_id, urgency)
                    except:
                        pass

            goal = self.agent.pop_goal()
            if goal:
                _, goal_name, args = goal
                if goal_name == "process_patient":
                    await self.agent.execute_plan("process_patient", *args)
                elif goal_name == "forward_to_scheduler":
                    await self.agent.execute_plan("forward_to_scheduler", *args)

    class AutoStartScenario(OneShotBehaviour):
        async def run(self):
            await asyncio.sleep(3)
            print("\n===== SCENARIO 1: Normal scheduling =====")
            self.agent.add_goal("process_patient", 1, 2)

    async def setup(self):
        self.add_behaviour(self.BDIBehaviour())
        self.add_behaviour(self.AutoStartScenario())

    async def process_patient(self, pat_id):
        patient = self.beliefs["patients"].get(pat_id)
        if not patient:
            print(f"Intake: patient {pat_id} not found")
            return
        print(f"Intake: processing patient {pat_id} ({patient['name']})")
        body = f"triage_request({pat_id},{patient['name']},{patient['age']},{patient['symptoms']})"
        await self.send_xmpp_message("triage_agent@localhost", body)

    async def forward_to_scheduler(self, pat_id, urgency):
        """Forward the triage result to the scheduler for booking."""
        print(f"Intake: forwarding patient {pat_id} (urgency {urgency}) to scheduler")
        body = f"book_request({pat_id},{urgency})"
        await self.send_xmpp_message("scheduler_agent@localhost", body)