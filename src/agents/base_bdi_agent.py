import aioxmpp
from spade.agent import Agent

class BaseBDIAgent(Agent):
    def __init__(self, jid, password):
        super().__init__(jid, password)
        self.beliefs = {}
        self.goals = []
        self.plans = {}

    def add_goal(self, goal_name, priority, *args):
        self.goals.append((priority, goal_name, args))
        self.goals.sort(key=lambda x: x[0])

    def pop_goal(self):
        if self.goals:
            return self.goals.pop(0)
        return None

    def register_plan(self, goal_name, plan_func):
        self.plans[goal_name] = plan_func

    async def execute_plan(self, goal_name, *args):
        if goal_name in self.plans:
            await self.plans[goal_name](*args)

    async def send_xmpp_message(self, to_jid, body):
        """Send a chat message using aioxmpp directly (bypasses SPADE's Message)."""
        msg = aioxmpp.Message(
            to=aioxmpp.JID.fromstr(to_jid),
            type_=aioxmpp.MessageType.CHAT,
        )
        msg.body[None] = body   # set body with language None
        await self.client.send(msg)