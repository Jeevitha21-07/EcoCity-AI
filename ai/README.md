# Generative AI Prompt Library

- `prompts.py` defines centralized system/user prompt templates for:
  1. Role- & context-based AI Waste Management Chatbot
  2. Live-data-grounded AI Sustainability Report Generator
  3. Contamination-aware AI Recycling Recommendation Generator
- Runtime execution and fallback logic live in `backend/app/ai/service.py`.
- API keys (`OPENAI_API_KEY`, `GEMINI_API_KEY`) must only be set in backend `.env`.
