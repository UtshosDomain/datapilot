"""Analysis service for SQL generation and execution.

Phase 6: ``run_analysis_pipeline`` is the new orchestrator entrypoint and is
the only path used by the API. The lower-level helpers (``generate_sql_*``,
``execute_sql_on_dataset``) are retained as building blocks used inside the
planner orchestrator.

Phase 9: all ID-based lookups coerce strings via :func:`coerce_uuid`, SQL
execution reuses the dataset DataFrame cache, and chart-generation failures
are logged instead of swallowed silently.
"""
import duckdb
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.analysis import Analysis
from app.models.dataset import Dataset, DatasetProfile
from app.services.dataset_service import DatasetService
from app.services.llm_service import LLMService
from app.services.planner_service import PlannerOrchestrator
from app.services.visualization_service import VisualizationService
from app.utils.ids import coerce_uuid


logger = logging.getLogger(__name__)


class AnalysisService:
    """Service for analysis processing."""

    @staticmethod
    def create_analysis_record(
        db: Session, user_id: str, dataset_id: str, question: str
    ) -> Analysis:
        analysis = Analysis(
            user_id=coerce_uuid(user_id),
            dataset_id=coerce_uuid(dataset_id),
            question=question,
            status="pending",
        )
        db.add(analysis)
        db.commit()
        db.refresh(analysis)
        return analysis

    # ------------------------------------------------------------------
    # Phase 6: orchestrator entrypoint
    # ------------------------------------------------------------------

    @staticmethod
    def run_analysis_pipeline(
        db: Session,
        analysis: Analysis,
        history: Optional[list[dict]] = None,
    ) -> Analysis:
        """Run the full Plan -> Execute -> Respond -> Validate pipeline."""
        orchestrator = PlannerOrchestrator()
        return orchestrator.run_full_pipeline(db, analysis, history=history)

    # ------------------------------------------------------------------
    # Legacy building blocks (still used by the orchestrator)
    # ------------------------------------------------------------------

    @staticmethod
    def execute_sql_on_dataset(db: Session, analysis: Analysis, sql: str) -> dict:
        dataset = db.query(Dataset).filter(Dataset.id == analysis.dataset_id).first()
        if not dataset:
            raise ValueError("Dataset not found")

        file_path = Path(settings.UPLOAD_DIR) / dataset.file_name
        if not file_path.exists():
            raise ValueError("Dataset file not found")
        # Cached load: repeated queries against the same uploaded file skip
        # the CSV/XLSX/Parquet re-parse entirely.
        df = DatasetService.load_dataframe(str(file_path), use_cache=True)

        con = duckdb.connect(database=":memory:")
        con.register("dataset", df)
        result = con.execute(sql).fetch_df()
        return {
            "columns": result.columns.tolist(),
            "rows": result.to_dict(orient="records"),
        }

    @staticmethod
    def update_analysis_result(
        db: Session, analysis: Analysis, sql: str, result: dict
    ) -> Analysis:
        analysis.sql_query = sql
        analysis.result_json = result

        try:
            charts = VisualizationService.analyze_and_suggest_charts(
                columns=result.get("columns", []),
                rows=result.get("rows", []),
                question=analysis.question,
            )
            if charts:
                analysis.chart_json = charts[0]
        except Exception as exc:  # noqa: BLE001 - chart is optional decoration
            logger.warning(
                "Chart generation failed for analysis %s: %s", analysis.id, exc
            )

        analysis.status = "completed"
        analysis.updated_at = datetime.utcnow()
        db.add(analysis)
        db.commit()
        db.refresh(analysis)
        return analysis

    @staticmethod
    def get_analysis(db: Session, analysis_id: str) -> Optional[Analysis]:
        try:
            analysis_uuid = coerce_uuid(analysis_id)
        except ValueError:
            return None
        return db.query(Analysis).filter(Analysis.id == analysis_uuid).first()

    @staticmethod
    def list_analyses(
        db: Session,
        user_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Analysis]:
        try:
            user_uuid = coerce_uuid(user_id)
        except ValueError:
            return []
        return (
            db.query(Analysis)
            .filter(Analysis.user_id == user_uuid)
            .order_by(Analysis.created_at.desc())
            .offset(max(offset, 0))
            .limit(min(max(limit, 1), 200))
            .all()
        )

    @staticmethod
    def list_analyses_for_dataset(
        db: Session,
        user_id: str,
        dataset_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Analysis]:
        try:
            user_uuid = coerce_uuid(user_id)
            dataset_uuid = coerce_uuid(dataset_id)
        except ValueError:
            return []
        return (
            db.query(Analysis)
            .filter(
                Analysis.user_id == user_uuid,
                Analysis.dataset_id == dataset_uuid,
            )
            .order_by(Analysis.created_at.desc())
            .offset(max(offset, 0))
            .limit(min(max(limit, 1), 200))
            .all()
        )

    @staticmethod
    def generate_sql_from_question(
        db: Session, dataset_id: str, question: str
    ) -> str:
        try:
            dataset_uuid = coerce_uuid(dataset_id)
        except ValueError:
            raise ValueError("Dataset not found")
        dataset = db.query(Dataset).filter(Dataset.id == dataset_uuid).first()
        if not dataset:
            raise ValueError("Dataset not found")

        profile = (
            db.query(DatasetProfile)
            .filter(DatasetProfile.dataset_id == dataset_uuid)
            .first()
        )

        file_path = Path(settings.UPLOAD_DIR) / dataset.file_name
        if not file_path.exists():
            raise ValueError("Dataset file not found")

        df = DatasetService.load_dataframe(str(file_path), use_cache=True)
        schema_info = (
            "Columns: "
            + ", ".join(
                f"{col} ({dtype})" for col, dtype in zip(df.columns, df.dtypes)
            )
        )

        try:
            llm = LLMService()
            return llm.generate_sql_for_question(
                question=question,
                schema=schema_info,
                dataset_name="dataset",
                profile=profile.profile_json if profile else None,
            )
        except Exception as e:
            raise ValueError(f"Failed to generate SQL: {str(e)}")
