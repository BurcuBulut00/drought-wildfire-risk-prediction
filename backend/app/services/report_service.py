from datetime import datetime
from fastapi import HTTPException

from app.schemas.report_schema import (
    ReportGenerateRequest,
    ReportGenerateResponse,
    ReportSection,
    DroughtResultSchema,
    WildfireResultSchema,
    IntegratedResultSchema,
)
from app.services.drought_result_service import (
    DroughtResultService,
    DroughtResultNotFoundError,
    DroughtResultDataAccessError,
    InvalidDroughtScoreError,
)
from app.services.wildfire_prediction_service import (
    WildfirePredictionService,
    WildfirePredictionNotFoundError,
    WildfirePredictionDataAccessError,
    WildfirePredictionFeatureError,
    WildfireRealInferenceDisabledError,
    WildfirePredictionModelError,
)


class ReportService:
    def __init__(self) -> None:
        self._drought_service = DroughtResultService()
        self._wildfire_service = WildfirePredictionService()

    def generate_report(self, request: ReportGenerateRequest) -> ReportGenerateResponse:
        """Generate a decision-support report using the real B17 integrated flow."""
        
        # Read stored drought result
        try:
            drought = self._drought_service.get_annual_drought_result(
                request.province,
                request.year,
            )
        except DroughtResultNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (DroughtResultDataAccessError, InvalidDroughtScoreError) as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail="Unexpected error loading drought result.") from exc

        # Run wildfire inference for the selected month
        model_mode = request.model_mode or "real"
        try:
            wildfire_pred = self._wildfire_service.predict_next_3_months_mock(
                il=request.province,
                start_year=request.year,
                start_month=request.month,
                model_mode=model_mode,
            )
        except WildfireRealInferenceDisabledError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except WildfirePredictionNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except WildfirePredictionFeatureError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except (WildfirePredictionDataAccessError, WildfirePredictionModelError) as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail="Unexpected error during wildfire inference.") from exc

        # Extract the monthly result matching requested year/month
        monthly_results = wildfire_pred.get("results", [])
        matching = next(
            (r for r in monthly_results if r.get("year") == request.year and r.get("month") == request.month),
            None,
        )

        if matching is None:
            raise HTTPException(
                status_code=404,
                detail=f"No wildfire prediction available for {request.province} {request.year}/{request.month}",
            )

        # Build wildfire result object
        wildfire_probability = (
            matching.get("wildfire_probability")
            or matching.get("fire_occurrence_probability")
            or matching.get("wildfire_probability_score")
            or 0.0
        )
        wildfire_risk_score = (
            matching.get("wildfire_risk_score")
            or matching.get("wildfire_risk")
            or (wildfire_probability * 100 if isinstance(wildfire_probability, (int, float)) else 0.0)
        )

        wildfire_result = WildfireResultSchema(
            wildfire_probability=float(wildfire_probability),
            wildfire_risk_score=float(wildfire_risk_score),
            wildfire_prediction_1_0=int(matching.get("wildfire_prediction_1_0") or matching.get("wildfire_prediction") or 0),
            risk_category=matching.get("risk_category") or "Bilinmiyor",
            threshold_used=(matching.get("threshold_used") if matching.get("threshold_used") is not None else None),
            feature_count=(matching.get("feature_count") if matching.get("feature_count") is not None else None),
            model_mode=model_mode,
            is_real_model_output=(model_mode == "real"),
            prediction_persisted=False,
        )

        # Build drought result object
        drought_result = DroughtResultSchema(
            drought_risk_score=float(drought["drought_risk_score"]),
            risk_category=drought.get("risk_category", "Bilinmiyor"),
            kuraklik_olasilik_skoru=float(drought.get("kuraklik_olasilik_skoru", 0.0)),
            model_executed=False,
            prediction_persisted=False,
            source_table=drought.get("source", "drought_risk_results"),
        )

        # Integrated synthesis (transparent rule)
        try:
            integrated_score = round((drought_result.drought_risk_score + wildfire_result.wildfire_risk_score) / 2.0, 2)
        except Exception:
            integrated_score = round(float(drought_result.drought_risk_score), 2)

        # Category bands
        if integrated_score < 25:
            integrated_category = "Düşük Entegre Risk"
        elif integrated_score < 50:
            integrated_category = "Orta Entegre Risk"
        elif integrated_score < 75:
            integrated_category = "Yüksek Entegre Risk"
        else:
            integrated_category = "Kritik Entegre Risk"

        # Dominant driver
        drought_val = float(drought_result.drought_risk_score)
        wildfire_val = float(wildfire_result.wildfire_risk_score)
        if wildfire_val - drought_val >= 15:
            dominant = "Yangın riski baskın"
        elif drought_val - wildfire_val >= 15:
            dominant = "Kuraklık riski baskın"
        else:
            dominant = "Kuraklık ve yangın birlikte etkili"

        # Interpretation
        if drought_val >= 75 and wildfire_val >= 75:
            interpretation = (
                "Kuraklık ve yangın riski birlikte yüksek; birleşik çevresel stres artmıştır."
            )
        elif wildfire_val >= 60 and drought_val >= 40:
            interpretation = (
                "Yangın riski baskın görünmektedir; kuraklık skoru yangın modeline destekleyici öncül risk katmanı olarak aktarılmıştır."
            )
        elif drought_val >= 60 and wildfire_val < 50:
            interpretation = (
                "Kuraklık stresi belirgindir ancak seçilen ay için yangın olasılığı daha sınırlıdır."
            )
        else:
            interpretation = (
                "Kuraklık ve yangın riskleri birlikte değerlendirilmiştir; yerel koşullar ve mevsimsellik göz önünde bulundurulmalıdır."
            )

        integrated_result = IntegratedResultSchema(
            integrated_risk_score=float(integrated_score),
            integrated_risk_category=integrated_category,
            dominant_driver=dominant,
            method="transparent_rule_based_synthesis",
            formula="(drought_risk_score + wildfire_risk_score) / 2",
            is_trained_integrated_model=False,
            prediction_persisted=False,
            interpretation=interpretation,
        )

        # Generate report sections
        sections = self._generate_report_sections(
            request,
            drought_result,
            wildfire_result,
            integrated_result,
        )

        # Generate markdown and plain text
        markdown = self._generate_markdown(
            request,
            drought_result,
            wildfire_result,
            integrated_result,
            sections,
        )
        plain_text = self._generate_plain_text(
            request,
            drought_result,
            wildfire_result,
            integrated_result,
            sections,
        )

        # Build response
        response = ReportGenerateResponse(
            province=request.province,
            basin=request.basin,
            year=request.year,
            month=request.month,
            title="Entegre Kuraklık ve Yangın Risk Değerlendirme Raporu",
            generated_at=datetime.utcnow().isoformat() + "Z",
            report_type="decision_support",
            is_mock_report=False,
            source="real_integrated_risk_flow",
            prediction_persisted=False,
            drought=drought_result,
            wildfire=wildfire_result,
            integrated=integrated_result,
            sections=sections,
            markdown=markdown,
            plain_text=plain_text,
        )

        return response

    def _generate_report_sections(
        self,
        request: ReportGenerateRequest,
        drought: DroughtResultSchema,
        wildfire: WildfireResultSchema,
        integrated: IntegratedResultSchema,
    ) -> list[ReportSection]:
        """Generate structured report sections."""
        sections = []

        # Özet (Summary)
        summary_text = (
            f"Bu rapor, {request.province} ilinin {request.year} yılı {request.month}. ayı için "
            f"kuraklık ve yangın riski değerlendirmesini sunmaktadır.\n\n"
            f"Kuraklık Risk Skoru: {drought.drought_risk_score:.2f} ({drought.risk_category})\n"
            f"Yangın Risk Skoru: {wildfire.wildfire_risk_score:.2f} ({wildfire.risk_category})\n"
            f"Entegre Risk Skoru: {integrated.integrated_risk_score:.2f} ({integrated.integrated_risk_category})\n\n"
            f"Baskın Faktör: {integrated.dominant_driver}"
        )
        sections.append(ReportSection(heading="Özet", content=summary_text))

        # Kuraklık Bulgusu
        drought_text = (
            f"Kuraklık Risk Skoru: {drought.drought_risk_score:.2f}\n"
            f"Risk Kategorisi: {drought.risk_category}\n"
            f"Kuraklık Olasılık Skoru: {drought.kuraklik_olasilik_skoru:.4f}\n"
            f"Veri Kaynağı: {drought.source_table}\n\n"
            f"Not: Kuraklık sonuçları, önceden hesaplanmış model çıktılarından okunmaktadır. "
            f"Bu website içinde kuraklık modeli çalıştırılmamaktadır."
        )
        sections.append(ReportSection(heading="Kuraklık Bulgusu", content=drought_text))

        # Yangın Bulgusu
        wildfire_text = (
            f"Yangın Olasılığı: {wildfire.wildfire_probability:.6f}\n"
            f"Yangın Risk Skoru: {wildfire.wildfire_risk_score:.2f}\n"
            f"Risk Kategorisi: {wildfire.risk_category}\n"
            f"Model Kararı (Eşik >= {wildfire.threshold_used or 'N/A'}): {'Yangın Riski Var' if wildfire.wildfire_prediction_1_0 == 1 else 'Yangın Riski Yok'}\n"
            f"Kullanılan Özellik Sayısı: {wildfire.feature_count or 'N/A'}\n"
            f"Model Modu: {wildfire.model_mode}\n\n"
            f"Not: Yangın riski, eğitilmiş 48-özellik lojistik regresyon modeli tarafından hesaplanmaktadır."
        )
        sections.append(ReportSection(heading="Yangın Bulgusu", content=wildfire_text))

        # Entegre Değerlendirme
        integrated_text = (
            f"Entegre Risk Skoru: {integrated.integrated_risk_score:.2f}\n"
            f"Entegre Risk Kategorisi: {integrated.integrated_risk_category}\n"
            f"Baskın Sürücü: {integrated.dominant_driver}\n\n"
            f"Entegre risk hesaplaması, kuraklık ve yangın risk skorlarının "
            f"şeffaf kural tabanlı sentezidir (ortalama):\n"
            f"Formül: {integrated.formula}\n\n"
            f"Yorum: {integrated.interpretation}"
        )
        sections.append(ReportSection(heading="Entegre Değerlendirme", content=integrated_text))

        # Karar Destek Notu
        decision_support_text = (
            "Bu rapor, çevresel risk göstergelerinin karar destek amaçlı değerlendirmesidir.\n\n"
            "Önemli Uyarılar:\n"
            "- Entegre risk, ayrıca eğitilmiş bir makine öğrenmesi modeli DEĞİLDİR.\n"
            "- Bu rapor, resmi afet uyarısı veya garantili tahmin değildir.\n"
            "- Kuraklık sonuçları, Supabase'de saklanan ön-hesaplanmış çıktılardan okunmaktadır.\n"
            "- Tahminler kalıcı olarak kaydedilmemiştir.\n"
            "- Lokal koşullar, mevsimsellik ve uzman yargısı da dikkate alınmalıdır."
        )
        sections.append(ReportSection(heading="Karar Destek Notu", content=decision_support_text))

        # Sınırlılıklar
        limitations_text = (
            "- Kuraklık modeli bu website'de çalıştırılmamaktadır; saklanan sonuçlar kullanılmaktadır.\n"
            "- Yangın modeli, seçilen ay için temel iklim ve topoğrafik özellikleri kullanmaktadır.\n"
            "- Entegre risk, basit ortalama sentezi yöntemi ile hesaplanmaktadır.\n"
            "- İlçe düzeyinden daha detaylı uzamsal çözünürlük bu modele dahil edilmemiştir.\n"
            "- Gerçek acil durum müdahalesi, resmi afet yönetimi otoriteleri tarafından verilmelidir."
        )
        sections.append(ReportSection(heading="Sınırlılıklar", content=limitations_text))

        return sections

    def _generate_markdown(
        self,
        request: ReportGenerateRequest,
        drought: DroughtResultSchema,
        wildfire: WildfireResultSchema,
        integrated: IntegratedResultSchema,
        sections: list[ReportSection],
    ) -> str:
        """Generate markdown version of the report."""
        lines = [
            "# Entegre Kuraklık ve Yangın Risk Değerlendirme Raporu",
            "",
            f"**Bölge:** {request.province}, {request.basin}",
            f"**Yıl/Ay:** {request.year}/{request.month:02d}",
            f"**Rapor Türü:** Karar Destek Göstergesi",
            f"**Oluşturma Zamanı:** {datetime.utcnow().isoformat()}Z",
            "",
        ]

        for section in sections:
            lines.append(f"## {section.heading}")
            lines.append("")
            lines.append(section.content)
            lines.append("")

        return "\n".join(lines)

    def _generate_plain_text(
        self,
        request: ReportGenerateRequest,
        drought: DroughtResultSchema,
        wildfire: WildfireResultSchema,
        integrated: IntegratedResultSchema,
        sections: list[ReportSection],
    ) -> str:
        """Generate plain text version of the report."""
        lines = [
            "=" * 70,
            "ENTEGRE KURAKLIK VE YANGIN RISK DEGERLENDIRME RAPORU",
            "=" * 70,
            "",
            f"Bölge: {request.province}, {request.basin}",
            f"Yıl/Ay: {request.year}/{request.month:02d}",
            f"Rapor Türü: Karar Destek Göstergesi",
            f"Oluşturma Zamanı: {datetime.utcnow().isoformat()}Z",
            "",
            "-" * 70,
        ]

        for section in sections:
            lines.append("")
            lines.append(section.heading.upper())
            lines.append("-" * len(section.heading))
            lines.append("")
            lines.append(section.content)

        lines.append("")
        lines.append("=" * 70)

        return "\n".join(lines)

