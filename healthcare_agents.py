import asyncio
from spade.agent import Agent
from spade.behaviour import CyclicBehaviour, OneShotBehaviour
from spade.message import Message


class TriageAgent(Agent):
    class ReceiveBehaviour(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=20)
            if msg:
                print("\n[Triage] Received:", msg.body)

                data = msg.body.lower()

                if "chest pain" in data or "severe" in data:
                    priority = "EMERGENCY"
                elif "fever" in data:
                    priority = "URGENT"
                else:
                    priority = "NORMAL"

                print("[Triage] Decision:", priority)

                reply = msg.make_reply()
                reply.body = f"Priority: {priority}"
                await self.send(reply)

    async def setup(self):
        print("[Triage] Agent started")
        self.add_behaviour(self.ReceiveBehaviour())


class IntakeAgent(Agent):
    class SendBehaviour(OneShotBehaviour):
        async def run(self):
            msg = Message(to="triageagent@conversations.im")
            msg.body = "Patient: high fever and severe chest pain"

            print("\n[Intake] Sending:", msg.body)
            await self.send(msg)

            reply = await self.receive(timeout=20)
            if reply:
                print("[Intake] Received:", reply.body)

    async def setup(self):
        print("[Intake] Agent started")
        self.add_behaviour(self.SendBehaviour())


async def main():
    triage = TriageAgent("triageagent@conversations.im", "Mains@123")
    intake = IntakeAgent("intakeagent@conversations.im", "Mains@123")

    await triage.start()
    await intake.start()

    await asyncio.sleep(20)

    await triage.stop()
    await intake.stop()


if __name__ == "__main__":
    asyncio.run(main())