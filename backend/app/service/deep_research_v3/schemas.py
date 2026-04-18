"""
DeepResearch V3.0 - Pydantic schemas for structured outputs.

These models are intentionally permissive on extra fields so the V3 flow can
preserve V2-compatible downstream behavior while still validating the core JSON
shape returned by the LLM.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class FlexibleModel(BaseModel):
    """Base model that accepts extra fields from providers."""

    model_config = ConfigDict(extra="allow")


class OutlineSectionModel(FlexibleModel):
    id: str = ""
    title: str = ""
    description: str = ""
    section_type: str = "mixed"
    requires_data: bool = False
    requires_chart: bool = False
    priority: Optional[int] = None
    search_queries: List[str] = Field(default_factory=list)


class KeyEntityModel(FlexibleModel):
    name: str = ""
    type: str = ""
    description: str = ""


class HypothesisModel(FlexibleModel):
    id: str = ""
    content: str = ""
    status: str = "unverified"
    evidence_for: List[Any] = Field(default_factory=list)
    evidence_against: List[Any] = Field(default_factory=list)


class ArchitectPlanModel(FlexibleModel):
    understanding: Dict[str, Any] = Field(default_factory=dict)
    outline: List[OutlineSectionModel] = Field(default_factory=list)
    research_questions: List[str] = Field(default_factory=list)
    key_entities: List[KeyEntityModel] = Field(default_factory=list)
    hypotheses: List[HypothesisModel] = Field(default_factory=list)
    mind_map: Dict[str, Any] = Field(default_factory=dict)


class OutlineRevisionModel(FlexibleModel):
    needs_revision: bool = False
    revision_reason: str = ""
    revised_outline: List[OutlineSectionModel] = Field(default_factory=list)
    new_search_queries: List[str] = Field(default_factory=list)


class DataPointModel(FlexibleModel):
    name: str = ""
    value: Any = None
    unit: str = ""
    year: Optional[Any] = None


class ExtractedFactModel(FlexibleModel):
    content: str
    source_name: str = ""
    source_url: str = ""
    source_type: str = "news"
    credibility_score: float = Field(default=0.5, ge=0.0, le=1.0)
    data_points: List[DataPointModel] = Field(default_factory=list)
    needs_verification: bool = False
    importance: str = "medium"
    related_hypothesis: Optional[str] = None
    hypothesis_support: str = "neutral"


class HypothesisEvidenceModel(FlexibleModel):
    hypothesis_id: str = ""
    evidence_type: str = "inconclusive"
    evidence_summary: str = ""


class EntityDiscoveredModel(FlexibleModel):
    name: str = ""
    type: str = ""
    relations: List[str] = Field(default_factory=list)


class SearchAnalysisResultSchema(FlexibleModel):
    extracted_facts: List[ExtractedFactModel] = Field(default_factory=list)
    hypothesis_evidence: List[HypothesisEvidenceModel] = Field(default_factory=list)
    entities_discovered: List[EntityDiscoveredModel] = Field(default_factory=list)
    key_insights: List[str] = Field(default_factory=list)
    follow_up_queries: List[str] = Field(default_factory=list)
    source_tracing_queries: List[str] = Field(default_factory=list)
    missing_info: List[str] = Field(default_factory=list)
    source_quality_assessment: str = ""


class SupplementarySearchResultModel(FlexibleModel):
    extracted_facts: List[ExtractedFactModel] = Field(default_factory=list)
    key_findings: str = ""


class DeepSearchAnalysisResultModel(FlexibleModel):
    extracted_facts: List[ExtractedFactModel] = Field(default_factory=list)
    data_points: List[DataPointModel] = Field(default_factory=list)
    further_tracing_queries: List[str] = Field(default_factory=list)
    source_reliability: str = ""


class DeepReadKeyFactModel(FlexibleModel):
    content: str = ""
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    page_location: str = ""


class DataTableModel(FlexibleModel):
    title: str = ""
    headers: List[str] = Field(default_factory=list)
    rows: List[List[str]] = Field(default_factory=list)


class DeepReadResultModel(FlexibleModel):
    summary: str = ""
    key_facts: List[DeepReadKeyFactModel] = Field(default_factory=list)
    data_tables: List[DataTableModel] = Field(default_factory=list)
    quotes: List[str] = Field(default_factory=list)
    related_entities: List[str] = Field(default_factory=list)
    publication_date: str = ""
    author_authority: str = ""


class ExtractedDataPointModel(FlexibleModel):
    id: str = ""
    name: str = ""
    value: Any = None
    unit: str = ""
    year: Optional[int] = None
    source: str = ""
    category: str = ""
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


class TimeSeriesDataItemModel(FlexibleModel):
    year: Optional[int] = None
    value: Any = None


class TimeSeriesModel(FlexibleModel):
    id: str = ""
    metric: str = ""
    unit: str = ""
    data: List[TimeSeriesDataItemModel] = Field(default_factory=list)
    source: str = ""


class DistributionDataItemModel(FlexibleModel):
    category: str = ""
    value: Any = None
    unit: str = ""


class DistributionModel(FlexibleModel):
    id: str = ""
    name: str = ""
    year: Optional[int] = None
    data: List[DistributionDataItemModel] = Field(default_factory=list)
    source: str = ""


class DataExtractionResultModel(FlexibleModel):
    data_points: List[ExtractedDataPointModel] = Field(default_factory=list)
    time_series: List[TimeSeriesModel] = Field(default_factory=list)
    distributions: List[DistributionModel] = Field(default_factory=list)
    insights: List[str] = Field(default_factory=list)


class KnowledgeGraphNodeModel(FlexibleModel):
    id: str = ""
    name: str = ""
    type: str = ""
    importance: int = 5
    size: Optional[int] = None


class KnowledgeGraphEdgeModel(FlexibleModel):
    source: str = ""
    target: str = ""
    relation: str = ""


class KnowledgeGraphResultModel(FlexibleModel):
    nodes: List[KnowledgeGraphNodeModel] = Field(default_factory=list)
    edges: List[KnowledgeGraphEdgeModel] = Field(default_factory=list)


class ChartConfigModel(FlexibleModel):
    id: str = ""
    title: str = ""
    subtitle: str = ""
    type: str = ""
    echarts_option: Dict[str, Any] = Field(default_factory=dict)


class ChartGenerationResultModel(FlexibleModel):
    charts: List[ChartConfigModel] = Field(default_factory=list)


class SectionMetricModel(FlexibleModel):
    name: str = ""
    value: Any = None
    unit: str = ""


class SectionAnalysisResultModel(FlexibleModel):
    key_metrics: List[SectionMetricModel] = Field(default_factory=list)
    trend: str = ""
    summary: str = ""


class AnalysisCodeResultModel(FlexibleModel):
    analysis_plan: str = ""
    code: str = ""
    expected_outputs: List[str] = Field(default_factory=list)


class CodeFixResultModel(FlexibleModel):
    error_analysis: str = ""
    fix_description: str = ""
    fixed_code: str = ""


class ChartCodeResultModel(FlexibleModel):
    code: str = ""
    chart_description: str = ""


class CitationModel(FlexibleModel):
    marker: str = ""
    source: str = ""
    url: str = ""


class ReferenceModel(FlexibleModel):
    id: Optional[int] = None
    title: str = ""
    url: str = ""
    author: str = ""
    date: str = ""
    source: str = ""
    marker: str = ""


class SectionWritingResultModel(FlexibleModel):
    content: str = ""
    key_points: List[str] = Field(default_factory=list)
    citations: List[CitationModel] = Field(default_factory=list)
    suggested_improvements: List[str] = Field(default_factory=list)


class ReportSynthesisResultModel(FlexibleModel):
    executive_summary: str = ""
    full_report: str = ""
    conclusions: List[str] = Field(default_factory=list)
    outlook: str = ""
    references: List[ReferenceModel] = Field(default_factory=list)


class RevisionResultModel(FlexibleModel):
    revised_content: str = ""
    changes_made: List[str] = Field(default_factory=list)
    addressed_issues: List[str] = Field(default_factory=list)
    unable_to_address: List[str] = Field(default_factory=list)


class OverallAssessmentModel(FlexibleModel):
    quality_score: float = 0.0
    verdict: str = "needs_revision"
    summary: str = ""


class CriticIssueModel(FlexibleModel):
    id: str = ""
    target_section: str = "全局"
    issue_type: str = "incomplete"
    severity: str = "minor"
    location: str = ""
    description: str = ""
    evidence: str = ""
    suggestion: str = ""
    requires_new_search: bool = False
    search_query: str = ""


class FactCheckResultModel(FlexibleModel):
    fact_id: str = ""
    status: str = "unverified"
    reason: str = ""


class CriticReviewResultModel(FlexibleModel):
    overall_assessment: OverallAssessmentModel = Field(default_factory=OverallAssessmentModel)
    issues: List[CriticIssueModel] = Field(default_factory=list)
    fact_check_results: List[FactCheckResultModel] = Field(default_factory=list)
    missing_aspects: List[str] = Field(default_factory=list)
    strength_points: List[str] = Field(default_factory=list)


class FinalCheckIssueModel(FlexibleModel):
    description: str = ""
    severity: str = "minor"


class FinalCheckResultModel(FlexibleModel):
    resolved_issues: List[str] = Field(default_factory=list)
    unresolved_issues: List[str] = Field(default_factory=list)
    new_issues: List[FinalCheckIssueModel] = Field(default_factory=list)
    final_verdict: str = "needs_more_work"
    final_score: float = 0.0
    publication_readiness: str = "not_ready"
    final_comments: str = ""
