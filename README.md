# Healthcare MAS – Manual BDI Implementation

## Agents
- **IntakeAgent** – patient registration, forwards for triage.
- **TriageAgent** – symptom‑based urgency assessment.
- **SchedulerAgent** – appointment booking, conflict detection.
- **NegotiatorAgent** – resolves double‑booking by urgency.

## BDI Reasoning (Beliefs, Goals, Plans)
- **Beliefs:** Python dictionaries (`self.beliefs`) storing patient data, slots, urgencies.
- **Goals:** Priority queue (`self.goals`) where lower number = higher urgency.
- **Plans:** Python methods bound to goal names via `register_plan`.

## Scenarios
1. **Normal scheduling** – patient 2 (headache → urgency 2) gets an available slot.
2. **Conflict resolution** – two urgent patients (1 & 3, chest pain → urgency 5) compete for the same time slot; the negotiator picks the winner and reschedules the loser.

## How to Run
1. Start Openfire (XMPP server on localhost:5222) with the four accounts.
2. `pip install -r requirements.txt`
3. `python src/main.py`
4. Observe console output – beliefs updated, goals selected, plans executed, agents communicate.
