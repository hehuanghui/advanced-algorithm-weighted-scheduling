# 三人复现与讲解指南

先独立运行，再交叉讲解。提交前每人至少走完第一轮，不能只播放现成视频。

## 第一轮 每人均需完成

1. 从新建的独立仓库克隆，进入仓库根目录；安装Python 3.10+。核心工具无第三方依赖。
2. `python -m unittest discover -s tests -v`：应有9个测试方法通过，其中一个包含200组随机实例与独立枚举对照；不要误说只有9个输入样例。
3. `python main.py schedule --tasks data/sample.tsv --out results/my_sample.tsv`：打开TSV，核对收益11、数量3、T1/T2/T4，说明端点相接为什么合法。
4. 分别用 `--algorithm greedy` 和默认DP运行 `data/greedy_counterexample.tsv`：解释3与11的差别。
5. 运行100,000条数据并用`verify`核验；目标值应为1,253,115，选中12,460条。时间不要求与报告相同。
6. 打开 `deliverables/report.pdf`、`scheduling.pptx`、`tool-demo.mp4`，逐项核对数字和命令。

## 第二轮 按建议主责深入

**何煌辉**：逐行阅读`core.py`。手算样例排序后每一项的`pred`、`include`、`dp`与`take`；给谭灿艺解释为什么`dp[j+1]`不会越界、为什么搜索不包括当前任务、收益相同时为什么跳过也正确。

**谭灿艺**：阅读`tests/test_scheduler.py`和`benchmark.py`。亲自加入一组有相同结束时间的测试，解释独立子集枚举为什么不依赖DP；重跑benchmark，对比原始计时与汇总表，检查每组重复次数。额外测试属于实际参与后可记录的工作。

**朱文哲**：阅读`ALGORITHM.md`，不看稿完成“含当前任务/不含当前任务”的归纳证明；解释为什么稀疏数据扫描可能更快、为什么内存数据不是RSS、为什么教师标准答案没有被核对。按DEFENSE排练并修正文稿中不自然的讲法。

## 第三轮 交叉验收

每人换一个模块讲解2分钟。随机提问：把`<=`改成`<`会发生什么？只记录最优收益如何输出任务？选择数更多是否收益更高？多设备还能直接使用同一递推吗？不能回答的地方重新读代码并手算。

将真实复现日期、Python版本、命令、结果与个人改动写入 `CONTRIBUTIONS.md`，必要时提交各自Git commit。报告中的贡献安排必须在三人确认后转成实际贡献描述。

## 本机完整复现

当前机器已建立本项目独立虚拟环境，PowerShell在本目录运行：

```powershell
.\scripts\reproduce.ps1
```

完整流程会重新生成实验和报告，耗时比快速求解长。报告中的计时自动读取新结果。新机器若不需重建PDF和视频，不必安装材料生成依赖。

## 排错

| 现象 | 处理 |
| --- | --- |
| `ModuleNotFoundError: scheduler` | 进入仓库根目录后执行，不在父目录运行测试 |
| `Python was not found` | 安装Python，或本机用`.venv/Scripts/python.exe`，避免商店占位程序 |
| 输出贪心文件后`verify`失败 | 反例上的预期行为，验证器要求收益也最优 |
| 视频或PDF不能重建 | 核心程序不受影响；安装`requirements-artifacts.txt`并配置字体 |
| 本地时间与报告不同 | 检查计时范围、硬件、后台负载；关注目标值与趋势，不要求毫秒数一致 |
| 克隆私有仓库失败 | 仓库所有者授予组员或教师读取权限 |
