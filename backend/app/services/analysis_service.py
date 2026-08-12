"""Analysis service for SQL generation and execution"""
import duckdb
import json
from datetime import datetime
from pathlib import Path
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.analysis import Analysis
from app.models.dataset import Dataset, DatasetProfile
from app.services.dataset_service import DatasetService
from app.services.llm_service import LLMService
from app.services.visualization_service import VisualizationService


class AnalysisService:
    """Service for analysis processing"""

    @staticmethod
    def create_analysis_record(db: Session, user_id: str, dataset_id: str, question: str) -> Analysis:
        analysis = Analysis(
            user_id=user_id,
            dataset_id=dataset_id,
            question=question,
            status="pending",
        )
        db.add(analysis)
        db.commit()
        db.refresh(analysis)
        return analysis

    @staticmethod
    def execute_sql_on_dataset(db: Session, analysis: Analysis, sql: str) -> dict:
        dataset = db.query(Dataset).filter(Dataset.id == analysis.dataset_id).first()
        if not dataset:
            raise ValueError("Dataset not found")

        file_path = Path(settings.UPLOAD_DIR) / dataset.file_name
        if not file_path.exists():
            raise ValueError("Dataset file not found")
        df = DatasetService.load_dataframe(str(file_path))

        con = duckdb.connect(database=":memory:")
        con.register("dataset", df)
        result = con.execute(sql).fetch_df()
        return {
            "columns": result.columns.tolist(),
            "rows": result.to_dict(orient="records"),
        }

    @staticmethod
    def update_analysis_result(db: Session, analysis: Analysis, sql: str, result: dict) -> Analysis:
        analysis.sql_query = sql
        analysis.result_json = result
        
        # Generate visualizations
        try:
            charts = VisualizationService.analyze_and_suggest_charts(
                columns=result.get("columns", []),
                rows=result.get("rows", []),
                question=analysis.question,
            )
            if charts:
                # Store the first chart as primary visualization
                analysis.chart_json = charts[0]
        except Exception as e:
            # Visualization generation failures don't block analysis
            pass
        
        analysis.status = "completed"
        analysis.updated_at = datetime.utcnow()
        db.add(analysis)
        db.commit()
        db.refresh(analysis)
        return analysis

    @staticmethod
    def get_analysis(db: Session, analysis_id: str) -> Analysis:
        """Get analysis by ID"""
        return db.query(Analysis).filter(Analysis.id == analysis_id).first()

    @staticmethod
    def generate_sql_from_question(db: Session, dataset_id: str, question: str) -> str:
        """Generate SQL query from natural language question using LLM"""
        dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
        if not dataset:
            raise ValueError("Dataset not found")

        # Get dataset profile for context
        profile = db.query(DatasetProfile).filter(
            DatasetProfile.dataset_id == dataset_id
        ).first()

        # Build schema info
        file_path = Path(settings.UPLOAD_DIR) / dataset.file_name
        if not file_path.exists():
            raise ValueError("Dataset file not found")

        df = DatasetService.load_dataframe(str(file_path))
        schema_info = f"Columns: {', '.join([f'{col} ({dtype})' for col, dtype in zip(df.columns, df.dtypes)])}"

        # Use LLM to generate SQL
        try:
            llm = LLMService()
            sql = llm.generate_sql_for_question(
                question=question,
                schema=schema_info,
                dataset_name="dataset",
                profile=profile.profile_json if profile else None,
            )
            return sql
        except Exception as e:
            raise ValueError(f"Failed to generate SQL: {str(e)}")
