"""LLM service for AI-driven analysis"""
import json
from typing import Any, Optional, Type, TypeVar
import openai
from pydantic import BaseModel

from app.core.config import settings
from app.schemas.plan import (
    AnalysisPlan,
    LLMParseError,
    StructuredResponse,
    ValidationReport,
    coerce_to_model,
    parse_json_block,
)


T = TypeVar("T", bound=BaseModel)


class LLMService:
    """Service for LLM API calls and SQL generation"""

    def __init__(self):
        if settings.OPENAI_API_KEY:
            openai.api_key = settings.OPENAI_API_KEY
            self.provider = "openai"
        elif settings.ANTHROPIC_API_KEY:
            self.provider = "anthropic"
        else:
            raise ValueError("No LLM API key configured")

    # ------------------------------------------------------------------
    # Phase 6: structured JSON helpers (planner / validator / response)
    # ------------------------------------------------------------------

    def generate_analysis_plan(
        self,
        question: str,
        schema: str,
        profile: Optional[dict] = None,
        history: Optional[list[dict]] = None,
    ) -> AnalysisPlan:
        """Ask the LLM to decompose the user's question into a structured plan."""
        prompt = self._plan_prompt(question, schema, profile, history)
        parsed = self._chat_json(prompt, AnalysisPlan)
        return parsed  # type: ignore[return-value]

    def validate_results(
        self,
        question: str,
        plan: AnalysisPlan,
        sql: str,
        results: dict,
        draft_response: StructuredResponse,
    ) -> ValidationReport:
        """Ask the LLM to verify claims/findings against the data."""
        prompt = self._validation_prompt(question, plan, sql, results, draft_response)
        parsed = self._chat_json(prompt, ValidationReport)
        return parsed  # type: ignore[return-value]

    def generate_structured_response(
        self,
        question: str,
        plan: AnalysisPlan,
        sql: str,
        results: dict,
    ) -> StructuredResponse:
        """Ask the LLM for a business-friendly summary plus findings/recommendations."""
        prompt = self._response_prompt(question, plan, sql, results)
        parsed = self._chat_json(prompt, StructuredResponse)
        return parsed  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Phase 6: internal prompt + chat helpers
    # ------------------------------------------------------------------

    def _plan_prompt(
        self,
        question: str,
        schema: str,
        profile: Optional[dict],
        history: Optional[list[dict]],
    ) -> str:
        history_text = ""
        if history:
            history_text = "\n\nConversation history (most recent last):\n" + "\n".join(
                f"- {turn.get('role', 'user')}: {turn.get('content', '')}"
                for turn in history[-5:]
            )
        profile_text = ""
        if profile:
            profile_text = "\n\nDataset profile:\n" + json.dumps(profile, default=str)[:2000]
        return (
            "You are a senior data analyst planning how to answer a user's question.\n"
            "Return ONLY a JSON object that matches this schema (no prose):\n"
            "{\n"
            '  "interpretation": string,        // one-sentence restatement of the question\n'
            '  "primary_tool": "sql"|"python"|"both",\n'
            '  "required_columns": [string],\n'
            '  "analysis_steps": [\n'
            '    {"step_number": int, "description": string, "tool": "sql"|"python", "sql_template": string|null}\n'
            "  ],\n"
            '  "expected_output_type": "scalar"|"table"|"time_series"|"distribution"|"correlation",\n'
            '  "visualization_suggested": bool,\n'
            '  "complexity_score": number  // 0..1\n'
            "}\n\n"
            f"Dataset schema:\n{schema}\n"
            f"{profile_text}"
            f"{history_text}\n\n"
            f"Question: {question}\n\n"
            "Return strict JSON only."
        )

    def _validation_prompt(
        self,
        question: str,
        plan: AnalysisPlan,
        sql: str,
        results: dict,
        draft_response: StructuredResponse,
    ) -> str:
        return (
            "You are a validation agent. Verify whether the draft response below is supported by the data.\n"
            "Return ONLY a JSON object that matches this schema (no prose):\n"
            "{\n"
            '  "validation_status": "valid"|"needs_revision"|"uncertain",\n'
            '  "verified_claims": [string],\n'
            '  "questionable_claims": [string],\n'
            '  "confidence_level": number,  // 0..1\n'
            '  "concerns": [string],\n'
            '  "recommendations": [string]\n'
            "}\n\n"
            f"Question: {question}\n"
            f"Plan interpretation: {plan.interpretation}\n"
            f"Executed SQL:\n{sql}\n"
            f"Results (JSON, truncated):\n{json.dumps(results, default=str)[:4000]}\n"
            f"Draft response:\n{draft_response.model_dump_json()}\n\n"
            "Return strict JSON only."
        )

    def _response_prompt(
        self,
        question: str,
        plan: AnalysisPlan,
        sql: str,
        results: dict,
    ) -> str:
        return (
            "You are a senior data analyst writing a business-friendly response.\n"
            "Return ONLY a JSON object that matches this schema (no prose):\n"
            "{\n"
            '  "summary": string,             // 2-3 sentence narrative\n'
            '  "findings": [string],          // bullet observations backed by the data\n'
            '  "recommendations": [string]    // suggested follow-up questions or actions\n'
            "}\n\n"
            f"Question: {question}\n"
            f"Interpretation: {plan.interpretation}\n"
            f"Executed SQL:\n{sql}\n"
            f"Results (JSON, truncated):\n{json.dumps(results, default=str)[:4000]}\n\n"
            "Return strict JSON only."
        )

    def _chat_json(self, prompt: str, model_cls: Type[T]) -> T:
        """Call the configured LLM and parse the response into ``model_cls``.

        On parse failure, retries once with a "return strict JSON" follow-up
        before raising ``LLMParseError``. Caller is expected to fall back to a
        safe default when ``LLMParseError`` is raised so the pipeline does not
        500 the user.
        """
        raw = self._chat_raw(prompt)
        try:
            return coerce_to_model(parse_json_block(raw), model_cls)
        except LLMParseError:
            retry_prompt = (
                prompt
                + "\n\nIMPORTANT: Reply with a single valid JSON object and nothing else. "
                + "Do not wrap it in markdown fences."
            )
            raw_retry = self._chat_raw(retry_prompt)
            return coerce_to_model(parse_json_block(raw_retry), model_cls)

    def _chat_raw(self, prompt: str) -> str:
        if self.provider == "openai":
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=900,
            )
            return response.choices[0].message.content or ""
        else:
            import anthropic

            client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
            message = client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=900,
                messages=[{"role": "user", "content": prompt}],
            )
            # Anthropic returns content blocks; concatenate text blocks.
            return "".join(
                block.text for block in message.content if getattr(block, "type", "") == "text"
            )

    def generate_sql_for_question(
        self,
        question: str,
        schema: str,
        dataset_name: str = "dataset",
        profile: Optional[dict] = None,
    ) -> str:
        """
        Generate SQL query from a natural language question.

        Args:
            question: User's natural language question
            schema: SQL schema information
            dataset_name: Name of the dataset table
            profile: Dataset profile with statistics

        Returns:
            Generated SQL query string
        """
        if self.provider == "openai":
            return self._generate_sql_openai(question, schema, dataset_name, profile)
        else:
            return self._generate_sql_anthropic(question, schema, dataset_name, profile)

    def _generate_sql_openai(
        self, question: str, schema: str, dataset_name: str, profile: Optional[dict]
    ) -> str:
        """Generate SQL using OpenAI"""
        profile_context = ""
        if profile:
            profile_context = f"\n\nDataset Statistics:\n{json.dumps(profile, indent=2)}"

        prompt = f"""You are a SQL expert. Generate a correct SQL query to answer the following question.

Dataset: {dataset_name}
Schema:
{schema}
{profile_context}

Question: {question}

Requirements:
1. Return ONLY valid SQL (no explanations, markdown, or code blocks)
2. Use the table name '{dataset_name}'
3. Ensure the query is read-only (SELECT only, no modifications)
4. Use appropriate aggregations and filtering
5. Make the query as simple and efficient as possible

Generate the SQL query:"""

        try:
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=500,
            )
            sql = response.choices[0].message.content.strip()
            # Clean up potential markdown wrapping
            if sql.startswith("```"):
                sql = sql.split("```")[1]
                if sql.startswith("sql"):
                    sql = sql[3:]
            return sql.strip()
        except Exception as e:
            raise ValueError(f"LLM SQL generation failed: {str(e)}")

    def _generate_sql_anthropic(
        self, question: str, schema: str, dataset_name: str, profile: Optional[dict]
    ) -> str:
        """Generate SQL using Anthropic Claude"""
        import anthropic

        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

        profile_context = ""
        if profile:
            profile_context = f"\n\nDataset Statistics:\n{json.dumps(profile, indent=2)}"

        prompt = f"""You are a SQL expert. Generate a correct SQL query to answer the following question.

Dataset: {dataset_name}
Schema:
{schema}
{profile_context}

Question: {question}

Requirements:
1. Return ONLY valid SQL (no explanations, markdown, or code blocks)
2. Use the table name '{dataset_name}'
3. Ensure the query is read-only (SELECT only, no modifications)
4. Use appropriate aggregations and filtering
5. Make the query as simple and efficient as possible

Generate the SQL query:"""

        try:
            message = client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}],
            )
            sql = message.content[0].text.strip()
            # Clean up potential markdown wrapping
            if sql.startswith("```"):
                sql = sql.split("```")[1]
                if sql.startswith("sql"):
                    sql = sql[3:]
            return sql.strip()
        except Exception as e:
            raise ValueError(f"LLM SQL generation failed: {str(e)}")

    def generate_analysis_summary(
        self, question: str, sql_query: str, results: dict, error: Optional[str] = None
    ) -> str:
        """
        Generate a natural language summary of analysis results.
        
        Args:
            question: Original user question
            sql_query: The SQL that was executed
            results: Query results (columns and rows)
            error: Any error that occurred
            
        Returns:
            Natural language summary
        """
        if error:
            return f"Analysis failed: {error}"

        if self.provider == "openai":
            return self._summarize_openai(question, sql_query, results)
        else:
            return self._summarize_anthropic(question, sql_query, results)

    def _summarize_openai(self, question: str, sql_query: str, results: dict) -> str:
        """Generate summary using OpenAI"""
        prompt = f"""Based on the analysis results, provide a concise business-friendly summary.

Original Question: {question}

SQL Query:
{sql_query}

Results:
{json.dumps(results, indent=2)}

Provide a 2-3 sentence summary highlighting the key findings. Be concise and business-focused."""

        try:
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=300,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            return f"Could not generate summary: {str(e)}"

    def _summarize_anthropic(self, question: str, sql_query: str, results: dict) -> str:
        """Generate summary using Anthropic Claude"""
        import anthropic

        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

        prompt = f"""Based on the analysis results, provide a concise business-friendly summary.

Original Question: {question}

SQL Query:
{sql_query}

Results:
{json.dumps(results, indent=2)}

Provide a 2-3 sentence summary highlighting the key findings. Be concise and business-focused."""

        try:
            message = client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=300,
                messages=[{"role": "user", "content": prompt}],
            )
            return message.content[0].text.strip()
        except Exception as e:
            return f"Could not generate summary: {str(e)}"
