"""Visualization service for automatic chart generation"""
import json
from typing import Any, Optional
import pandas as pd
from datetime import datetime


class VisualizationService:
    """Service for automatic chart type selection and Plotly generation"""

    @staticmethod
    def analyze_and_suggest_charts(
        columns: list[str],
        rows: list[dict[str, Any]],
        question: str = "",
    ) -> list[dict]:
        """
        Analyze result data and suggest appropriate visualizations.

        Args:
            columns: Column names from query result
            rows: Data rows from query result
            question: Original user question (for context)

        Returns:
            List of chart specifications (Plotly-compatible)
        """
        if not rows or not columns:
            return []

        df = pd.DataFrame(rows)
        charts = []

        # Detect data types
        numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
        categorical_cols = df.select_dtypes(include=["object"]).columns.tolist()
        datetime_cols = df.select_dtypes(include=["datetime64"]).columns.tolist()

        # Single metric (aggregation result)
        if len(rows) == 1 and len(columns) == 1:
            charts.append(
                VisualizationService._create_metric_chart(
                    columns[0], rows[0][columns[0]]
                )
            )
        # Time series
        elif datetime_cols and numeric_cols:
            charts.append(
                VisualizationService._create_time_series_chart(df, datetime_cols[0], numeric_cols)
            )
        # Category with counts (bar chart)
        elif len(numeric_cols) == 1 and len(categorical_cols) >= 1 and len(rows) <= 50:
            charts.append(
                VisualizationService._create_bar_chart(
                    df, categorical_cols[0], numeric_cols[0]
                )
            )
        # Distribution (histogram or box plot)
        elif len(numeric_cols) >= 1 and len(rows) >= 20:
            charts.append(
                VisualizationService._create_histogram_chart(df, numeric_cols[0])
            )
        # Multiple numeric columns - scatter or correlation
        elif len(numeric_cols) >= 2:
            charts.append(
                VisualizationService._create_scatter_chart(df, numeric_cols[0], numeric_cols[1])
            )
        # Fallback: simple table visualization (handled by frontend)
        else:
            pass

        return charts

    @staticmethod
    def _create_metric_chart(label: str, value: Any) -> dict:
        """Create a simple metric/KPI card visualization"""
        return {
            "type": "indicator",
            "title": label,
            "data": {
                "type": "indicator",
                "mode": "number",
                "value": float(value) if isinstance(value, (int, float)) else 0,
                "title": {"text": label},
            },
            "layout": {
                "height": 200,
                "margin": {"l": 0, "r": 0, "t": 30, "b": 0},
            },
        }

    @staticmethod
    def _create_time_series_chart(
        df: pd.DataFrame, date_col: str, value_cols: list[str]
    ) -> dict:
        """Create a line chart for time series data"""
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.sort_values(date_col)

        data = []
        for col in value_cols[:3]:  # Limit to 3 series
            data.append(
                {
                    "x": df[date_col].astype(str).tolist(),
                    "y": df[col].tolist(),
                    "type": "scatter",
                    "mode": "lines",
                    "name": col,
                }
            )

        return {
            "type": "scatter",
            "title": "Time Series",
            "data": data,
            "layout": {
                "title": "Trend Over Time",
                "xaxis": {"title": date_col},
                "yaxis": {"title": "Value"},
                "hovermode": "x unified",
                "height": 400,
            },
        }

    @staticmethod
    def _create_bar_chart(df: pd.DataFrame, category_col: str, value_col: str) -> dict:
        """Create a bar chart for categorical data"""
        # Limit to top 20 categories
        if len(df) > 20:
            df = df.nlargest(20, value_col)

        return {
            "type": "bar",
            "title": "Category Breakdown",
            "data": [
                {
                    "x": df[category_col].astype(str).tolist(),
                    "y": df[value_col].tolist(),
                    "type": "bar",
                    "marker": {"color": "rgb(55, 83, 109)"},
                }
            ],
            "layout": {
                "title": f"{value_col} by {category_col}",
                "xaxis": {"title": category_col},
                "yaxis": {"title": value_col},
                "height": 400,
                "margin": {"b": 120},
            },
        }

    @staticmethod
    def _create_histogram_chart(df: pd.DataFrame, numeric_col: str) -> dict:
        """Create a histogram for distribution analysis"""
        return {
            "type": "histogram",
            "title": "Distribution",
            "data": [
                {
                    "x": df[numeric_col].dropna().tolist(),
                    "type": "histogram",
                    "nbinsx": 30,
                    "marker": {"color": "rgb(55, 83, 109)"},
                }
            ],
            "layout": {
                "title": f"Distribution of {numeric_col}",
                "xaxis": {"title": numeric_col},
                "yaxis": {"title": "Frequency"},
                "height": 400,
            },
        }

    @staticmethod
    def _create_scatter_chart(
        df: pd.DataFrame, x_col: str, y_col: str
    ) -> dict:
        """Create a scatter plot for bivariate analysis"""
        return {
            "type": "scatter",
            "title": "Correlation",
            "data": [
                {
                    "x": df[x_col].dropna().tolist(),
                    "y": df[y_col].dropna().tolist(),
                    "type": "scatter",
                    "mode": "markers",
                    "marker": {"size": 6, "color": "rgb(55, 83, 109)"},
                }
            ],
            "layout": {
                "title": f"{x_col} vs {y_col}",
                "xaxis": {"title": x_col},
                "yaxis": {"title": y_col},
                "height": 400,
                "hovermode": "closest",
            },
        }

    @staticmethod
    def generate_plotly_json(chart_spec: dict) -> str:
        """
        Convert chart specification to Plotly JSON.

        Args:
            chart_spec: Chart specification dict

        Returns:
            JSON string ready for Plotly React
        """
        try:
            return json.dumps(
                {
                    "data": chart_spec.get("data", []),
                    "layout": chart_spec.get("layout", {}),
                }
            )
        except Exception as e:
            return json.dumps(
                {
                    "data": [],
                    "layout": {"title": "Chart generation failed"},
                }
            )
