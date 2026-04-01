from typing import List, Dict, Any, Optional
from core.llm import llm_service
from core.rag import rag_service


REGULATION_KEYWORDS = {
    "safety": ["安全生产", "安全管理员", "安全管理机构", "特种作业"],
    "environmental": ["环境保护", "排放", "污染", "废物", "危化品"],
    "labor": ["劳动合同", "社会保险", "工时", "休假", "劳动保护"],
    "fire": ["消防安全", "防火", "消防设施", "应急预案"],
    "quality": ["质量管理体系", "ISO9001", "产品标准"]
}


class RegulationMatcher:
    def __init__(self):
        self.keyword_map = REGULATION_KEYWORDS

    def keyword_match(self, answers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        matched_regulations = []

        for answer in answers:
            question_id = answer.get("question_id", "")
            answer_text = str(answer.get("answer", "")).lower()

            for category, keywords in self.keyword_map.items():
                for keyword in keywords:
                    if keyword.lower() in answer_text:
                        matched_regulations.append({
                            "id": f"{category}-regulation",
                            "title": self._get_regulation_title(category),
                            "category": category,
                            "matched_rules": [keyword],
                            "matched_by": "keyword",
                            "question_id": question_id
                        })

        return matched_regulations

    def rule_engine_match(
        self,
        answers: List[Dict[str, Any]],
        employee_count: int,
        industry: str
    ) -> List[Dict[str, Any]]:
        matched = []

        if employee_count > 500:
            matched.append({
                "id": "safety-production-law",
                "title": "安全生产法",
                "category": "safety",
                "matched_rules": ["第21条-安全生产管理机构设置"],
                "matched_by": "rule_engine",
                "condition": f"员工人数({employee_count}) > 500"
            })

        if industry in ["manufacturing", "生产制造"]:
            matched.append({
                "id": "safety-production-law",
                "title": "安全生产法",
                "category": "safety",
                "matched_rules": ["第2条-适用范围-生产经营单位"],
                "matched_by": "rule_engine",
                "condition": f"行业({industry})属于生产制造"
            })

        for answer in answers:
            answer_text = str(answer.get("answer", "")).lower()
            if any(kw in answer_text for kw in ["喷漆", "锅炉", "危化品"]):
                matched.append({
                    "id": "hazardous-chemicals-regulations",
                    "title": "危险化学品安全管理条例",
                    "category": "environmental",
                    "matched_rules": ["存储要求", "使用规范"],
                    "matched_by": "rule_engine",
                    "answer": answer_text
                })

        return matched

    async def semantic_match(
        self,
        answers: List[Dict[str, Any]],
        company_info: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        context = f"""
企业信息：
- 行业：{company_info.get('industry', '未知')}
- 员工人数：{company_info.get('employee_count', 0)}
- 回答：{answers}

请分析该企业需要满足的法规要求。
"""
        system_prompt = """你是一个合规专家。根据企业信息，分析并列出需要遵守的法规。
返回JSON格式：{"regulations": [{"id": "法规ID", "title": "法规名称", "category": "类别", "matched_rules": ["具体条款"]}]}"""

        try:
            response = llm_service.chat(
                messages=[{"role": "user", "content": context}],
                system=system_prompt
            )
            import json
            result = json.loads(response)
            return result.get("regulations", [])
        except:
            return []

    async def match(
        self,
        answers: List[Dict[str, Any]],
        company_info: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        all_matches = []

        keyword_matches = self.keyword_match(answers)
        all_matches.extend(keyword_matches)

        if company_info:
            rule_matches = self.rule_engine_match(
                answers,
                company_info.get("employee_count", 0),
                company_info.get("industry", "")
            )
            all_matches.extend(rule_matches)

            semantic_matches = await self.semantic_match(answers, company_info)
            all_matches.extend(semantic_matches)

        seen = set()
        unique_matches = []
        for match in all_matches:
            key = (match["id"], match.get("matched_by", ""))
            if key not in seen:
                seen.add(key)
                unique_matches.append(match)

        return unique_matches

    async def search(
        self,
        query: str,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        retrieved = await rag_service.retrieve(query, top_k=10, filters=filters)
        reranked = await rag_service.rerank(query, retrieved)

        return [
            {
                "id": r["payload"].get("id", r["id"]),
                "title": r["payload"].get("title", ""),
                "snippet": r["payload"].get("content", "")[:200],
                "score": r["score"],
                "category": r["payload"].get("category", ""),
                "law_type": r["payload"].get("law_type", ""),
                "region": r["payload"].get("region", "")
            }
            for r in reranked
        ]

    def _get_regulation_title(self, category: str) -> str:
        titles = {
            "safety": "安全生产法",
            "environmental": "环境保护法",
            "labor": "劳动法",
            "fire": "消防法",
            "quality": "质量管理体系"
        }
        return titles.get(category, f"{category}相关法规")


regulation_matcher = RegulationMatcher()
