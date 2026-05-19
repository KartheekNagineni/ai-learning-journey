import sys
if sys.platform == 'win32':
    import asyncio
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import asyncio
import concurrent.futures
from agents.intake_agent import IntakeAgent
from agents.triage_agent import TriageAgent
from agents.scheduler_agent import SchedulerAgent
from agents.negotiator_agent import NegotiatorAgent

async def start_agent(agent):
    result = agent.start()
    if asyncio.iscoroutine(result):
        await result
    elif isinstance(result, concurrent.futures.Future):
        await asyncio.wrap_future(result)

async def stop_agent(agent):
    result = agent.stop()
    if asyncio.iscoroutine(result):
        await result
    elif isinstance(result, concurrent.futures.Future):
        await asyncio.wrap_future(result)

async def main():
    intake = IntakeAgent("intake_agent@localhost", "pass1")
    triage = TriageAgent("triage_agent@localhost", "pass2")
    scheduler = SchedulerAgent("scheduler_agent@localhost", "pass3")
    negotiator = NegotiatorAgent("negotiator_agent@localhost", "pass4")

    await start_agent(intake)
    await start_agent(triage)
    await start_agent(scheduler)
    await start_agent(negotiator)

    print("\n[SYSTEM] All agents started. Scenarios will run automatically...")
    # Wait enough time for both scenarios to complete
    await asyncio.sleep(15)

    print("\n===== FINAL SCHEDULE =====")
    for pat, slot in scheduler.beliefs.get("appointments", {}).items():
        print(f"Patient {pat} -> {slot}")
    for slot, status in scheduler.beliefs.get("slots", {}).items():
        print(f"Slot {slot}: {status}")

    await stop_agent(intake)
    await stop_agent(triage)
    await stop_agent(scheduler)
    await stop_agent(negotiator)

if __name__ == "__main__":
    asyncio.run(main())
