import os
import re
import jieba
import pandas as pd
from typing import List, Dict
from config import config

# 后续代码保持不变...


class AeroEngineDataProcessor:
    """航空发动机故障数据处理器：清洗、分词、关键信息提取"""

    def __init__(self):
        # 加载停用词
        self.stopwords = self._load_stopwords("stopwords.txt")
        # 加载航空领域专业词汇（增强分词准确性）
        self._add_domain_words()

    def _load_stopwords(self, file_path: str) -> set:
        """加载停用词表"""
        if not os.path.exists(file_path):
            print(f"警告：停用词文件 {file_path} 不存在，将跳过停用词过滤")
            return set()
        with open(file_path, "r", encoding="utf-8") as f:
            return set([line.strip() for line in f.readlines()])

    def _add_domain_words(self):
        """将航空领域词汇添加到结巴分词词典"""
        for word in config.DOMAIN_WORDS:
            jieba.add_word(word, freq=1000)  # 高频率确保优先分词

    def clean_text(self, text: str) -> str:
        """清洗文本：保留中文、字母、关键标点，去除乱码和多余空格"""
        if not isinstance(text, str):
            text = str(text)
        # 保留中文、字母、数字、常见标点（，。;；：？!）
        text = re.sub(r"[^\u4e00-\u9fa5a-zA-Z0-9，。;；：？!]", " ", text)
        # 合并多余空格
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def segment_text(self, text: str) -> List[str]:
        """中文分词：过滤停用词和短词（长度<2）"""
        text = self.clean_text(text)
        words = jieba.cut(text, cut_all=False)  # 精确分词
        return [word for word in words if word not in self.stopwords and len(word) >= 2]

    def extract_keywords(self, text: str, top_n: int = 5) -> List[str]:
        """提取关键词：基于词频统计（简化版，优先领域词汇）"""
        words = self.segment_text(text)
        if not words:
            return []
        # 词频统计（领域词汇优先排序）
        word_count = {}
        for word in words:
            # 领域词汇权重加倍
            weight = 2 if word in config.DOMAIN_WORDS else 1
            word_count[word] = word_count.get(word, 0) + weight
        # 按权重排序，取前N个
        sorted_words = sorted(word_count.items(), key=lambda x: x[1], reverse=True)
        return [word for word, _ in sorted_words[:top_n]]

    def process_csv_data(self, csv_path: str) -> List[Dict]:
        """处理CSV故障数据：验证格式、清洗内容、结构化输出"""
        # 读取CSV
        try:
            df = pd.read_csv(csv_path, encoding="utf-8")
        except Exception as e:
            raise ValueError(f"读取CSV失败：{str(e)}")

        # 验证必要列（与1.py生成的列名对齐）
        required_cols = ["故障描述", "部件", "故障类型", "原因", "解决方案"]
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            raise ValueError(f"CSV缺少必要列：{', '.join(missing_cols)}（需包含{', '.join(required_cols)}）")

        # 处理每一行数据
        processed_data = []
        for idx, row in df.iterrows():
            # 清洗各字段
            fault_desc = self.clean_text(row["故障描述"])
            components = [self.clean_text(comp) for comp in str(row["部件"]).split(",") if comp.strip()]
            fault_types = [self.clean_text(ft) for ft in str(row["故障类型"]).split(",") if ft.strip()]
            causes = [self.clean_text(cause) for cause in str(row["原因"]).split(",") if cause.strip()]
            solutions = [self.clean_text(sol) for sol in str(row["解决方案"]).split(",") if sol.strip()]

            # 结构化存储
            processed_data.append({
                "text": fault_desc,  # 故障描述（向量库索引文本）
                "metadata": {
                    "row_idx": idx,
                    "components": components,
                    "fault_types": fault_types,
                    "causes": causes,
                    "solutions": solutions
                }
            })

        print(f"成功处理CSV：{csv_path}，共 {len(processed_data)} 条有效记录")
        return processed_data