from typing import Dict, List, Any, Optional
from core.llm import llm_service
from core.rag import rag_service
from db.redis import redis_client
import uuid


QUESTION_TEMPLATES = {
    "manufacturing": [
        {
            "id": "q1",
            "type": "single_choice",
            "text": "贵公司是否从事喷漆作业？",
            "options": ["是", "否"],
            "keywords": ["喷漆", "涂装"]
        },
        {
            "id": "q2",
            "type": "single_choice",
            "text": "贵公司是否使用锅炉？",
            "options": ["是", "否"],
            "keywords": ["锅炉", "压力容器"]
        },
        {
            "id": "q3",
            "type": "single_choice",
            "text": "贵公司是否涉及危化品存储或使用？",
            "options": ["是", "否"],
            "keywords": ["危化品", "危险化学品"]
        },
        {
            "id": "q4",
            "type": "number",
            "text": "请提供年销售额（万元人民币）：",
            "keywords": ["销售额", "营收"]
        }
    ],
    "general": [
        {
            "id": "q5",
            "type": "single_choice",
            "text": "贵公司是否已有专职安全管理员？",
            "options": ["是", "否"],
            "keywords": ["安全管理员", "专职"]
        },
        {
            "id": "q6",
            "type": "single_choice",
            "text": "客户类型是什么？",
            "options": ["品牌方", "贸易商", "两者都有"],
            "keywords": ["客户", "品牌方", "贸易商"]
        },
        {
            "id": "q7",
            "type": "single_choice",
            "text": "是否为宜家供应商？",
            "options": ["是", "否"],
            "keywords": ["宜家", "IKEA"]
        }
    ]
}


class QuestionnaireEngine:
    def __init__(self):
        self.sessions: Dict[str, Dict[str, Any]] = {}

    async def start(
        self,
        tenant_id: str,
        user_id: str,
        company_name: str,
        industry: str,
        employee_count: int
    ) -> Dict[str, Any]:
        session_id = str(uuid.uuid4())

        profile = {
            "tenant_id": tenant_id,
            "user_id": user_id,
            "company_name": company_name,
            "industry": industry,
            "employee_count": employee_count,
            "answers": {},
            "current_question_index": 0,
            "is_complete": False
        }

        questions = self._get_questions_for_industry(industry, employee_count)
        profile["all_questions"] = questions

        self.sessions[session_id] = profile

        session_key = f"questionnaire:{session_id}"
        await redis_client.set_json(session_key, profile, expire=7200)

        first_question = questions[0] if questions else None

        return {
            "session_id": session_id,
            "question": first_question
        }

    def _get_questions_for_industry(self, industry: str, employee_count: int) -> List[Dict]:
        questions = []

        if industry in ["manufacturing", "生产制造"]:
            questions.extend(QUESTION_TEMPLATES["manufacturing"])

        questions.extend(QUESTION_TEMPLATES["general"])

        if employee_count > 500:
            questions.append({
                "id": "q8",
                "type": "single_choice",
                "text": "员工人数超过500人，请确认是否有安全生产管理部门？",
                "options": ["是", "否"],
                "keywords": ["安全生产", "管理部门"]
            })

        return questions

    async def answer(
        self,
        session_id: str,
        question_id: str,
        answer: Any
    ) -> Dict[str, Any]:
        session_key = f"questionnaire:{session_id}"
        profile = await redis_client.get_json(session_key)

        if not profile:
            raise ValueError(f"Session {session_id} not found")

        profile["answers"][question_id] = answer

        questions = profile["all_questions"]
        current_idx = profile["current_question_index"]
        next_idx = current_idx + 1

        profile["current_question_index"] = next_idx

        if next_idx >= len(questions):
            profile["is_complete"] = True
            next_question = None
        else:
            next_question = questions[next_idx]

        await redis_client.set_json(session_key, profile, expire=7200)

        compliance_preview = await self._generate_preview(profile)

        return {
            "next_question": next_question,
            "is_complete": profile["is_complete"],
            "compliance_preview": compliance_preview
        }

    async def complete(self, session_id: str) -> Dict[str, Any]:
        session_key = f"questionnaire:{session_id}"
        profile = await redis_client.get_json(session_key)

        if not profile:
            raise ValueError(f"Session {session_id} not found")

        matched_regulations = await self._match_regulations(profile)

        compliance_profile = [
            {
                "regulation_id": reg["id"],
                "title": reg["title"],
                "matched_rules": reg.get("matched_rules", [])
            }
            for reg in matched_regulations
        ]

        return {
            "compliance_profile": compliance_profile,
            "company_profile": {
                "company_name": profile["company_name"],
                "industry": profile["industry"],
                "employee_count": profile["employee_count"]
            }
        }

    async def _generate_preview(self, profile: Dict) -> List[Dict]:
        answers = profile["answers"]
        preview_prompt = f"""
根据以下企业信息，预测可能涉及的合规领域：
- 行业：{profile['industry']}
- 员工人数：{profile['employee_count']}
- 已回答：{answers}

请列出3-5个可能需要关注的合规领域。
"""
        try:
            response = llm_service.chat(
                messages=[{"role": "user", "content": preview_prompt}],
                system="你是一个合规专家，返回JSON格式的合规领域列表"
            )
            return [{"area": response, "risk_level": "medium"}]
        except:
            return []

    async def _match_regulations(self, profile: Dict) -> List[Dict]:
        matched = []

        if profile["employee_count"] > 500:
            matched.append({
                "id": "safety-production-law",
                "title": "安全生产法",
                "matched_rules": ["第21条-安全生产管理机构", "第24条-安全管理人员配备"]
            })

        answers = profile["answers"]
        if answers.get("q1") == "是" or answers.get("q3") == "是":
            matched.append({
                "id": "hazardous-chemicals-regulations",
                "title": "危险化学品安全管理条例",
                "matched_rules": ["存储要求", "使用规范"]
            })

        if profile["industry"] in ["manufacturing", "生产制造"]:
            matched.append({
                "id": "environmental-protection-law",
                "title": "环境保护法",
                "matched_rules": ["排放标准", "污染防治"]
            })

        return matched


questionnaire_engine = QuestionnaireEngine()
