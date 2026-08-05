# PROJECT_SPEC.md

# AXIOM

> AI-powered Multi-Agent Project Planning Assistant

---

# 1. Project Vision

Axiom is an AI-powered platform that transforms a simple project idea into a complete project starting point.

Instead of only chatting with an LLM, Axiom coordinates multiple specialized AI agents that collaborate together to generate:

- Research papers
- Relevant datasets (if needed)
- Project roadmap
- Suggested architecture
- Use Case Diagram

The objective is **not** to replace engineers.

The objective is to save hours of research before starting a project.

This project is developed as an MVP in approximately 2–3 weeks while following modern software engineering practices.

---

# 2. Main Objectives

The project has four goals.

1. Learn modern AI engineering.

2. Learn how Multi-Agent Systems work.

3. Learn how to integrate AI into production-ready applications.

4. Build an impressive portfolio project for internship and PFE interviews.

---

# 3. MVP Scope

Version 1 only contains the essential features.

## Authentication

- Email & Password authentication
- User login
- User registration

---

## Landing Page

Contains

- Logo
- Hero section
- Project description
- Get Started button

---

## Dashboard

Contains

- Sidebar
- Conversation history
- New Project button
- Prompt input
- AI response

---

## AI Workflow

The user writes a project idea.

Example

"I want to build an AI platform that detects plant diseases."

Axiom automatically launches multiple AI agents.

---

# 4. Frozen AI Workflow

User Prompt

↓

Knowledge Agent

↓

Dataset Agent (only if required)

↓

Roadmap Agent

↓

System Design Agent

↓

Final Response

---

# 5. AI Agents

## Agent 1 — Knowledge Agent

Responsibility

Searches for:

- Research papers
- Technical documentation
- Existing solutions
- Best practices

Output

Structured research results.

---

## Agent 2 — Dataset Agent

Runs only if the project requires AI training.

Responsibilities

Searches for

- Kaggle datasets
- HuggingFace datasets
- GitHub datasets
- Public datasets

Output

Dataset recommendations.

---

## Agent 3 — Roadmap Agent

Inputs

- User prompt
- Model prediction
- Knowledge Agent output

Responsibilities

Creates

- Roadmap
- Milestones
- Suggested architecture
- Development phases

---

## Agent 4 — System Design Agent

Creates

- Use Case Diagram

Returns

Mermaid syntax that the frontend renders automatically.

---

## Agent 5 — Orchestrator

Built using LangGraph.

Responsibilities

- Starts agents
- Controls execution order
- Collects outputs
- Produces final response

---

# 6. Machine Learning

Only ONE custom ML model will be trained.

Purpose

Estimate

- Project complexity
- Estimated development duration

Example output

Complexity

- Easy
- Medium
- Hard

Estimated Time

- 2 weeks
- 1 month
- 3 months

The Roadmap Agent will use these predictions.

No second ML model will be built.

The LLM is responsible for suggesting the tech stack.

---

# 7. Event-Driven Philosophy (Frozen)

Everything is event-driven.

Agents do not wait until the entire workflow finishes.

Instead, every important step emits an event.

Examples

- Workflow Started
- Knowledge Agent Started
- Paper Found
- Dataset Found
- Roadmap Ready
- Diagram Generated
- Workflow Finished

The frontend receives these events immediately.

This creates a live AI experience.

---

# 8. Response Format

Agents NEVER return Markdown.

Every agent returns structured JSON.

Example

{
    "status": "completed",
    "artifacts": [
        ...
    ]
}

The frontend is responsible for displaying beautiful cards from the JSON.

---

# 9. Frontend

Framework

Next.js

Language

TypeScript

Styling

TailwindCSS

Animations

Framer Motion

State Management

Zustand

API Data Fetching

TanStack Query

Markdown Rendering

React Markdown

Diagram Rendering

Mermaid.js

Icons

Lucide React

---

# 10. Backend

Language

Python

Framework

FastAPI

Agent Orchestration

LangGraph

LLM Framework

LangChain

Validation

Pydantic

Streaming

WebSockets

---

# 11. Database

Database

PostgreSQL

Provider

Supabase

Authentication

Supabase Auth

ORM

SQLModel

---

# 12. UI Design (Frozen)

Theme

Minimal

Premium

Elegant

No AI-slop design.

---

Color Palette

Primary

White

Secondary

Warm Beige

Accent

Light Beige

Text

Pure Black

---

Fonts

Titles

Elegant Italic Serif

Body

Space Grotesk

---

Background

Entire application uses a subtle animated dotted background.

Inspired by ReactBits Pixel Blast.

The animation must remain soft and minimal.

---

# 13. Logo (Frozen)

Axiom uses a custom minimalist logo composed only of horizontal and vertical lines.

The logo is animated during loading.

Animation style

- Slow
- Smooth
- Elegant
- Premium

No spinning.

No bouncing.

No flashy effects.

The animation represents the AI thinking.

This loading animation is used everywhere.

Examples

- Initial page loading
- AI thinking
- History loading
- Authentication loading
- Agent execution

This animation is the visual identity of Axiom.

---

# 14. User Experience

The user should never feel like the application is frozen.

During execution:

- Agents update live.
- Progress streams continuously.
- New artifacts appear immediately.
- The interface remains responsive.

---

# 15. Live Artifacts (Frozen)

Instead of displaying only

"Knowledge Agent is running..."

The interface displays real artifacts as soon as they are discovered.

Examples

Knowledge Agent

✓ Paper Found

✓ Technical Documentation Found

Dataset Agent

✓ Kaggle Dataset Found

Roadmap Agent

✓ Sprint 1 Generated

✓ Architecture Suggested

System Design Agent

✓ Use Case Diagram Generated

The user watches the project being built in real time.

---

# 16. Project Philosophy

Axiom is designed as an MVP.

The focus is:

- Simplicity
- Clean architecture
- Readable code
- Modern AI engineering
- Production-friendly choices

The project intentionally avoids over-engineering.

Every technology included must provide clear value to the MVP.

Whenever multiple solutions exist, the simplest maintainable solution should be preferred.