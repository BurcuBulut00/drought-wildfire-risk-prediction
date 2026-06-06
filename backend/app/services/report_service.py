from app.schemas.report_schema import ReportGenerateRequest, ReportGenerateResponse


class ReportService:
    def generate_report(self, request: ReportGenerateRequest) -> ReportGenerateResponse:
        return ReportGenerateResponse(
            input=request,
            report_title=(
                f"Environmental Risk Report - {request.province}, "
                f"{request.basin} ({request.month}/{request.year})"
            ),
            risk_overview=(
                "This mock report summarizes drought and wildfire risk indicators "
                "for the selected region. Real model outputs will be connected in a "
                "later phase."
            ),
            key_findings=[
                "Drought stress is represented with placeholder values.",
                "Wildfire probability is represented with placeholder values.",
                "Meteorological and regional drivers will be added after model integration.",
            ],
            recommendations=[
                "Review regional drought monitoring indicators.",
                "Prioritize wildfire preparedness during high-temperature months.",
                "Replace mock report content after trained model artifacts are connected.",
            ],
            note=(
                "Phase 1 intentionally excludes databases, authentication, deployment, "
                "and real model loading."
            ),
        )

