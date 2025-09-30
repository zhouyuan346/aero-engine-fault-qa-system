from neo4j import GraphDatabase, exceptions
from typing import List, Dict, Tuple
from config import config


class AeroEngineKnowledgeGraph:
    """航空发动机故障知识图谱：实体/关系创建、故障知识查询"""

    def __init__(self):
        # 初始化Neo4j驱动
        try:
            self.driver = GraphDatabase.driver(
                config.NEO4J_URI,
                auth=(config.NEO4J_USER, config.NEO4J_PASSWORD)
            )
            # 验证连接
            self.driver.verify_connectivity()
            print(f"成功连接知识图谱：{config.NEO4J_URI}（用户：{config.NEO4J_USER}）")
        except exceptions.ServiceUnavailable as e:
            raise ConnectionError(f"图谱连接失败：Neo4j服务未启动或地址错误（{str(e)}）")
        except exceptions.AuthError:
            raise ConnectionError("图谱连接失败：用户名或密码错误")

    def close(self):
        """关闭图谱连接"""
        if self.driver:
            self.driver.close()
            print("知识图谱连接已关闭")

    def _create_entity(self, entity_name: str, entity_type: str) -> str:
        """创建单个实体（自动去重）：返回实体ID"""
        # 验证实体类型
        if entity_type not in config.ENTITY_TYPES:
            raise ValueError(f"无效实体类型：{entity_type}（可选：{list(config.ENTITY_TYPES.keys())}）")

        # 实体ID规则：类型_名称（避免重复）
        entity_id = f"{entity_type}_{entity_name.replace(' ', '_')}"
        entity_label = entity_type  # Neo4j节点标签（用英文类型名）
        entity_cn_type = config.ENTITY_TYPES[entity_type]  # 中文类型名（存储为属性）

        # Cypher：MERGE自动去重，SET补充属性
        query = f"""
        MERGE (e:{entity_label} {{id: $entity_id}})
        SET e.name = $entity_name, e.type_cn = $entity_cn_type
        RETURN e.id
        """

        with self.driver.session() as session:
            result = session.run(
                query,
                entity_id=entity_id,
                entity_name=entity_name,
                entity_cn_type=entity_cn_type
            )
            return result.single()["e.id"]

    def clear_all_data(self):
        """清理知识图谱中所有节点和关系（谨慎使用）"""
        with self.driver.session() as session:
            # 1. 删除所有关系（先删关系再删节点，避免外键约束问题）
            rel_delete_query = "MATCH ()-[r]->() DELETE r"
            rel_result = session.run(rel_delete_query)
            rel_count = rel_result.consume().counters.nodes_deleted  # 实际是关系删除数量

            # 2. 删除所有节点（按配置中的实体类型批量删除）
            node_types = list(config.ENTITY_TYPES.keys())
            node_delete_queries = [f"MATCH (n:{nt}) DELETE n" for nt in node_types]
            total_node_count = 0
            for query in node_delete_queries:
                node_result = session.run(query)
                total_node_count += node_result.consume().counters.nodes_deleted

            print(f"知识图谱清理完成：删除 {rel_count} 条关系，{total_node_count} 个节点")
    def create_fault_triples(self, processed_data: List[Dict]):
        """从处理后的数据创建故障三元组（部件-故障-原因-解决方案）"""
        if not processed_data:
            print("无有效数据可添加到知识图谱")
            return

        total_triples = 0
        with self.driver.session() as session:
            for item in processed_data:
                fault_desc = item["text"]
                metadata = item["metadata"]
                components = metadata["components"]  # 部件列表
                fault_types = metadata["fault_types"]  # 故障类型列表
                causes = metadata["causes"]  # 原因列表
                solutions = metadata["solutions"]  # 解决方案列表

                # 1. 创建故障实体（以故障描述为名称，类型为Fault）
                fault_id = self._create_entity(entity_name=fault_desc, entity_type="Fault")

                # 2. 部件 → 存在故障（Component - HAS_FAULT → Fault）
                for comp in components:
                    comp_id = self._create_entity(entity_name=comp, entity_type="Component")
                    self._create_relation(
                        source_id=comp_id,
                        target_id=fault_id,
                        rel_type="HAS_FAULT",
                        rel_cn=config.RELATION_TYPES["HAS_FAULT"]
                    )
                    total_triples += 1

                # 3. 故障 → 由原因引起（Fault - CAUSED_BY → Cause）
                for cause in causes:
                    cause_id = self._create_entity(entity_name=cause, entity_type="Cause")
                    self._create_relation(
                        source_id=fault_id,
                        target_id=cause_id,
                        rel_type="CAUSED_BY",
                        rel_cn=config.RELATION_TYPES["CAUSED_BY"]
                    )
                    total_triples += 1

                # 4. 故障 → 需要解决方案（Fault - REQUIRES_SOLUTION → Solution）
                for sol in solutions:
                    sol_id = self._create_entity(entity_name=sol, entity_type="Solution")
                    self._create_relation(
                        source_id=fault_id,
                        target_id=sol_id,
                        rel_type="REQUIRES_SOLUTION",
                        rel_cn=config.RELATION_TYPES["REQUIRES_SOLUTION"]
                    )
                    total_triples += 1

        print(f"知识图谱更新完成：新增 {total_triples} 条三元组")

    def _create_relation(self, source_id: str, target_id: str, rel_type: str, rel_cn: str):
        """创建实体间关系（自动去重）"""
        # 验证关系类型
        if rel_type not in config.RELATION_TYPES:
            raise ValueError(f"无效关系类型：{rel_type}（可选：{list(config.RELATION_TYPES.keys())}）")

        # Cypher：MERGE自动去重，SET中文关系名
        query = f"""
        MATCH (s {{id: $source_id}}), (t {{id: $target_id}})
        MERGE (s)-[r:{rel_type}]->(t)
        SET r.relation_cn = $rel_cn
        RETURN r
        """

        with self.driver.session() as session:
            session.run(
                query,
                source_id=source_id,
                target_id=target_id,
                rel_type=rel_type,
                rel_cn=rel_cn
            )

    def query_fault_knowledge(self, query_keywords: List[str], top_k: int = None) -> List[Dict]:
        """根据关键词查询故障相关知识（整合部件、原因、解决方案）"""
        top_k = top_k or config.KG_TOP_K
        if not query_keywords:
            return []

        # 拼接关键词查询条件（匹配实体名称包含任一关键词）
        keyword_conditions = " OR ".join([f"toLower(e.name) CONTAINS toLower('{kw}')" for kw in query_keywords])
        # Cypher：查询包含关键词的实体及其关联关系
        query = f"""
        MATCH (e)-[r]->(related)
        WHERE {keyword_conditions}
        RETURN 
            e.name AS entity_name,
            labels(e)[0] AS entity_type,
            r.relation_cn AS relation,
            related.name AS related_name,
            labels(related)[0] AS related_type
        LIMIT $top_k
        """

        with self.driver.session() as session:
            result = session.run(query, top_k=top_k)
            # 格式化结果（替换英文类型为中文）
            formatted_results = []
            for record in result:
                formatted_results.append({
                    "实体名称": record["entity_name"],
                    "实体类型": config.ENTITY_TYPES.get(record["entity_type"], record["entity_type"]),
                    "关系": record["relation"],
                    "关联实体名称": record["related_name"],
                    "关联实体类型": config.ENTITY_TYPES.get(record["related_type"], record["related_type"])
                })
            return formatted_results