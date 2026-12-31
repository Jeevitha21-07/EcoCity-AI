"""
Generative AI Service for EcoCity AI:
1. AI Waste Management Chatbot (context-aware & role-based)
2. AI Sustainability Report Generator (built from live DB metrics)
3. AI Recycling Recommendation Generator

Security & Honesty:
- API keys are read ONLY from backend environment variables.
- Never exposed to the frontend.
- Supports OpenAI (`OPENAI_API_KEY`) and Google Gemini (`GEMINI_API_KEY`).
- When no LLM API key is configured (or the external call fails and fallback
  is allowed), returns a clearly labeled Rule-Based Fallback response along
  with any `provider_error` so users always know the true response source.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from app.config import PROJECT_ROOT, settings

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai.prompts import (  # noqa: E402
    CHATBOT_SYSTEM_PROMPT,
    RECOMMENDATION_SYSTEM_PROMPT,
    REPORT_SYSTEM_PROMPT,
    build_recommendation_user_prompt,
    build_report_user_prompt,
)

logger = logging.getLogger("ecocity.ai")


class AIProviderUnavailableError(RuntimeError):
    """Raised when live LLM execution is required (allow_fallback=False) but fails."""


def get_ai_provider_status() -> Dict[str, Any]:
    openai_ok = bool(settings.OPENAI_API_KEY)
    gemini_ok = bool(settings.GEMINI_API_KEY)
    available: List[str] = []
    if openai_ok:
        available.append("openai")
    if gemini_ok:
        available.append("gemini")
    available.append("fallback")

    live_available = (
        (settings.LLM_PROVIDER == "openai" and openai_ok)
        or (settings.LLM_PROVIDER == "gemini" and gemini_ok)
        or (settings.LLM_PROVIDER == "auto" and (openai_ok or gemini_ok))
    )
    if live_available:
        active_mode = "live_llm"
        notice = "Live LLM provider configured server-side. Rule-based fallback remains available on errors."
    else:
        active_mode = "rule_based_fallback"
        notice = (
            "No live LLM API key configured (OPENAI_API_KEY / GEMINI_API_KEY). "
            "Responses are served by the clearly labeled Rule-Based Fallback engine grounded in live DB data."
        )

    return {
        "preferred_provider": settings.LLM_PROVIDER,
        "active_mode": active_mode,
        "openai_configured": openai_ok,
        "openai_model": settings.OPENAI_MODEL,
        "gemini_configured": gemini_ok,
        "gemini_model": settings.GEMINI_MODEL,
        "available_providers": available,
        "notice": notice,
    }


RECOMMENDATION_KNOWLEDGE: Dict[str, Dict[str, Any]] = {
    "Plastic": {
        "is_recyclable": True,
        "base_yield": 0.80,
        "co2_factor": 1.45,
        "facility_type": "Materials Recovery Facility (MRF) & Polymer Reclaimer",
        "primary_method": "Resin sorting (PET/HDPE/PP), hot wash decontamination, flaking, and mechanical pelletizing.",
        "sorting_steps": [
            "Separate rigid containers (#1 PET, #2 HDPE, #5 PP) from soft film plastics.",
            "Empty liquids and rinse food residue to keep contamination below 10%.",
            "Remove non-recyclable shrink sleeves and compress/bale by polymer type.",
            "Direct heavily soiled or multi-layer films to chemical recovery or energy recovery.",
        ],
        "hazard_notes": [
            "Avoid mixing PVC (#3) with PET batches—it ruins thermal reprocessing.",
            "Do not bale pressurized aerosol cans alongside plastics.",
        ],
    },
    "Paper": {
        "is_recyclable": True,
        "base_yield": 0.86,
        "co2_factor": 0.92,
        "facility_type": "Paper Sorting Hub & De-inking Pulping Mill",
        "primary_method": "Dry sorting, baling, hydro-pulping, de-inking, and fiber sheet remanufacturing.",
        "sorting_steps": [
            "Keep clean office paper, newsprint, and corrugated cardboard completely dry.",
            "Flatten cardboard boxes to optimize vehicle payload capacity.",
            "Remove grease-soaked pizza boxes, waxed cartons, and thermal receipts.",
            "Separate high-grade white ledger paper from mixed paper for higher market value.",
        ],
        "hazard_notes": [
            "Moisture above 15% promotes mold and drastically lowers fiber quality.",
            "Prevent glass shards or food grease from contaminating paper bales.",
        ],
    },
    "Metal": {
        "is_recyclable": True,
        "base_yield": 0.92,
        "co2_factor": 4.20,
        "facility_type": "Scrap Metal Aggregation Yard & Certified Smelter",
        "primary_method": "Magnetic/eddy-current separation, shredding, and closed-loop remelting.",
        "sorting_steps": [
            "Separate ferrous metals (steel/iron) using overhead magnets.",
            "Isolate high-value non-ferrous metals (aluminum cans, copper wiring, brass).",
            "Drain residual oils or paints from industrial metal drums.",
            "Compact clean aluminum and steel cans to minimize transport emissions.",
        ],
        "hazard_notes": [
            "Watch for sharp sheared edges—require puncture-resistant PPE.",
            "Remove lithium-ion batteries embedded in scrap assemblies prior to shredding.",
        ],
    },
    "Glass": {
        "is_recyclable": True,
        "base_yield": 0.88,
        "co2_factor": 0.31,
        "facility_type": "Glass Beneficiation & Cullet Remelting Plant",
        "primary_method": "Optical color sorting, crushing into clean cullet, and furnace remelting.",
        "sorting_steps": [
            "Sort container glass by color: clear (flint), green, and amber.",
            "Rinse beverage bottles and remove metal caps/corks.",
            "Exclude window glass, mirrors, Pyrex, ceramics, and light bulbs.",
            "Store in lined bunkers to prevent breakage dust and cross-contamination.",
        ],
        "hazard_notes": [
            "Ceramic fragments melt at higher temperatures and cause defects in new bottles.",
            "Handle broken cullet with cut-resistant gloves and eye protection.",
        ],
    },
    "Organic": {
        "is_recyclable": True,
        "base_yield": 0.78,
        "co2_factor": 0.52,
        "facility_type": "Aerobic Composting Facility / Anaerobic Digester",
        "primary_method": "Shredding, C:N balancing, controlled composting or biogas anaerobic digestion.",
        "sorting_steps": [
            "Segregate kitchen/food scraps from plastics, stickers, and cutlery at source.",
            "Blend nitrogen-rich food waste with carbon-rich dry leaves/wood chips (target 30:1 C:N).",
            "Monitor moisture (50–60%) and turn windrows regularly to sustain aerobic microbes.",
            "For high-volume wet slurry, prioritize anaerobic digestion to capture methane biogas.",
        ],
        "hazard_notes": [
            "Poor aeration triggers anaerobic odors and methane emissions.",
            "Exclude heavy metals, treated timber, and chemical wastes from compost feedstock.",
        ],
    },
    "Electronic": {
        "is_recyclable": True,
        "base_yield": 0.68,
        "co2_factor": 2.90,
        "facility_type": "Authorized E-Waste Dismantling & Hydrometallurgical Recycler",
        "primary_method": "Manual depollution, battery isolation, PCB shredding, and precious-metal recovery.",
        "sorting_steps": [
            "Verify data sanitization/wiping for laptops, servers, and smartphones.",
            "Separate intact reusable electronics for refurbishment before dismantling.",
            "Manually extract lithium-ion batteries, CRT glass, and toner cartridges.",
            "Package circuit boards and cabling securely for authorized e-waste processors.",
        ],
        "hazard_notes": [
            "Hazardous lead, mercury, and brominated flame retardants require certified handling.",
            "Damaged lithium-ion batteries carry thermal runaway/fire risk—isolate in fire-safe drums.",
        ],
    },
    "General Waste": {
        "is_recyclable": False,
        "base_yield": 0.14,
        "co2_factor": 0.08,
        "facility_type": "Transfer Station / Waste-to-Energy (WtE) or Engineered Landfill",
        "primary_method": "Pre-disposal recovery screening followed by thermal energy recovery or sanitary landfilling.",
        "sorting_steps": [
            "Conduct a quick manual/magnetic pre-screen to pull missed metals and rigid plastics.",
            "Verify no hazardous chemicals, medical waste, or batteries are present.",
            "Compact residual non-recyclable waste to reduce haulage trips.",
            "Log waste source zones to target future source-segregation campaigns.",
        ],
        "hazard_notes": [
            "High landfill diversion of organics is vital to curb leachate and methane.",
            "Treat high-contamination mixed loads (>45%) as residual waste.",
        ],
    },
}


def _call_llm(
    system_prompt: str,
    user_prompt: str,
    history: Optional[List[Dict[str, str]]] = None,
    requested_provider: str = "auto",
    allow_fallback: bool = True,
) -> Tuple[Optional[str], str, Optional[str]]:
    """
    Attempts a real LLM call using OpenAI or Gemini.
    Returns (text_or_none, provider_label, error_or_none).
    """
    req = (requested_provider or "auto").lower()
    if req == "fallback":
        return None, "Rule-Based Fallback (Selected by User)", None

    pref = req if req in ("openai", "gemini") else settings.LLM_PROVIDER
    errors: List[str] = []

    if pref == "openai" and not settings.OPENAI_API_KEY:
        errors.append("OpenAI requested but OPENAI_API_KEY is not configured in the backend environment.")
    if pref == "gemini" and not settings.GEMINI_API_KEY:
        errors.append("Gemini requested but GEMINI_API_KEY is not configured in the backend environment.")

    # Attempt OpenAI
    if pref in ("auto", "openai") and settings.OPENAI_API_KEY:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
            if history:
                for msg in history[-8:]:
                    messages.append({"role": msg["role"], "content": msg["content"]})
            messages.append({"role": "user", "content": user_prompt})
            resp = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=messages,
                temperature=0.3,
                max_tokens=1200,
            )
            content = resp.choices[0].message.content
            if content:
                return content.strip(), f"OpenAI ({settings.OPENAI_MODEL})", None
            errors.append("OpenAI returned an empty response.")
        except Exception as exc:
            msg = f"OpenAI error: {exc}"
            logger.warning(msg)
            errors.append(msg)

    # Attempt Google Gemini
    if pref in ("auto", "gemini") and settings.GEMINI_API_KEY:
        try:
            from google import genai

            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            history_lines = []
            if history:
                for msg in history[-8:]:
                    role_lbl = "USER" if msg["role"] == "user" else "ASSISTANT"
                    history_lines.append(f"{role_lbl}: {msg['content']}")
            history_block = ("\n".join(history_lines) + "\n") if history_lines else ""
            combined = f"{system_prompt}\n\n{history_block}USER: {user_prompt}"
            resp = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=combined,
            )
            text = getattr(resp, "text", None)
            if text:
                return text.strip(), f"Gemini ({settings.GEMINI_MODEL})", None
            errors.append("Gemini returned an empty response.")
        except Exception as exc:
            msg = f"Gemini error: {exc}"
            logger.warning(msg)
            errors.append(msg)

    error_detail = "; ".join(errors) if errors else None
    if not allow_fallback:
        raise AIProviderUnavailableError(
            error_detail
            or "No live LLM provider is configured. Set OPENAI_API_KEY or GEMINI_API_KEY in the backend .env."
        )

    fallback_label = (
        "Rule-Based Fallback (Provider Error)"
        if error_detail
        else "Rule-Based Fallback (No LLM API Key Configured)"
    )
    return None, fallback_label, error_detail


def generate_chat_reply(
    message: str,
    history: List[Dict[str, str]],
    stats: Dict[str, Any],
    user_role: str,
    provider: str = "auto",
    allow_fallback: bool = True,
) -> Dict[str, Any]:
    context_summary = {
        "total_waste_collected_kg": stats.get("total_waste_collected_kg", 0),
        "total_waste_recycled_kg": stats.get("total_waste_recycled_kg", 0),
        "total_pending_waste_kg": stats.get("total_pending_waste_kg", 0),
        "recycling_percentage": stats.get("recycling_percentage", 0),
        "estimated_co2_saved_kg": stats.get("estimated_co2_saved_kg", 0),
        "category_totals_kg": stats.get("category_totals", {}),
        "total_records": stats.get("total_records", 0),
    }

    system_prompt = CHATBOT_SYSTEM_PROMPT.format(
        user_role=user_role,
        context_json=json.dumps(context_summary, indent=2),
    )

    llm_text, used_provider, provider_error = _call_llm(
        system_prompt=system_prompt,
        user_prompt=message,
        history=history,
        requested_provider=provider,
        allow_fallback=allow_fallback,
    )
    if llm_text:
        return {
            "reply": llm_text,
            "provider": used_provider,
            "is_fallback": False,
            "provider_error": None,
            "context_summary": context_summary,
        }

    # Clearly identified, live-DB-grounded rule-based fallback
    q = message.lower()
    cats = stats.get("category_totals", {})
    total_col = stats.get("total_waste_collected_kg", 0.0)
    total_rec = stats.get("total_waste_recycled_kg", 0.0)
    total_pend = stats.get("total_pending_waste_kg", 0.0)
    rec_pct = stats.get("recycling_percentage", 0.0)

    if any(w in q for w in ("plastic", "pet", "hdpe", "polymer")):
        qty = cats.get("Plastic", 0.0)
        reply = (
            f"**Plastic Waste Recycling Guidance** *(Tailored for {user_role})*\n\n"
            f"- **City Snapshot (DB):** Tracks **{qty:,.1f} kg** of Plastic out of **{total_col:,.1f} kg** total collected.\n"
            "- **Sorting Protocol:** Separate by resin code — prioritize clean **#1 PET** bottles and **#2 HDPE** jugs.\n"
            "- **Contamination Control:** Rinse food/liquid residue and remove shrink-wrap sleeves before baling.\n"
            "- **Processing Route:** Transfer baled rigid plastics to an MRF for shredding, washing, and pelletizing."
        )
    elif any(w in q for w in ("organic", "compost", "food", "bio")):
        qty = cats.get("Organic", 0.0)
        reply = (
            f"**Organic Waste Management Strategy** *(Tailored for {user_role})*\n\n"
            f"- **City Snapshot (DB):** Organic waste represents **{qty:,.1f} kg** in the active database.\n"
            "- **Segregation:** Enforce two-bin wet/dry separation at residential and market sources.\n"
            "- **Treatment Options:** Aerobic windrow composting (30:1 C:N) or anaerobic biogas digestion.\n"
            "- **Impact (Estimated):** Diverting organics avoids landfill methane and leachate costs."
        )
    elif any(w in q for w in ("e-waste", "electronic", "battery", "laptop", "device")):
        qty = cats.get("Electronic", 0.0)
        reply = (
            f"**Electronic Waste (E-Waste) Protocol** *(Tailored for {user_role})*\n\n"
            f"- **City Snapshot (DB):** Tracks **{qty:,.1f} kg** of Electronic waste.\n"
            "- **Compliance:** Route exclusively to **authorized e-waste dismantling facilities**.\n"
            "- **Safety:** Extract lithium-ion batteries before shredding to prevent thermal runaway.\n"
            "- **Recovery Benchmark:** Circuit boards yield copper, gold, and rare metals (~60–75% est. recovery)."
        )
    elif any(w in q for w in ("highest", "potential", "best recycl", "compare", "category")):
        reply = (
            f"**Recycling Potential Ranking (Industry Benchmarks + Live DB Volume)**\n\n"
            f"1. **Metal** (85–95% est.) — DB volume: **{cats.get('Metal', 0):,.1f} kg**\n"
            f"2. **Paper** (80–90% est. if dry) — DB volume: **{cats.get('Paper', 0):,.1f} kg**\n"
            f"3. **Glass** (80–90% est.) — DB volume: **{cats.get('Glass', 0):,.1f} kg**\n"
            f"4. **Organic** (75–90% est. compost/biogas) — DB volume: **{cats.get('Organic', 0):,.1f} kg**\n"
            f"5. **Plastic** (70–85% est. clean PET/HDPE) — DB volume: **{cats.get('Plastic', 0):,.1f} kg**\n"
            f"6. **Electronic** (60–75% est. certified) — DB volume: **{cats.get('Electronic', 0):,.1f} kg**\n"
            f"7. **General Waste** (10–20% est.) — DB volume: **{cats.get('General Waste', 0):,.1f} kg**\n\n"
            f"Current DB recycling rate: **{rec_pct:.2f}%**."
        )
    elif any(w in q for w in ("reduce", "lower", "strategy", "improve", "city", "pending")):
        top_cat = max(cats, key=cats.get) if cats else "Organic"
        reply = (
            f"**City Waste Reduction Roadmap** *(Tailored for {user_role})*\n\n"
            f"Based on live DB metrics (**{total_col:,.1f} kg** collected | **{total_rec:,.1f} kg** recycled | **{total_pend:,.1f} kg** pending | **{rec_pct:.1f}%** rate):\n"
            f"1. **Target the Largest Stream ({top_cat}):** Focus segregation drives where volume is highest (**{cats.get(top_cat, 0):,.1f} kg**).\n"
            f"2. **Clear Pending Backlog:** Expedite sorting for **{total_pend:,.1f} kg** currently pending.\n"
            "3. **Prioritize High Waste Zones:** Align pickup frequencies with K-Means zone clusters.\n"
            "4. **Reduce Contamination:** Ward-level awareness lifts recoverable yield."
        )
    else:
        reply = (
            f"**EcoCity AI Assistant Summary** *(Role: {user_role})*\n\n"
            f"- **Total Collected (DB):** {total_col:,.2f} kg across {stats.get('total_records', 0)} records\n"
            f"- **Total Recycled / Composted (DB):** {total_rec:,.2f} kg (**{rec_pct:.2f}%**)\n"
            f"- **Pending Processing (DB):** {total_pend:,.2f} kg\n"
            f"- **Est. CO2e Avoided (Calculated):** {stats.get('estimated_co2_saved_kg', 0):,.2f} kg\n\n"
            "Try asking about plastic recycling, organic composting, e-waste compliance, category comparisons, or reducing pending backlog."
        )

    reply += (
        "\n\n> *Source: Built-in Rule-Based Fallback engine using live database metrics. "
        "Configure `OPENAI_API_KEY` or `GEMINI_API_KEY` in backend `.env` to use a live LLM.*"
    )

    return {
        "reply": reply,
        "provider": used_provider,
        "is_fallback": True,
        "provider_error": provider_error,
        "context_summary": context_summary,
    }


def generate_sustainability_report(
    report_title: str,
    report_type: str,
    stats: Dict[str, Any],
    charts: Dict[str, Any],
    user_role: str,
    categories_meta: Optional[List[Dict[str, Any]]] = None,
    provider: str = "auto",
    allow_fallback: bool = True,
) -> Dict[str, Any]:
    metrics_payload = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "stats": {k: v for k, v in stats.items() if k != "recent_activities"},
        "recycling_performance": charts.get("recycling_performance", []),
        "top_zones": sorted(
            charts.get("zone_comparison", []),
            key=lambda z: z.get("total_kg", 0),
            reverse=True,
        )[:5],
        "recent_months": charts.get("monthly_generation", [])[-4:],
        "category_targets": categories_meta or [],
    }

    user_prompt = build_report_user_prompt(report_title, report_type, user_role, metrics_payload)
    llm_text, used_provider, provider_error = _call_llm(
        system_prompt=REPORT_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        requested_provider=provider,
        allow_fallback=allow_fallback,
    )

    total_col = stats.get("total_waste_collected_kg", 0.0)
    total_rec = stats.get("total_waste_recycled_kg", 0.0)
    total_pend = stats.get("total_pending_waste_kg", 0.0)
    rec_pct = stats.get("recycling_percentage", 0.0)
    co2_saved = stats.get("estimated_co2_saved_kg", 0.0)

    summary = (
        f"Collected {total_col:,.1f} kg across {stats.get('total_records', 0)} records; "
        f"recycled/composted {total_rec:,.1f} kg ({rec_pct:.1f}% diversion rate); "
        f"{total_pend:,.1f} kg pending; est. {co2_saved:,.1f} kg CO2e saved."
    )

    if llm_text:
        return {
            "summary": summary,
            "content_markdown": llm_text,
            "provider_used": used_provider,
            "is_fallback": False,
            "provider_error": None,
            "metrics_snapshot": metrics_payload,
        }

    perf_rows = charts.get("recycling_performance", [])
    table_lines = [
        "| Category | Total (kg) | Recycled (kg) | Actual Rate (%) | Target (%) | Gap |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in perf_rows:
        gap = row["actual_rate"] - row["target_rate"]
        gap_str = f"+{gap:.1f}%" if gap >= 0 else f"{gap:.1f}%"
        table_lines.append(
            f"| {row['category']} | {row['total_kg']:,.2f} | {row['recycled_kg']:,.2f} | "
            f"{row['actual_rate']:.2f}% | {row['target_rate']:.1f}% | {gap_str} |"
        )

    zone_lines = [
        f"- **{z['zone']}**: {z['total_kg']:,.2f} kg collected ({z['recycling_rate']:.1f}% recycled)"
        for z in metrics_payload["top_zones"]
    ]
    month_lines = [
        f"- **{m['month']}**: {m['collected_kg']:,.2f} kg collected | "
        f"{m['recycled_kg']:,.2f} kg recycled ({m['recycling_rate']:.1f}%)"
        for m in metrics_payload["recent_months"]
    ]
    underperforming = [r["category"] for r in perf_rows if r["actual_rate"] < r["target_rate"]]
    underperf_str = ", ".join(underperforming) if underperforming else "None — all categories met targets"

    md = f"""# {report_title}

**Report Type:** {report_type}
**Generated:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}
**Prepared For:** {user_role}
**Generation Engine:** {used_provider}

---

## 1. Executive Summary

EcoCity AI analyzed **{stats.get('total_records', 0)} waste collection records** from the active platform database. The municipality collected **{total_col:,.2f} kg** of solid waste, diverted **{total_rec:,.2f} kg** via recycling or composting (**{rec_pct:.2f}%** diversion rate), and currently has **{total_pend:,.2f} kg** pending sorting or processing. Calculated environmental estimate: **{co2_saved:,.2f} kg CO2e avoided** *(estimated using an indicative 0.42 kg CO2e/kg factor—not a direct measurement)*.

## 2. Key Performance Indicators

| Metric | Value | Basis |
| :--- | ---: | :--- |
| Total Waste Records | {stats.get('total_records', 0)} | Database Count |
| Total Waste Collected | {total_col:,.2f} kg | Database Sum |
| Total Recycled / Composted | {total_rec:,.2f} kg | Database Sum |
| Total Pending Processing | {total_pend:,.2f} kg | Database Sum |
| Total Disposed | {stats.get('total_disposed_waste_kg', 0.0):,.2f} kg | Database Sum |
| City Recycling Rate | {rec_pct:.2f}% | Computed Ratio |
| Est. Carbon Emissions Avoided | {co2_saved:,.2f} kg CO2e | Indicative Estimate |

## 3. Waste Category Analysis

{chr(10).join(table_lines)}

**Categories Below Target Rate:** {underperf_str}

## 4. Zone & Monthly Trend Observations

### Top Waste-Generating Zones
{chr(10).join(zone_lines) if zone_lines else "- No zone records available."}

### Recent Monthly Performance
{chr(10).join(month_lines) if month_lines else "- No monthly trend data available."}

## 5. Key Risks & Operational Bottlenecks

- **Pending Backlog:** {total_pend:,.2f} kg awaits final sorting or facility routing.
- **Target Gaps:** Streams currently underperforming against sustainability targets ({underperf_str}).
- **Contamination Exposure:** Mixed loads degrade recovery yields across paper, plastic, and organic streams.

## 6. Sustainability Recommendations

### Short-Term (0–30 Days)
1. Prioritize sorting throughput for the **{total_pend:,.2f} kg** pending inventory.
2. Deploy targeted inspection checks in the top waste-generating zones above.
3. Enforce dry/wet bin separation for Paper and Organic waste streams.

### Medium-Term (1–6 Months)
1. Align collection frequencies with K-Means High/Medium/Low waste zone clusters.
2. Expand composting and anaerobic digestion capacity for Organic waste.
3. Establish authorized e-waste drop-off drives for Electronic waste compliance.

### Long-Term (6–12 Months)
1. Set quarterly diversion targets aimed at raising city-wide recycling above **70%**.
2. Integrate smart bin fill-level IoT telemetry into the ETL pipeline for dynamic routing.

## 7. Data Limitations & AI Notice

- Generated by the **Rule-Based Fallback engine** using live database records ({used_provider}).
- Seeded demonstration data is **synthetic** (`SEED=42`) for capstone evaluation.
- Carbon savings use an indicative factor (0.42 kg CO2e/kg diverted) and do not replace certified ISO 14064 audits.
"""

    return {
        "summary": summary,
        "content_markdown": md.strip(),
        "provider_used": used_provider,
        "is_fallback": True,
        "provider_error": provider_error,
        "metrics_snapshot": metrics_payload,
    }


def generate_recycling_recommendation(
    category: str,
    quantity_kg: float,
    contamination_pct: float,
    location_type: str,
    user_role: str,
    provider: str = "auto",
    allow_fallback: bool = True,
) -> Dict[str, Any]:
    kb = RECOMMENDATION_KNOWLEDGE.get(category, RECOMMENDATION_KNOWLEDGE["General Waste"])

    contamination_factor = max(0.20, 1.0 - (contamination_pct / 120.0))
    effective_yield_rate = round(kb["base_yield"] * contamination_factor, 4)
    est_recovery_kg = round(quantity_kg * effective_yield_rate, 2)
    est_co2_saved_kg = round(est_recovery_kg * kb["co2_factor"], 2)

    if quantity_kg >= 500 or category == "Electronic":
        priority = "High Priority"
    elif quantity_kg >= 150:
        priority = "Standard Priority"
    else:
        priority = "Routine Batch"

    env_basis = (
        f"Estimated (not directly measured): calculated from verified batch input ({quantity_kg:,.1f} kg, "
        f"{contamination_pct:.1f}% contamination) using indicative {category} recovery yield "
        f"({effective_yield_rate * 100:.1f}%) and lifecycle factor ({kb['co2_factor']} kg CO2e/kg recovered)."
    )

    user_prompt = build_recommendation_user_prompt(
        category, quantity_kg, contamination_pct, location_type, user_role
    )
    llm_text, used_provider, provider_error = _call_llm(
        system_prompt=RECOMMENDATION_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        requested_provider=provider,
        allow_fallback=allow_fallback,
    )

    if llm_text:
        narrative = llm_text
        is_fallback = False
    else:
        contam_note = (
            "Contamination is elevated (>20%); pre-sorting is strongly recommended before baling or processing."
            if contamination_pct > 20
            else "Contamination is within acceptable MRF tolerance for efficient recovery."
        )
        narrative = (
            f"For **{quantity_kg:,.1f} kg** of **{category}** waste from a **{location_type}** source "
            f"at **{contamination_pct:.1f}% contamination**, route to a **{kb['facility_type']}**. {contam_note} "
            f"Projected recoverable output (estimate): **{est_recovery_kg:,.2f} kg** "
            f"(est. **{est_co2_saved_kg:,.2f} kg CO2e** avoided). "
            "*(Rule-Based Fallback engine; configure `OPENAI_API_KEY` or `GEMINI_API_KEY` for live LLM advisory.)*"
        )
        is_fallback = True

    return {
        "category": category,
        "quantity_kg": round(quantity_kg, 2),
        "contamination_pct": round(contamination_pct, 2),
        "is_recyclable": bool(kb["is_recyclable"]),
        "estimated_recovery_kg": est_recovery_kg,
        "estimated_co2_saved_kg": est_co2_saved_kg,
        "is_estimate_only": True,
        "environmental_benefit_basis": env_basis,
        "facility_type": kb["facility_type"],
        "priority_level": priority,
        "sorting_steps": kb["sorting_steps"],
        "primary_method": kb["primary_method"],
        "hazard_notes": kb["hazard_notes"],
        "ai_narrative": narrative,
        "provider": used_provider,
        "is_fallback": is_fallback,
        "provider_error": provider_error,
    }
