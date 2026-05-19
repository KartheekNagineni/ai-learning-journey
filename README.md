# Intelligent Healthcare Appointment Scheduling – Multi‑Agent BDI System

A multi‑agent system for healthcare scheduling that reduces waiting times, prioritises urgent cases, and dynamically reallocates resources using **Belief‑Desire‑Intention (BDI)** reasoning.

---

## Agents

| Agent               | Role                                                                 |
|---------------------|----------------------------------------------------------------------|
| **IntakeAgent**     | Registers patients, requests triage, forwards results to scheduler.  |
| **TriageAgent**     | Evaluates symptoms and assigns an urgency level (1–5).               |
| **SchedulerAgent**  | Manages the appointment calendar, books slots, detects conflicts, and performs **bump‑and‑reschedule** when all slots are full and an urgent patient arrives. |
| **NegotiatorAgent** | Resolves double‑booking conflicts (used in earlier versions; kept for extensibility). |

All agents communicate via **FIPA‑ACL messages** over an XMPP server (Openfire).

---

## BDI Reasoning (Beliefs, Goals, Plans)

Each agent uses a **manual BDI implementation** – beliefs are Python dictionaries, goals are priority queues, and plans are async methods.

- **Beliefs**  
  Dynamically updated facts about patients, urgencies, slot availability, and appointments.  
  Example: `self.beliefs["slots"] = {"09:00":"available", ...}`, `self.beliefs["urgencies"] = {1:5, 2:2, ...}`.

- **Goals**  
  Stored as `(priority, goal_name, args)`. Lower numeric priority = more urgent.  
  Examples: `("process_patient", 1, pat_id)`, `("book_appointment", urgency, pat_id, urgency)`, `("bump_low_priority", 0, ...)`.

- **Plans**  
  Async Python methods mapped to goal names (e.g., `process_patient`, `book_appointment`, `bump_low_priority`, `reschedule_patient`).  
  Plans update beliefs, send messages, and may add new goals to continue multi‑step reasoning.

---

## Scenarios

### Scenario 1 – Normal Scheduling
Bob (headache → urgency 2) is processed by intake → triage → scheduler.  
He is successfully booked into the first available slot (`09:00`).  

Demonstrates: basic belief updates, goal selection, plan execution, and agent communication.

### Scenario 2 – Bump & Reschedule (Non‑Trivial Decision Making)
1. Three low‑urgency patients (Bob, Charlie, Dummy) fill all three slots (`09:00`, `10:00`, `11:00`).  
2. An urgent patient (Alice, chest pain → urgency 5) arrives.  
3. The scheduler **detects no free slot** and triggers the **`bump_low_priority` goal**.  
4. It **compares urgencies** (beliefs), identifies the **lowest‑urgency booked patient** (Bob, urg 2).  
5. **Bob is removed** from his slot; Alice is **booked into the freed slot**.  
6. The scheduler **dynamically adds a new slot** (`12:00`) to accommodate the bumped patient.  
7. **Bob is rescheduled** into `12:00`.  

This shows **multi‑step planning, conflicting goals, autonomous decision‑making, and belief‑based reasoning** – fulfilling the non‑trivial decision‑making requirement.

---

## How to Run

1. **Install Openfire** (XMPP server) on Windows.  
2. Create four users in Openfire:  
   - `intake_agent` (pass: `pass1`)  
   - `triage_agent` (pass: `pass2`)  
   - `scheduler_agent` (pass: `pass3`)  
   - `negotiator_agent` (pass: `pass4`)  
3. Install Python dependencies:  
   ```bash
   pip install -r requirements.txt
