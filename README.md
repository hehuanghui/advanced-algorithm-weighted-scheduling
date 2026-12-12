# 带收益任务调度课程项目

《高级算法设计与分析》参考题 02。小组成员：何煌辉、谭灿艺、朱文哲。

工具为一台设备选择互不冲突的任务，使收益总和最大。核心算法为自行编写的二分查找和动态规划，支持恢复具体任务列表；求解运行仅依赖 Python 标准库。项目独立于其他课程仓库。

仓库 https://github.com/hehuanghui/advanced-algorithm-weighted-scheduling

本次答辩使用 deliverables/scheduling.pptx，第 6 页内嵌 42 秒命令回放，备用视频为 deliverables/tool-demo.mp4。展示 5 分钟，问答 3 分钟。材料重建脚本仅重建 PDF、旧版 HTML 与长视频。

## 快速运行

需要 Python 3.10 或更高版本。在**本目录**打开终端：

```powershell
python main.py schedule --tasks data/sample.tsv --out results/my_sample.tsv
python main.py verify --tasks data/sample.tsv --result results/my_sample.tsv
python -m unittest discover -s tests -v
```

本机已经准备好 `.venv`，如果 `python` 指向 Windows 商店占位程序，直接替换为：

```powershell
.\.venv\Scripts\python.exe main.py schedule --tasks data/sample.tsv --out results/my_sample.tsv
```

新机器可以安装 Python 后直接运行上述命令；核心求解无需 `pip install`。`.venv` 不上传 GitHub，不能从其他电脑复制使用。

样例输出：

```text
max_value  selected_count  selected_ids
11         3               T1,T2,T4
```

实际文件使用制表符分隔。多种最优解均合法，本实现对收益相同的转移选择跳过当前任务，使结果可重复。

## 输入输出约定

输入 TSV 表头严格为 `task_id<TAB>start<TAB>end<TAB>value`。时间、收益为整数，`start < end`、`value > 0`；ID 唯一且不能包含英文逗号、制表符或换行。负开始时间在数学上合法。UTF-8 和 UTF-8 BOM 都可读。

采用半开区间 `[start,end)`，前一任务 `end <=` 后一任务 `start` 就兼容。空任务集（只有表头）的最优收益是 0。程序拒绝覆盖输入文件。

输出为一行结果 TSV：`max_value`、`selected_count`、`selected_ids`，ID 用英文逗号分隔，按执行时间排列。格式错误或验证失败时退出码为 2，错误写入标准错误；成功退出码为 0。

## 算法与对照

| 参数 | 含义 | 最坏时间 | 额外空间 |
| --- | --- | --- | --- |
| `--algorithm dp` | 排序＋手写二分前驱＋DP＋回溯，默认 | O(n log n) | O(n) |
| `--algorithm linear` | 排序＋向前逐个扫描前驱＋DP | O(n²) | O(n) |
| `--algorithm greedy` | 最早结束优先，仅供比较，无最优保证 | O(n log n) | O(n) |
| `--algorithm bruteforce` | 独立子集枚举，最多 20 个任务 | O(n·2ⁿ) | O(n) |

`verify` 检查 ID、重复、收益、数量和区间冲突，再与 DP 目标值比较。它依赖同一 DP，不能独立证明其实现正确；独立小实例枚举和正确性证明承担这一职责。完整推导见 [算法说明](docs/ALGORITHM.md)。

```powershell
python main.py schedule --tasks data/greedy_counterexample.tsv --algorithm greedy --out results/my_greedy.tsv
python main.py schedule --tasks data/greedy_counterexample.tsv --out results/my_optimal.tsv
python main.py schedule --tasks data/stress_100k/tasks.tsv --out results/my_stress.tsv
python main.py verify --tasks data/stress_100k/tasks.tsv --result results/my_stress.tsv
```

反例中贪心选择 A、B、D，收益 3；DP 选择 C、D，收益 11。对贪心结果运行 `verify` 应返回“feasible but suboptimal”，这是预期行为。

## 实验复现

```powershell
python benchmark.py --repeats 5
python scripts/demo.py
```

共 5 组教师正式数据（131,000 条任务）、教师反例以及课程样例。数据为课程提供的模拟数据，不含标准答案。本仓库只复制调度题数据，保留原有说明；未上传其他题数据及教师作业说明 DOCX。

`benchmark.py` 记录一次预热和五次计时，保存全部原始测量及中位数、最小值、最大值。读取时间与求解时间分开；求解包含排序、查找、DP、回溯；总时间为读取与求解之和，不含验证和写出。内存用单独一次 `tracemalloc` 记录读取＋求解的 Python 分配峰值，**不是进程 RSS**。规模实验只测内存中求解；对抗实验各跑三次，不与端到端时间混用。

正式数据只到 1,000、10,000、100,000 三档，因此另取同一个 stress 文件的嵌套前缀进行规模对照；额外构造全重叠区间，展示线性前驱扫描的二次方最坏行为。未对 100,000 条执行朴素二次方基线。

实测结果在 [汇总表](results/benchmark_summary.tsv)、[原始测量](results/benchmark_raw.tsv)、[环境与数据哈希](results/environment.json)。这些是本机一次实验批次，复跑时速度会改变；目标值应保持一致。

## 交付材料

| 文件 | 用途 |
| --- | --- |
| `deliverables/report.pdf` | 6 页课程报告 |
| `deliverables/defense.html` | 离线答辩展示，浏览器直接打开，方向键切页 |
| `deliverables/demo.mp4` | 基于真实 CLI 输出制作的字幕演示，无人声 |
| `results/demo_transcript.json` | 视频对应的实际命令及输出 |
| `docs/REPRODUCE.md` | 三人复现、讲解、贡献确认指南 |
| `docs/PLAN.md` | 要求对应、分工、验收和推进步骤 |
| `docs/DEFENSE.md` | 5 分钟展示与 3 分钟问答讲稿 |

报告和演示可重新生成（核心程序不需要这些依赖）：

```powershell
python -m pip install -r requirements-artifacts.txt
python scripts/build_artifacts.py
```

本机 `.venv` 用 uv 管理，无 pip 时执行 `uv pip install --python .venv/Scripts/python.exe -r requirements-artifacts.txt`。生成脚本优先使用 Windows 黑体与 Consolas；非 Windows 可设置 `SCHEDULER_CJK_FONT` 和 `SCHEDULER_MONO_FONT` 指向本地 TTF 字体。生成视频需 imageio-ffmpeg 包所带 FFmpeg。`scripts/reproduce.ps1` 可在本机一键运行测试、实验、真实演示和材料生成。

## 提交前确认

代码、测试、实验和材料由 AI 辅助制作。三位成员尚需按复现指南实际运行并理解代码，再据真实参与情况确认报告中的成员贡献安排；不要把建议分工当作已经完成的个人工作。课程实际允许的 AI 使用及披露要求以教师规定为准。

仓库默认私有；教师需要被授予读取权限，或由仓库所有者按课程要求调整可见性。答辩须现场运行，视频不能替代现场演示。
