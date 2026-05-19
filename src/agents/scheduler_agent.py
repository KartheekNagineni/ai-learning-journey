import asyncio
from spade.behaviour import CyclicBehaviour, OneShotBehaviour
from .base_bdi_agent import BaseBDIAgent

class SchedulerAgent(BaseBDIAgent):
    def __init__(self, jid, password):
        super().__init__(jid, password)
        self.beliefs = {
            "slots": {"09:00": "available", "10:00": "available", "11:00": "available"},
            "appointments": {},
            "urgencies": {},
            "deferred": []
        }
        self.register_plan("book_appointment", self.book_appointment)
        self.register_plan("bump_low_priority", self.bump_low_priority)
        self.register_plan("reschedule_patient", self.reschedule_patient)

    class BDIBehaviour(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=3)
            if msg and msg.body:
                body = str(msg.body)
                if body.startswith("book_request"):
                    parts = body.split("(")[1].split(")")[0].split(",")
                    pat_id, urgency = int(parts[0]), int(parts[1])
                    self.agent.add_goal("book_appointment", urgency, pat_id, urgency)

            # Process all pending goals
            while True:
                goal = self.agent.pop_goal()
                if goal is None:
                    break
                _, goal_name, args = goal
                if goal_name in self.agent.plans:
                    await self.agent.execute_plan(goal_name, *args)

    class AutoConflictScenario(OneShotBehaviour):
        async def run(self):
            await asyncio.sleep(8)
            print("\n===== SCENARIO 2: Bump and reschedule (non‑trivial decision) =====")
            print("Scheduler: Booking patient 3 (Charlie, urgency 3)…")
            self.agent.add_goal("book_appointment", 3, 3, 3)
            await asyncio.sleep(2)
            print("Scheduler: Booking patient 4 (Dummy, urgency 2)…")
            self.agent.add_goal("book_appointment", 2, 4, 2)
            await asyncio.sleep(2)
            # Now all three slots are full (09:00 Bob, 10:00 Charlie, 11:00 Dummy)
            self.agent.add_goal("book_appointment", 5, 1, 5)   # Alice urgent

    async def setup(self):
        self.add_behaviour(self.BDIBehaviour())
        self.add_behaviour(self.AutoConflictScenario())

    async def book_appointment(self, pat_id, urgency):
        for slot, status in self.beliefs["slots"].items():
            if status == "available":
                self.beliefs["appointments"][pat_id] = slot
                self.beliefs["slots"][slot] = "booked"
                self.beliefs["urgencies"][pat_id] = urgency
                print(f"Scheduler: Booked patient {pat_id} at {slot}")
                await self.send_xmpp_message("intake_agent@localhost", f"scheduled({pat_id},{slot})")
                return
        print(f"Scheduler: No free slots for patient {pat_id} (urgency {urgency})")
        self.add_goal("bump_low_priority", 0, pat_id, urgency)

    async def bump_low_priority(self, new_pat, new_urgency):
        if not self.beliefs["appointments"]:
            print("Scheduler: No appointments to bump – cannot book.")
            return
        lowest_pat = None
        lowest_urgency = float('inf')
        for pat in self.beliefs["appointments"]:
            urg = self.beliefs["urgencies"].get(pat, 0)
            if urg < lowest_urgency:
                lowest_urgency = urg
                lowest_pat = pat
        if lowest_pat is None or new_urgency <= lowest_urgency:
            print(f"Scheduler: New patient {new_pat} (urg {new_urgency}) not more urgent "
                  f"than lowest (pat {lowest_pat}, urg {lowest_urgency}). Rejected.")
            return

        slot = self.beliefs["appointments"].pop(lowest_pat)
        self.beliefs["slots"][slot] = "available"
        print(f"Scheduler: Bumped patient {lowest_pat} (urg {lowest_urgency}) from {slot}")

        self.beliefs["appointments"][new_pat] = slot
        self.beliefs["slots"][slot] = "booked"
        self.beliefs["urgencies"][new_pat] = new_urgency
        print(f"Scheduler: Booked urgent patient {new_pat} at {slot}")
        await self.send_xmpp_message("intake_agent@localhost", f"scheduled({new_pat},{slot})")

        # 🔥 Add an extra slot to reschedule the bumped patient
        new_slot = "12:00"
        if new_slot not in self.beliefs["slots"]:
            self.beliefs["slots"][new_slot] = "available"
            print(f"Scheduler: Added extra slot {new_slot} to accommodate bumped patient")

        self.add_goal("reschedule_patient", 0, lowest_pat, lowest_urgency)

    async def reschedule_patient(self, pat_id, urgency):
        print(f"Scheduler: Trying to reschedule bumped patient {pat_id} (urg {urgency})")
        await self.book_appointment(pat_id, urgency)
        if pat_id not in self.beliefs["appointments"]:
            self.beliefs["deferred"].append(pat_id)
            print(f"Scheduler: No free slots for bumped patient {pat_id} – added to deferred list")
