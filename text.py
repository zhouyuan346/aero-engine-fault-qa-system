import csv
import random

# 基础数据池（基于CFM56-5B发动机结构与故障机理）
components = [
    # 核心部件
    "压气机,高压转子,叶片", "压气机,低压静子,机匣", "燃烧室,火焰筒", "燃烧室,燃油喷嘴",
    "涡轮,高压叶片", "涡轮,低压盘", "涡轮,导向器", "轴承,滚珠轴承", "轴承,滚棒轴承",
    # 辅助系统
    "燃油系统,高压泵", "燃油系统,燃油计量单元", "润滑系统,滑油泵", "润滑系统,油滤",
    "冷却系统,空气导管", "冷却系统,热交换器", "点火系统,点火电嘴", "控制系统,EEC",
    "控制系统,转速传感器", "排气系统,尾喷管", "附件传动系统,齿轮箱"
]

fault_types = [
    "振动异常", "温度过高", "压力波动", "流量不足", "异响",
    "泄漏", "磨损", "裂纹", "变形", "腐蚀", "烧蚀", "涂层剥落",
    "信号异常", "卡滞", "转速波动", "油位异常", "误报"
]

# 原因库（按故障机理分类）
causes = {
    "机械原因": [
        "安装间隙超差", "部件不平衡", "轴承游隙过大", "紧固螺栓松动",
        "齿轮啮合不良", "轴系不对中", "密封件老化", "材料疲劳损伤"
    ],
    "气动热力原因": [
        "气流激振", "气动弹性失稳", "燃烧不均匀", "热应力集中",
        "冷却气流不足", "边界层分离", "燃油雾化不良", "局部超温"
    ],
    "系统原因": [
        "传感器校准漂移", "EEC参数设置错误", "线路接触不良", "液压油污染",
        "滑油粘度超标", "过滤器堵塞", "电磁阀卡滞", "作动器响应延迟"
    ],
    "环境原因": [
        "吸入沙尘颗粒", "湿度超标导致腐蚀", "大气温度过高", "结冰堵塞",
        "盐雾侵蚀", "外来物损伤(FOD)", "长时间停放氧化"
    ]
}

# 解决方案库（按维修类型分类）
solutions = {
    "维修类": [
        "重新校准安装间隙", "动平衡调整", "轴承预紧力调整", "紧固松动部件",
        "研磨密封面", "清洗疏通通道", "线路导通性修复", "传感器重新校准"
    ],
    "更换类": [
        "更换疲劳部件", "更换老化密封件", "更换损伤轴承", "更换堵塞过滤器",
        "更换失效传感器", "更换磨损齿轮", "更换烧蚀火焰筒", "更换腐蚀导管"
    ],
    "调整类": [
        "优化EEC控制参数", "调整燃油流量曲线", "修正点火正时", "调整冷却气流量",
        "优化叶尖间隙", "调整作动器行程", "修正齿轮啮合间隙", "调整液压系统压力"
    ],
    "检测类": [
        "涡流探伤检测裂纹", "超声检测内部缺陷", "渗透检测表面损伤", "热像仪检测热点",
        "振动频谱分析", "油液光谱分析", "气密性测试", "模态测试验证"
    ]
}

# 故障描述模板（结合运行阶段与现象）
desc_templates = [
    "{component}在{phase}出现{fault_type}，{feature}",
    "{phase}时{component}{fault_type}，导致{consequence}",
    "{component}{fault_type}在{phase}加剧，{trend}",
    "检测到{component}{fault_type}，{phase}时特征最明显"
]

# 描述补充信息（专业场景化）
phases = ["起飞阶段", "巡航阶段", "下降阶段", "慢车状态", "启动过程", "加速过程"]
features = ["伴随高频异响", "振动值超过20mm/s", "温度超出红线50℃", "压力波动幅度±15%", "流量下降约30%"]
consequences = ["发动机推力损失约5%", "EEC触发三级告警", "无法达到额定转速", "振动超限自动停车"]
trends = ["随运行时间延长逐渐恶化", "随外界温度升高更明显", "经多次循环后趋于稳定", "在特定工况下周期性出现"]


def generate_fault_record():
    """生成单条符合专业逻辑的故障记录"""
    comp = random.choice(components)
    fault = random.choice(fault_types)

    # 随机选择模板并填充
    template = random.choice(desc_templates)
    phase = random.choice(phases)
    if "feature" in template:
        desc = template.format(
            component=comp.split(",")[0],
            phase=phase,
            fault_type=fault,
            feature=random.choice(features)
        )
    elif "consequence" in template:
        desc = template.format(
            component=comp.split(",")[0],
            phase=phase,
            fault_type=fault,
            consequence=random.choice(consequences)
        )
    elif "trend" in template:
        desc = template.format(
            component=comp.split(",")[0],
            phase=phase,
            fault_type=fault,
            trend=random.choice(trends)
        )
    else:
        desc = template.format(
            component=comp.split(",")[0],
            phase=phase,
            fault_type=fault
        )

    # 按故障类型匹配合理原因（提升逻辑性）
    cause_list = []
    if fault in ["振动异常", "异响", "转速波动"]:
        cause_list += random.sample(causes["机械原因"], 1)
        cause_list += random.sample(causes["气动热力原因"], 1)
    elif fault in ["温度过高", "烧蚀", "涂层剥落"]:
        cause_list += random.sample(causes["气动热力原因"], 2)
    elif fault in ["泄漏", "油位异常", "卡滞"]:
        cause_list += random.sample(causes["机械原因"], 2)
    elif fault in ["信号异常", "误报"]:
        cause_list += random.sample(causes["系统原因"], 2)
    else:
        # 通用情况：混合2-3类原因
        cause_categories = random.sample(list(causes.keys()), 2)
        cause_list += random.sample(causes[cause_categories[0]], 1)
        cause_list += random.sample(causes[cause_categories[1]], 1)
    cause = ",".join(list(set(cause_list)))  # 去重

    # 按原因匹配解决方案（逻辑对应）
    solution_list = []
    if "机械原因" in [k for k, v in causes.items() if any(c in v for c in cause_list)]:
        solution_list += random.sample(solutions["维修类"], 1)
        solution_list += random.sample(solutions["更换类"], 1)
    if "气动热力原因" in [k for k, v in causes.items() if any(c in v for c in cause_list)]:
        solution_list += random.sample(solutions["调整类"], 1)
    if "系统原因" in [k for k, v in causes.items() if any(c in v for c in cause_list)]:
        solution_list += random.sample(solutions["检测类"], 1)
    solution = ",".join(list(set(solution_list)))  # 去重

    return [desc, comp, fault, cause, solution]


# 生成约5万字数据（500条，每条约100字）
num_records = 5000
headers = ['故障描述', '部件', '故障类型', '原因', '解决方案']

# 写入CSV
with open('fault_data_professional.csv', 'w', encoding='utf-8', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(headers)
    for _ in range(num_records):
        writer.writerow(generate_fault_record())

print(f"已生成 {num_records} 条专业模拟数据，保存至 fault_data_professional.csv（约5.2万字）")