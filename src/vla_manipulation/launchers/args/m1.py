"""注册评测、训练与验证子命令。"""

from argparse import ArgumentParser


def parser() -> ArgumentParser:
    """返回项目统一命令行解析器。"""
    cli = ArgumentParser(description="SmolVLA × LIBERO 训练与评测")
    subs = cli.add_subparsers(dest="command", required=True)
    for name, help_text in [
        ("setup", "检查设备、渲染和双视角首帧"),
        ("eval", "执行一个回合并核验视频"),
    ]:
        sub = subs.add_parser(name, help=help_text)
        sub.add_argument(
            "--device", choices=["cuda", "cpu"], help="覆盖模型配置中的设备"
        )
    verify = subs.add_parser(
        "verify", help="无参数复算公开实验，给两个编号则比对独立回合"
    )
    verify.add_argument("first", nargs="?")
    verify.add_argument("second", nargs="?")
    download = subs.add_parser(
        "download", help="安装复核附件，或准备 GPU 训练环境和资源"
    )
    mode = download.add_mutually_exclusive_group()
    mode.add_argument("--file", help="从本地 ZIP 安装复核附件")
    mode.add_argument(
        "--training",
        action="store_true",
        help="自动安装单卡依赖，检查渲染并预取训练及评测资产",
    )
    play = subs.add_parser("play", help="播放已核验的仿真回放")
    play.add_argument(
        "--video",
        choices=["baseline_failure", "improved_success", "long_horizon"],
        default="improved_success",
    )
    freeze = subs.add_parser("freeze", help="从完整结果创建匿名复核附件")
    freeze.add_argument("study")
    freeze.add_argument("model")
    freeze.add_argument("sources")
    batch = subs.add_parser("study", help="按冻结清单评测，按样本校验续跑")
    batch.add_argument("--development", action="store_true", help="仅执行开发样本")
    batch.add_argument("--limit", type=int, help="本次新增回合上限")
    batch.add_argument("--plan", action="store_true", help="只打印清单")
    audit = subs.add_parser("audit", help="按冻结基准清单独立复核结果")
    audit.add_argument("directory", help="包含 plan.json 的基准目录")
    audit.add_argument(
        "--progress", action="store_true", help="只核对完成情况，允许部分样本"
    )
    copy = subs.add_parser("archive", help="在 Colab 与 Drive 项目目录间复核 M1 证据")
    copy.add_argument("first")
    copy.add_argument("second")
    copy.add_argument("--restore", action="store_true", help="从 Drive 恢复")
    data = subs.add_parser("prepare-data", help="读取四任务示范并锁定训练划分")
    data.add_argument("--check", action="store_true", help="只校验本地示范缓存")
    train = subs.add_parser("train", help="训练共享无语言 ACT")
    train.add_argument("--until", type=int, help="截止到指定绝对更新步")
    train.add_argument("--resume", action="store_true", help="从最后一次完整保存继续")
    subs.add_parser("check-language", help="核验开发改写和冲突回退")
    check = subs.add_parser("check-schedule", help="使用开发记录诊断动作调度")
    check.add_argument("directory", help="开发清单目录")
    ablate = subs.add_parser("ablate", help="按登记条件执行五组配对比较")
    ablate.add_argument("--act-run", help="已完成的共享策略训练编号")
    ablate.add_argument("--development", action="store_true", help="仅使用独立开发初态")
    ablate.add_argument("--plan", action="store_true", help="仅显示清单")
    ablate.add_argument("--limit", type=int, help="本次新增回合上限")
    ablate.add_argument(
        "--curve", action="store_true", help="生成检查点开发成功率曲线的数据"
    )
    subs.add_parser("describe-model", help="从本地缓存核验基座权重和处理器")
    export = subs.add_parser("export-model", help="按验证选择导出独立推理包")
    export.add_argument("act_run")
    export.add_argument("directory")
    server = subs.add_parser("serve", help="从标准输入读取单客户端仿真请求")
    server.add_argument("directory")
    server.add_argument(
        "--group", choices=["act", "smolvla", "combined"], default="combined"
    )
    verify_model = subs.add_parser("verify-model", help="在开发初态验证交付策略与视频")
    verify_model.add_argument("directory")
    verify_model.add_argument(
        "--group", choices=["act", "smolvla", "combined"], default="combined"
    )
    tracking = subs.add_parser("track", help="从已核查的记录生成 SwanLab 指标")
    tracking.add_argument(
        "kind", choices=["language", "training", "benchmark", "controlled"]
    )
    tracking.add_argument("source")
    tracking.add_argument("--online", action="store_true", help="上传至独立项目")
    flow = subs.add_parser("reproduce", help="顺序执行并复核冻结实验")
    flow.add_argument(
        "--through",
        choices=["benchmark", "training", "curve", "pilot", "controlled"],
        default="controlled",
    )
    flow.add_argument("--plan", action="store_true", help="只核对版本和实验预算")
    render = subs.add_parser(
        "media", help="生成图片和带时间戳的回放，正式清单另存基座原句与改写对照"
    )
    render.add_argument("directory")
    render.add_argument("--development", action="store_true", help="只检查开发回放")
    charts = subs.add_parser("figures", help="复核完整实验，生成图表和逐种子清单")
    charts.add_argument("root", help="包含 studies 和 training 的归档输出目录")
    charts.add_argument("study", help="受控实验编号")
    return cli
