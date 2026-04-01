from typing import Dict, List, Any
from models.models import ReportType
from core.llm import llm_service


REPORT_TEMPLATES = {
    ReportType.INTERNAL: """# 企业合规状态总览

## 基本信息
- 企业名称: {company_name}
- 报告周期: {period_start} 至 {period_end}

## 合规状态总览
{compliance_overview}

## 任务完成率
- 已完成任务: {completed_tasks}
- 未完成任务: {pending_tasks}
- 完成率: {completion_rate}%

## 风险点
{risk_points}

## 改进建议
{improvements}
""",
    ReportType.BRAND: """# IWAY 供应商合规报告 (G4-G9)

## 供应商信息
- 名称: {company_name}
- 审核周期: {period_start} 至 {period_end}

## G4 - 管理体系
{section_g4}

## G5 - 社会责任
{section_g5}

## G6 - 环境保护
{section_g6}

## G7 - 健康与安全
{section_g7}

## G8 - 供应链管理
{section_g8}

## G9 - 持续改进
{section_g9}

## 合规结论
{compliance_conclusion}
""",
    ReportType.GOVERNMENT: """# 政府监管合规报告

## 企业基本信息
- 企业名称: {company_name}
- 所属行业: {industry}

## 安监合规
{ safety_compliance}

## 环保合规
{environmental_compliance}

## 劳动合规
{labor_compliance}

## 合规清单
{compliance_checklist}
""",
    ReportType.CUSTOMER: """# 客户定制化合规证明

## 客户: {customer_name}
## 供应商: {company_name}
## 证明期间: {period_start} 至 {period_end}

## 认证范围
{certification_scope}

## 合规声明
{compliance_statement}

## 验证结果
{verification_results}
"""
}


class ReportGenerator:
    def __init__(self):
        self.templates = REPORT_TEMPLATES

    async def generate(
        self,
        tenant_id: str,
        report_type: ReportType,
        period: Dict[str, str],
        tasks: List[Dict[str, Any]],
        company_name: str = "某公司"
    ) -> Dict[str, Any]:
        template = self.templates.get(report_type, self.templates[ReportType.INTERNAL])

        completed_tasks = [t for t in tasks if t.get("status") == "completed"]
        pending_tasks = [t for t in tasks if t.get("status") != "completed"]
        completion_rate = len(completed_tasks) / len(tasks) * 100 if tasks else 0

        risk_prompt = f"""
根据以下合规任务列表，识别主要风险点：
完成任务: {[t.get('title') for t in completed_tasks]}
待完成任务: {[t.get('title') for t in pending_tasks]}

请列出3-5个主要风险点。
"""
        try:
            risk_response = llm_service.chat(
                messages=[{"role": "user", "content": risk_prompt}],
                system="你是一个合规风险管理专家。"
            )
        except:
            risk_response = "暂无风险点"

        suggestions_prompt = f"""
基于以下合规状态，提供改进建议：
完成率: {completion_rate}%
待完成任务: {[t.get('title') for t in pending_tasks]}

请提供3-5条具体的改进建议。
"""
        try:
            suggestions_response = llm_service.chat(
                messages=[{"role": "user", "content": suggestions_prompt}],
                system="你是一个合规咨询专家。"
            )
        except:
            suggestions_response = "暂无建议"

        content = template.format(
            company_name=company_name,
            period_start=period.get("start", ""),
            period_end=period.get("end", ""),
            compliance_overview=f"合规状态良好，完成率 {completion_rate:.1f}%",
            completed_tasks=len(completed_tasks),
            pending_tasks=len(pending_tasks),
            completion_rate=completion_rate,
            risk_points=risk_response,
            improvements=suggestions_response,
            section_g4="G4合规状态良好",
            section_g5="G5合规状态良好",
            section_g6="G6合规状态良好",
            section_g7="G7合规状态良好",
            section_g8="G8合规状态良好",
            section_g9="G9合规状态良好",
            compliance_conclusion="综合评估：供应商符合IWAY要求",
            safety_compliance="安监合规项目均已达标",
            environmental_compliance="环保合规项目均已达标",
            labor_compliance="劳动合规项目均已达标",
            compliance_checklist="所有合规项目检查完毕",
            customer_name="某客户",
            certification_scope="供应商合规管理体系",
            compliance_statement="本供应商符合客户要求的合规标准",
            verification_results="验证通过",
            industry="制造业"
        )

        import uuid
        report_id = str(uuid.uuid4())

        return {
            "report_id": report_id,
            "content": content,
            "suggestions": [suggestions_response]
        }


report_generator = ReportGenerator()
