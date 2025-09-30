from neo4j import GraphDatabase
import argparse
from config import config  # 假设config中包含Neo4j连接信息


class KnowledgeGraphCleaner:
    def __init__(self, uri, user, password):
        """初始化Neo4j连接"""
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        """关闭数据库连接"""
        self.driver.close()

    def clear_all(self):
        """清理所有节点和关系（全量清理）"""
        with self.driver.session() as session:
            # 先删除所有关系
            rel_result = session.run("MATCH ()-[r]->() DELETE r")
            rel_count = rel_result.consume().counters.relationships_deleted

            # 再删除所有节点
            node_result = session.run("MATCH (n) DELETE n")
            node_count = node_result.consume().counters.nodes_deleted

            print(f"全量清理完成：删除 {rel_count} 条关系，{node_count} 个节点")
        return rel_count, node_count

    def clear_by_entity_type(self, entity_type):
        """按实体类型清理（删除指定类型的所有实体及关联关系）"""
        with self.driver.session() as session:
            # 使用DETACH DELETE同时删除实体及其关联关系
            result = session.run(f"MATCH (n:{entity_type}) DETACH DELETE n")
            count = result.consume().counters.nodes_deleted

            print(f"按类型清理完成：删除 {count} 个 {entity_type} 类型实体及关联关系")
        return count

    def clear_by_condition(self, entity_type, property_key, condition):
        """按属性条件清理（如删除满足特定条件的实体）"""
        query = f"""
            MATCH (n:{entity_type})
            WHERE n.{property_key} {condition}
            DETACH DELETE n
        """

        with self.driver.session() as session:
            result = session.run(query)
            count = result.consume().counters.nodes_deleted

            print(f"按条件清理完成：删除 {count} 个符合条件的 {entity_type} 实体")
        return count

    def batch_clear_all(self, batch_size=1000):
        """分批清理（适用于大数据量场景，避免内存溢出）"""
        with self.driver.session() as session:
            total_rel = 0
            total_node = 0

            # 分批删除关系
            print("开始清理关系...")
            while True:
                rel_result = session.run(
                    f"MATCH ()-[r]->() WITH r LIMIT {batch_size} DELETE r RETURN count(r) as cnt"
                )
                rel_count = rel_result.single()["cnt"]
                total_rel += rel_count
                if rel_count == 0:
                    break
                print(f"已清理 {total_rel} 条关系（当前批次：{rel_count}）")

            # 分批删除节点
            print("\n开始清理节点...")
            while True:
                node_result = session.run(
                    f"MATCH (n) WITH n LIMIT {batch_size} DELETE n RETURN count(n) as cnt"
                )
                node_count = node_result.single()["cnt"]
                total_node += node_count
                if node_count == 0:
                    break
                print(f"已清理 {total_node} 个节点（当前批次：{node_count}）")

            print(f"\n分批清理完成：共删除 {total_rel} 条关系，{total_node} 个节点")
        return total_rel, total_node


if __name__ == "__main__":
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="知识图谱清理工具")
    parser.add_argument("--mode", required=True,
                        choices=["all", "type", "condition", "batch"],
                        help="清理模式：all(全量), type(按实体类型), condition(按条件), batch(分批全量)")
    parser.add_argument("--entity-type", help="实体类型（mode=type或condition时必填）")
    parser.add_argument("--property", help="属性名（mode=condition时必填）")
    parser.add_argument("--condition", help="条件表达式（mode=condition时必填，如'< 2020'）")
    parser.add_argument("--batch-size", type=int, default=1000, help="分批大小（mode=batch时使用）")

    args = parser.parse_args()

    # 初始化清理器（从配置文件获取连接信息）
    cleaner = KnowledgeGraphCleaner(
        uri=config.NEO4J_URI,
        user=config.NEO4J_USER,
        password=config.NEO4J_PASSWORD
    )

    try:
        # 根据不同模式执行清理
        if args.mode == "all":
            cleaner.clear_all()

        elif args.mode == "type":
            if not args.entity_type:
                raise ValueError("使用type模式时必须指定--entity-type参数")
            cleaner.clear_by_entity_type(args.entity_type)

        elif args.mode == "condition":
            if not (args.entity_type and args.property and args.condition):
                raise ValueError("使用condition模式时必须指定--entity-type、--property和--condition参数")
            cleaner.clear_by_condition(args.entity_type, args.property, args.condition)

        elif args.mode == "batch":
            cleaner.batch_clear_all(args.batch_size)

    except Exception as e:
        print(f"清理失败：{str(e)}")

    finally:
        # 确保连接关闭
        cleaner.close()
