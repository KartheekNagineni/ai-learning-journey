import asyncio
from spade.behaviour import CyclicBehaviour, OneShotBehaviour
from .base_bdi_agent import BaseBDIAgent

class SchedulerAgent(BaseBDIAgent):
    def __init__(self, jid, password):
        super().__init__(jid, password)
        self.beliefs = {
            "slots": {"09:00": "available", "10:00": "available", "11:00": "available"},
            "appointments": {}
        }
        self.register_plan("book_appointment", self.book_appointment)
        self.register_plan("resolve_conflict", self.resolve_conflict)

    class BDIBehaviour(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=3)
            if msg and msg.body:
                body = str(msg.body)
                if body.startswith("book_request"):
                    parts = body.split("(")[1].split(")")[0].split(",")
                    pat_id, urgency = int(parts[0]), int(parts[1])
                    self.agent.add_goal("book_appointment", urgency, pat_id, urgency)
                elif body.startswith("conflict_sim"):
                    parts = body.split("(")[1].split(")")[0].split(",")
                    pat1, pat2, slot = int(parts[0]), int(parts[1]), parts[2]
                    self.agent.add_goal("resolve_conflict", 0, pat1, pat2, slot)
                elif body.startswith("conflict_result"):
                    parts = body.split("(")[1].split(")")[0].split(",")
                    winner_id = int(parts[0])
                    slot = parts[1]
                    self.agent.beliefs["appointments"][winner_id] = slot
                    self.agent.beliefs["slots"][slot] = "booked"
                    print(f"Scheduler: Conflict resolved - Patient {winner_id} gets {slot}")
                elif body.startswith("reschedule"):
                    loser_id = int(body.split("(")[1].split(")")[0])
                    self.agent.add_goal("book_appointment", 5, loser_id, 5)

            goal = self.agent.pop_goal()
            if goal:
                _, goal_name, args = goal
                if goal_name in self.agent.plans:
                    await self.agent.execute_plan(goal_name, *args)

    class AutoConflictScenario(OneShotBehaviour):
        async def run(self):
            await asyncio.sleep(8)
            print("\n===== SCENARIO 2: Conflict resolution =====")
            # Patient 1 already booked? We'll just directly create a conflict on a free slot.
            await self.agent.send_xmpp_message(
                "scheduler_agent@localhost",
                "conflict_sim(1,3,10:00)"      # <-- conflict over the free 10:00 slot
            )
            

    async def setup(self):
        self.add_behaviour(self.BDIBehaviour())
        self.add_behaviour(self.AutoConflictScenario())

    async def book_appointment(self, pat_id, urgency):
        for slot, status in self.beliefs["slots"].items():
            if status == "available":
                # Check for conflict (slot already in appointments)
                if slot in self.beliefs["appointments"].values():
                    existing_pat = [k for k,v in self.beliefs["appointments"].items() if v==slot][0]
                    print(f"Scheduler: Conflict at {slot} between {existing_pat} and {pat_id} – asking negotiator")
                    body = f"resolve_conflict({existing_pat},{pat_id},{slot})"
                    await self.send_xmpp_message("negotiator_agent@localhost", body)
                    return
                self.beliefs["appointments"][pat_id] = slot
                self.beliefs["slots"][slot] = "booked"
                print(f"Scheduler: Booked patient {pat_id} at {slot}")
                body = f"scheduled({pat_id},{slot})"
                await self.send_xmpp_message("intake_agent@localhost", body)
                return
        print(f"Scheduler: No available slots for patient {pat_id}")

    async def resolve_conflict(self, pat1, pat2, slot):
        print(f"Scheduler: Conflict at {slot} between {pat1} and {pat2} – asking negotiator")
        body = f"resolve_conflict({pat1},{pat2},{slot})"
        await self.send_xmpp_message("negotiator_agent@localhost", body)