"""Analysis service for SQL generation and execution"""
import duckdb
from datetime import datetime
from pathlib import Path
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.analysis import Analysis
from app.models.dataset import Dataset
from app.services.dataset_service import DatasetService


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
        analysis.status = "completed"
        analysis.updated_at = datetime.utcnow()
        db.add(analysis)
        db.commit()
        db.refresh(analysis)
        return analysis
