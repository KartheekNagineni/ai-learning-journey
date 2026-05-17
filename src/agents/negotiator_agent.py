from spade.behaviour import CyclicBehaviour
from .base_bdi_agent import BaseBDIAgent

class NegotiatorAgent(BaseBDIAgent):
    def __init__(self, jid, password):
        super().__init__(jid, password)
        self.beliefs = {"urgencies": {}}
        self.register_plan("resolve", self.resolve)

    class BDIBehaviour(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=3)
            if msg and msg.body and "resolve_conflict" in str(msg.body):
                try:
                    content = str(msg.body).split("(")[1].split(")")[0]
                    parts = content.split(",")
                    pat1, pat2, slot = int(parts[0]), int(parts[1]), parts[2]
                    u1 = 5 if pat1 in [1,3] else 2
                    u2 = 5 if pat2 in [1,3] else 2
                    self.agent.beliefs["urgencies"][pat1] = u1
                    self.agent.beliefs["urgencies"][pat2] = u2
                    self.agent.add_goal("resolve", 0, pat1, pat2, slot)
                except:
                    pass

            goal = self.agent.pop_goal()
            if goal:
                _, goal_name, args = goal
                if goal_name == "resolve":
                    await self.agent.execute_plan("resolve", *args)

    async def setup(self):
        self.add_behaviour(self.BDIBehaviour())

    async def resolve(self, pat1, pat2, slot):
        u1 = self.beliefs["urgencies"].get(pat1, 0)
        u2 = self.beliefs["urgencies"].get(pat2, 0)
        print(f"Negotiator: resolving – Patient {pat1} (urg {u1}) vs Patient {pat2} (urg {u2})")
        if u1 > u2:
            winner, loser = pat1, pat2
        elif u2 > u1:
            winner, loser = pat2, pat1
        else:
            winner, loser = pat1, pat2   # tie: pat1 wins by default
        print(f"Negotiator: Winner = {winner}, Loser = {loser}")
        # Use the safe send method (aioxmpp.Message, not SPADE's Message)
        await self.send_xmpp_message(
            "scheduler_agent@localhost",
            f"conflict_result({winner},{slot})"
        )
        await self.send_xmpp_message(
            "scheduler_agent@localhost",
            f"reschedule({loser})"
        )