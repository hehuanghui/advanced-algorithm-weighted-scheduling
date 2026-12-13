# 带收益任务调度课程项目

《高级算法设计与分析》参考题 02。小组成员：何煌辉、谭灿艺、朱文哲。

工具为一台设备选择互不冲突的任务，使收益总和最大。核心算法为自行编写的二分查找和动态规划，支持恢复具体任务列表；求解运行仅依赖 Python 标准库。项目独立于其他课程仓库。

仓库 https://github.com/hehuanghui/advanced-algorithm-weighted-scheduling

本次答辩使用 deliverables/02_scheduling-何煌辉谭灿艺朱文哲.pptx，第 6 页内嵌 42 秒本地终端录屏（慢放），备用视频为 deliverables/tool-demo.mp4。展示 5 分钟，问答 3 分钟。录屏已慢放，运行时间以实验记录为准。

## 快速运行

需要 Python 3.10 或更高版本。在**本目录**打开终端：

```powershell
python main.py schedule --tasks data/sample.tsv --out results/my_sample.tsv
python main.py verify --tasks data/sample.tsv --result results/my_sample.tsv
python -m unittest discover -s tests -v
```

若已创建项目虚拟环境且 `python` 指向 Windows 商店占位程序，直接替换为：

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

## Windows 实操复现

在项目根目录依次运行以下命令。脚本优先使用本地虚拟环境，未创建时调用系统 Python。

```powershell
.\demo.cmd 1
.\demo.cmd 2
.\demo.cmd 3
.\demo.cmd 4
```

依次查看反例输入、贪心结果、动态规划结果和十万条任务的核验结果。实操视频单独录制，重建报告不会覆盖视频。

## 交付材料

[六页报告](deliverables/report.pdf) · [含视频的答辩 PPT](deliverables/02_scheduling-何煌辉谭灿艺朱文哲.pptx) · [实操录屏](deliverables/tool-demo.mp4)

可选的材料重建步骤需要 Windows 黑体和 Consolas 字体，也可以配置 SCHEDULER_CJK_FONT 和 SCHEDULER_MONO_FONT 指向本地 TTF 文件。

```powershell
python -m pip install -r requirements-artifacts.txt
python scripts/build_artifacts.py
```

代码、测试与报告使用 AI 辅助制作。成员分工见报告第 6 页。
