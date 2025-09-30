from typing import List, Dict
from config import config
from data_processor import AeroEngineDataProcessor
from vector_db import AeroEngineVectorDB
from knowledge_graph import AeroEngineKnowledgeGraph


class AeroEngineFaultQASystem:
    """航空发动机故障问答系统：整合数据预处理、向量检索、图谱查询、回答生成"""

    def __init__(self):
        # 初始化各模块（按依赖顺序）
        self.data_processor = AeroEngineDataProcessor()  # 数据处理
        self.vector_db = AeroEngineVectorDB()  # 向量检索
        self.kg = AeroEngineKnowledgeGraph()  # 知识图谱
        print("航空发动机故障问答系统初始化完成")

    def load_data_from_csv(self, csv_path: str):
        """从CSV加载故障数据：预处理→向量库→知识图谱"""
        try:

            # 1. 预处理CSV数据
            processed_data = self.data_processor.process_csv_data(csv_path)
            # 2. 添加到向量库
            self.vector_db.add_data(processed_data)
            # 3. 添加到知识图谱
            self.kg.create_fault_triples(processed_data)
            return True
        except Exception as e:
            print(f"CSV数据加载失败：{str(e)}")
            return False

    def answer_question(self, question: str) -> Dict:
        """回答故障问题：步骤→关键词提取→向量检索→图谱查询→生成回答"""
        # 1. 预处理问题，提取关键词
        question_clean = self.data_processor.clean_text(question)
        keywords = self.data_processor.extract_keywords(question_clean, top_n=5)
        print(f"问题：{question_clean} → 提取关键词：{keywords}")

        # 2. 向量库检索相关故障记录
        vector_results = self.vector_db.search(question_clean)
        # 3. 知识图谱查询相关实体关系
        kg_results = self.kg.query_fault_knowledge(keywords)

        # 4. 生成结构化回答（规则式，可后续替换为LLM）
        answer = self._generate_rule_based_answer(vector_results, kg_results)
        # 5. 整理上下文（用于后续调试或LLM调用）
        context = self._build_context(vector_results, kg_results)

        return {
            "question": question,
            "clean_question": question_clean,
            "keywords": keywords,
            "answer": answer,
            "context": context,
            "retrieval_stats": {
                "vector_results_count": len(vector_results),
                "kg_results_count": len(kg_results)
            }
        }

    def _generate_rule_based_answer(self, vector_results: List[Dict], kg_results: List[Dict]) -> str:
        """基于规则生成回答：整合检索和图谱结果，结构化输出"""
        if not vector_results and not kg_results:
            return "抱歉，未找到与该问题相关的航空发动机故障知识，请尝试调整关键词（如部件名称、故障现象）。"

        # 提取向量检索中的核心信息（部件、原因、解决方案）
        components = set()
        causes = set()
        solutions = set()
        for res in vector_results:
            metadata = res["metadata"]
            components.update(metadata.get("components", []))
            causes.update(metadata.get("causes", []))
            solutions.update(metadata.get("solutions", []))

        # 构建回答主体
        answer_parts = ["### 航空发动机故障分析结果"]

        # 1. 涉及部件
        if components:
            answer_parts.append(f"\n**1. 涉及部件**：{', '.join(components)}")

        # 2. 可能原因
        if causes:
            answer_parts.append(f"\n**2. 可能原因**：{', '.join(causes)}")

        # 3. 解决方案
        if solutions:
            answer_parts.append(f"\n**3. 建议解决方案**：{', '.join(solutions)}")

        # 4. 知识图谱补充信息
        if kg_results:
            answer_parts.append("\n**4. 知识图谱关联信息**：")
            for idx, item in enumerate(kg_results, 1):
                answer_parts.append(
                    f"   {idx}. {item['实体名称']}（{item['实体类型']}）{item['关系']}{item['关联实体名称']}（{item['关联实体类型']}）")

        # 5. 检索可信度提示
        if vector_results:
            top_similarity = max([res["similarity"] for res in vector_results])
            confidence = "高" if top_similarity > 0.8 else "中" if top_similarity > 0.6 else "低"
            answer_parts.append(f"\n**检索可信度**：{confidence}（最高相似度：{top_similarity:.2%}）")

        return "\n".join(answer_parts)

    def _build_context(self, vector_results: List[Dict], kg_results: List[Dict]) -> str:
        """构建上下文（用于后续扩展LLM调用）"""
        context_parts = ["=== 检索上下文 ==="]

        # 向量检索上下文
        if vector_results:
            context_parts.append("\n【向量库检索结果】：")
            for idx, res in enumerate(vector_results, 1):
                context_parts.append(f"{idx}. 故障描述：{res['text']}")
                context_parts.append(f"   - 相似度：{res['similarity']:.2%}")
                context_parts.append(f"   - 部件：{', '.join(res['metadata'].get('components', ['未知']))}")
                context_parts.append(f"   - 原因：{', '.join(res['metadata'].get('causes', ['未知']))}")
                context_parts.append(f"   - 解决方案：{', '.join(res['metadata'].get('solutions', ['未知']))}")

        # 图谱查询上下文
        if kg_results:
            context_parts.append("\n【知识图谱查询结果】：")
            for idx, item in enumerate(kg_results, 1):
                context_parts.append(
                    f"{idx}. {item['实体名称']}（{item['实体类型']}）{item['关系']}{item['关联实体名称']}（{item['关联实体类型']}）")

        return "\n".join(context_parts)

    def close(self):
        """关闭系统：释放向量库、图谱连接"""
        self.vector_db.save()  # 保存向量库最新状态
        self.kg.close()  # 关闭图谱连接
        print("航空发动机故障问答系统已关闭")