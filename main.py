import argparse
from qa_system import AeroEngineFaultQASystem

def main():
    # 解析命令行参数（仅保留核心参数）
    parser = argparse.ArgumentParser(description="航空发动机故障问答系统")
    parser.add_argument(
        '--data',
        type=str,
        default="fault_data_professional.csv",  # 默认加载当前目录的故障数据
        help="故障数据CSV文件路径（默认：fault_data.csv）"
    )
    args = parser.parse_args()

    # 初始化问答系统
    try:
        qa_system = AeroEngineFaultQASystem()
    except Exception as e:
        print(f"系统初始化失败：{str(e)}")
        return

    # 加载CSV数据（默认加载fault_data.csv）
    print(f"\n正在加载故障数据：{args.data}")
    load_success = qa_system.load_data_from_csv(args.data)
    if not load_success:
        print("警告：数据加载失败，系统将使用示例数据（若有）继续运行")

    # 交互问答循环
    print("\n===== 航空发动机故障问答系统 =====")
    print("支持查询示例：")
    print("  - 涡轮叶片振动异常是什么原因？")
    print("  - 燃烧室温度过高怎么解决？")
    print("  - 压气机异响涉及哪些部件？")
    print("输入 'quit' 或 '退出' 结束程序\n")

    try:
        while True:
            question = input("请输入您的问题：")
            # 退出条件
            if question.strip().lower() in ["quit", "退出", "q"]:
                print("正在退出系统...")
                break
            # 空输入跳过
            if not question.strip():
                continue
            # 获取并打印回答
            result = qa_system.answer_question(question)
            print(f"\n{result['answer']}\n")
            # 可选：打印上下文（调试用，注释可关闭）
            # print(f"【调试上下文】\n{result['context']}\n")
    except KeyboardInterrupt:
        print("\n\n程序被手动中断")
    finally:
        # 关闭系统（释放资源）
        qa_system.close()

if __name__ == "__main__":
    main()