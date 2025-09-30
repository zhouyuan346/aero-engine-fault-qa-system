import os
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Tuple
from config import config


class AeroEngineVectorDB:
    """航空发动机故障向量数据库：基于FAISS，支持中文文本嵌入与检索"""

    def __init__(self):
        # 初始化嵌入模型（中文模型，适配航空领域）
        self.embedding_model = SentenceTransformer(config.VECTOR_EMBEDDING_MODEL)
        self.vector_dim = self.embedding_model.get_sentence_embedding_dimension()

        # 初始化存储路径（自动创建目录）
        os.makedirs(config.VECTOR_DB_PATH, exist_ok=True)
        self.index_path = os.path.join(config.VECTOR_DB_PATH, "fault_index.faiss")
        self.data_path = os.path.join(config.VECTOR_DB_PATH, "fault_data.npy")

        # 加载或初始化索引
        self._load_or_init_index()

    def _load_or_init_index(self):
        """加载已有索引或初始化新索引"""
        if os.path.exists(self.index_path) and os.path.exists(self.data_path):
            # 加载现有数据
            self.index = faiss.read_index(self.index_path)
            self.data = np.load(self.data_path, allow_pickle=True).tolist()
            print(f"向量库加载完成：{len(self.data)} 条故障记录，维度 {self.vector_dim}")
        else:
            # 初始化新索引（L2距离，适合中小规模数据）
            self.index = faiss.IndexFlatL2(self.vector_dim)
            self.data = []  # 存储格式：[{"text": 故障描述, "metadata": 元数据}]
            print(f"初始化新向量库：路径 {config.VECTOR_DB_PATH}，维度 {self.vector_dim}")

    def _generate_embeddings(self, texts: List[str]) -> np.ndarray:
        """生成文本嵌入向量（批量处理）"""
        return self.embedding_model.encode(
            texts,
            batch_size=8,
            show_progress_bar=False,
            convert_to_numpy=True
        )

    def add_data(self, processed_data: List[Dict]):
        """添加处理后的故障数据到向量库（文本→向量→索引）"""
        if not processed_data:
            print("无有效数据可添加到向量库")
            return

        # 提取文本和元数据
        texts = [item["text"] for item in processed_data]
        metadatas = [item["metadata"] for item in processed_data]

        # 生成向量
        embeddings = self._generate_embeddings(texts)

        # 添加到FAISS索引
        self.index.add(embeddings)

        # 存储原始文本和元数据（与向量一一对应）
        for text, metadata in zip(texts, metadatas):
            self.data.append({"text": text, "metadata": metadata})

        # 保存索引和数据
        self.save()
        print(f"向量库更新完成：新增 {len(processed_data)} 条记录，总记录数 {len(self.data)}")

    def search(self, query: str, top_k: int = None) -> List[Dict]:
        """检索相似故障记录：输入查询文本，返回Top-K结果"""
        top_k = top_k or config.VECTOR_TOP_K
        if len(self.data) == 0:
            return []

        # 生成查询向量
        query_vector = self._generate_embeddings([query])

        # FAISS检索（返回距离和索引）
        distances, indices = self.index.search(query_vector, top_k)

        # 整理结果（距离越小越相似，添加相似度得分）
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx < len(self.data):  # 防止索引越界
                item = self.data[idx]
                # 计算相似度（L2距离转0-1得分：得分=1/(1+距离)）
                similarity = 1.0 / (1.0 + dist)
                results.append({
                    "text": item["text"],
                    "metadata": item["metadata"],
                    "similarity": round(similarity, 4),
                    "distance": round(dist, 4)
                })

        return results

    def save(self):
        """保存索引和数据到本地"""
        faiss.write_index(self.index, self.index_path)
        np.save(self.data_path, self.data)

    def clear(self):
        """清空向量库（谨慎使用）"""
        self.index = faiss.IndexFlatL2(self.vector_dim)
        self.data = []
        self.save()
        print("向量库已清空")