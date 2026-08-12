"""LLM service for AI-driven analysis"""
import json
from typing import Optional
import openai
from app.core.config import settings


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
