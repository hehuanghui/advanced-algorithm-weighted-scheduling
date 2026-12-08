"""Build a six-page PDF, offline defense and captioned CLI demo from real results."""
import csv
import html
import json
import os
import subprocess
import textwrap
from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Preformatted
from PIL import Image, ImageDraw, ImageFont
import pymupdf
import imageio_ffmpeg

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'deliverables'
BUILD=ROOT/'.build'
OUT.mkdir(exist_ok=True)
BUILD.mkdir(exist_ok=True)
CJK=Path(os.environ.get('SCHEDULER_CJK_FONT','C:/Windows/Fonts/simhei.ttf'))
MONO=Path(os.environ.get('SCHEDULER_MONO_FONT','C:/Windows/Fonts/consola.ttf'))
if not CJK.exists() or not MONO.exists():
    raise SystemExit('Set SCHEDULER_CJK_FONT and SCHEDULER_MONO_FONT to available TTF files.')
pdfmetrics.registerFont(TTFont('CJK',str(CJK)))
pdfmetrics.registerFont(TTFont('Mono',str(MONO)))


def read_table(name):
    with (ROOT/'results'/name).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f,delimiter='\t'))


ROWS=read_table('benchmark_summary.tsv')
ENV=json.loads((ROOT/'results/environment.json').read_text(encoding='utf-8'))
LOOKUP={(r['dataset'],r['algorithm']):r for r in ROWS}
NAMES=['medium_1k','large_10k','dense_10k','sparse_10k','stress_100k']
SCALE=read_table('scaling.tsv')
ADVERSARIAL=read_table('adversarial.tsv')
STRESS=LOOKUP['stress_100k','dp']
STYLE=ParagraphStyle('Body',fontName='CJK',fontSize=10.5,leading=17,spaceAfter=9,wordWrap='CJK')
H1=ParagraphStyle('Heading',parent=STYLE,fontSize=18,leading=24,spaceBefore=2,spaceAfter=15,textColor=colors.HexColor('#143746'))
H2=ParagraphStyle('Subheading',parent=STYLE,fontSize=12.5,leading=19,spaceBefore=10,spaceAfter=7,textColor=colors.HexColor('#143746'))
SMALL=ParagraphStyle('Small',parent=STYLE,fontSize=8.5,leading=13,spaceAfter=6)
CODE=ParagraphStyle('Code',fontName='Mono',fontSize=8.2,leading=12,spaceAfter=9)


def p(text,style=STYLE):
    # Windows SimHei lacks the superscript 2/n glyphs; keep formulas legible.
    text=text.replace('²','^2').replace('ⁿ','^n')
    return Paragraph(html.escape(text).replace('\n','<br/>'),style)


def table(headers,rows,widths):
    data=[[p(str(v),SMALL) for v in headers]]+[[p(str(v),SMALL) for v in row] for row in rows]
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e3edf0')),
        ('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),.7,colors.HexColor('#8ca4aa')),
        ('LINEBELOW',(0,1),(-1,-1),.3,colors.HexColor('#d8e1e3')),
        ('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),4),
    ]))
    return t


def header(canvas,doc):
    canvas.saveState()
    canvas.setFont('CJK',8)
    canvas.setFillColor(colors.HexColor('#60717a'))
    canvas.drawString(48,813,'高级算法设计与分析  /  参考题 02')
    canvas.drawRightString(547,29,f'{doc.page} / 6')
    canvas.drawString(48,29,'何煌辉  谭灿艺  朱文哲')
    canvas.restoreState()


def build_pdf():
    story=[]
    def add(text,style=STYLE): story.append(p(text,style))
    def page(title):
        if story: story.append(PageBreak())
        add(title,H1)
    page('带收益任务调度算法设计与实验')
    add('小组成员：何煌辉、谭灿艺、朱文哲。选题：02_scheduling。',SMALL)
    add('摘要',H2)
    add(f'针对单设备带收益区间调度，采用结束时间排序、二分前驱查找及动态规划，在 O(n log n) 时间和 O(n) 额外空间内获得最大收益，并恢复可执行任务列表。工具使用 Python 标准库，实现输入校验和结果核验。通过独立子集枚举对照、边界测试以及五组正式数据验证实现；在100,000条任务上得到总收益1,253,115，选择12,460条任务，本机读取加求解中位耗时{float(STRESS["total_ms_median"]):.2f}毫秒。贪心反例和分布实验表明，最大任务数量与最大收益不同，最坏复杂度与具体运行速度也需分开解释。')
    add('1 问题定义与输入输出',H2)
    add('一台设备同一时刻最多执行一个任务。每个任务 j 给定唯一标识、开始时间 s_j、结束时间 f_j 及收益 v_j，满足 s_j < f_j、v_j > 0，均为整数。任务不可抢占。目标是选择区间互不重叠的集合 S，使 Σ(j∈S)v_j 最大；不是最大化任务数量。采用半开区间 [s_j,f_j)，因此 f_i = s_j 时可连续执行。')
    add('输入为带表头 TSV：task_id、start、end、value。输出为 max_value、selected_count、selected_ids，任务 ID 用英文逗号连接，按执行时间排列。多种最优方案任选其一。空输入集返回收益0、数量0；非法区间、非正收益和重复ID均报错。')
    story.append(table(['任务','区间','收益'],[['T1','[0,3)',5],['T2','[3,5)',4],['T3','[0,5)',8],['T4','[5,6)',2]],[100,190,209]))
    add('课程样例选择 T1、T2、T4，总收益11；选择 T3、T4 只有10。这个小样例同时检验端点相接规则和任务列表回溯。',SMALL)
    add('2 为什么不能直接采用贪心',H2)
    add('教师提供的反例中，A=[0,2)、B=[2,4)、C=[0,4)、D=[4,5)，对应收益1、1、10、1。最早结束优先得到 A、B、D，收益3；最优为 C、D，收益11。贪心得到更多任务，但收益更低。因此将其作为比较基线，而不作为精确求解算法。')
    page('3 动态规划与正确性分析')
    add('3.1 状态、前驱与转移',H2)
    add('按 (结束时间,开始时间,ID) 升序排列任务，以1为起点编号。定义 p(j) 为 j 之前结束时间不晚于 s_j 的最大任务下标，不存在则为0；OPT(j) 表示前 j 个任务能获得的最大收益。结束时间有序，可用二分查找求最右兼容前驱。')
    add('OPT(0) = 0\nOPT(j) = max{ OPT(j-1), v_j + OPT(p(j)) }')
    story.append(Preformatted('sort tasks by (end, start, id)\ndp[0] = 0\nfor i = 0 .. n-1:\n    j = rightmost end <= start[i] in [0, i), or -1\n    pred[i] = j\n    take[i] = value[i] + dp[j+1] > dp[i]\n    dp[i+1] = max(dp[i], value[i] + dp[j+1])\ni = n-1\nwhile i >= 0:\n    if take[i]: append task[i]; i = pred[i]\n    else: i = i-1\nreverse(selected); return dp[n], selected',CODE))
    add('源码任务下标从0开始，dp长度为n+1，所以前驱j对应dp[j+1]。二分上界为i，不包括当前任务；相等结束时间必须纳入兼容前驱。收益相同的转移跳过当前任务，保持输出确定性。',SMALL)
    add('3.2 正确性证明',H2)
    add('对前 j 个任务的任一最优解分类：若不含 j，收益最多为 OPT(j-1)；若含 j，其余任务都在前 p(j) 项中，收益最多为 v_j+OPT(p(j))。反过来，这两个候选都对应合法方案：前 j-1 项最优解可直接采用，前 p(j) 项最优解可接上 j。两类穷尽全部方案，因此取最大值恰为最优。以 OPT(0)=0 为基础，按 j 归纳，所有状态均最优。')
    add('回溯选中任务时跳向其前驱，未选中时下标减一，因此下标严格递减并最终终止；所选任务兼容，累积收益与OPT(n)相等。')
    add('3.3 时间与空间复杂度',H2)
    add('排序 O(n log n)，n次二分 O(n log n)，状态计算及回溯 O(n)，总 O(n log n)。排序副本、结束时间、前驱、收益数组和选择标记合计 O(n) 额外空间。这里采用整数运算为常数时间的通常模型；极端大整数还需计入位数成本。')
    page('4 工具实现与验证设计')
    add('4.1 模块及对照算法',H2)
    add('scheduler/core.py 实现任务结构、手写二分、DP、回溯、独立暴力枚举及贪心；io.py 负责严格TSV读写；main.py 提供 schedule 与 verify；benchmark.py 生成原始测量和汇总。求解工具仅依赖Python 3.10+标准库。')
    story.append(table(['算法','用途','最坏时间','额外空间'],[
        ['二分DP','正式精确工具','O(n log n)','O(n)'],['线性前驱DP','同递推对照','O(n²)','O(n)'],
        ['子集枚举','独立小实例核对','O(n·2ⁿ)','O(n)'],['最早结束贪心','质量与速度基线','O(n log n)','O(n)']],[110,160,139,90]))
    add('线性前驱DP从当前任务之前逐个向前检查，最坏为n(n-1)/2次比较；暴力枚举独立地按开始时间检查每个子集，不读取DP状态，限制最多20个任务以避免误用。')
    add('4.2 验证层次',H2)
    add('测试共9个方法。其中随机对照使用固定种子20261208，生成200组0到12个任务的小实例；同时将二分DP和线性DP的目标值与独立子集枚举比较，并检查回溯方案。另覆盖课程样例、贪心反例、空集、单任务、完全冲突、端点相接、同结束时间、相同最优值、负时间和超大整数收益。')
    add('输入测试覆盖非法区间、非正收益、重复ID、ID含分隔符、列缺失、多余列和非整数；结果测试覆盖任务重复、未知ID、总收益不符和区间冲突。CLI子进程测试检查合法结果成功核验，合法但非最优的贪心结果被拒绝。')
    add('五组正式数据的结果均通过可行性核验，规模不超过10,000的四组同时与线性前驱DP目标值比较。100,000条数据只用二分DP、证书检查和理论证明，不声称完成独立穷举或与教师答案核对。')
    add('verify先检查输出任务ID、数量、收益、冲突，再与同一个DP的目标值比较。它能发现输出损坏和贪心次优结果，但不能独立排除DP实现本身的错误；因此仍需独立枚举和证明。')
    add('4.3 数据来源与完整性',H2)
    add('数据来自课程学生版模拟数据包。正式五组共131,000条任务，另有教师4条贪心反例，课程4条样例按题面录入。正式数据ID均唯一，均满足区间和正收益约束。输入文件SHA-256记录在environment.json中，避免复现时误用其他数据。')
    page('5 正式数据实验结果')
    add('5.1 环境与测量口径',H2)
    add(f'实验环境：{ENV["platform"]}，Python {ENV["python"].split()[0]}，{ENV["processor"]}。使用perf_counter_ns，每组算法一次预热、五次正式测量，报告中位数。读取和求解分别计时；求解包括排序、查找、DP和回溯，总时间为两者之和，不含验证和写出。后台负载与文件缓存会影响实际速度。')
    add('内存由单独运行的tracemalloc测量读取＋求解阶段的Python分配峰值，不混入计时，也不等于进程RSS。所有原始重复测量、最小值与最大值均已保存。')
    rows=[]
    for name in NAMES:
        d=LOOKUP[name,'dp']; g=LOOKUP[name,'greedy']
        rows.append([name,d['n'],f'{int(d["max_value"]):,}',d['selected_count'],f'{float(d["total_ms_median"]):.2f}',f'{float(g["quality_ratio"])*100:.2f}%'])
    story.append(table(['数据集','任务数','DP收益','选中数','总时间ms','贪心/最优'],rows,[106,57,91,65,85,95]))
    add('表1 二分DP正式结果。贪心/最优是在同一数据集上比较目标值，不跨数据集比较绝对收益。',SMALL)
    rows=[]
    for name in NAMES:
        d=LOOKUP[name,'dp']; l=LOOKUP.get((name,'linear'))
        rows.append([name,f'{float(d["read_ms_median"]):.2f}',f'{float(d["solve_ms_median"]):.2f}',f'{float(l["solve_ms_median"]):.2f}' if l else '未运行',f'{float(d["peak_python_mib"]):.2f}'])
    story.append(table(['数据集','读取ms','DP求解ms','扫描DP求解ms','Python峰值MiB'],rows,[106,75,93,115,110]))
    add('表2 分阶段中位数及独立内存测量。分别计算的读取和求解中位数之和可能与总时间中位数有小幅差异。',SMALL)
    add('5.2 解释与分布影响',H2)
    add('五组数据中，贪心收益均低于DP最优收益。dense_10k与sparse_10k任务数相同，但区间分布、时长与收益不同，因此不能将绝对最优收益的差别单独归因于重叠程度。高重叠数据可用方案较少，逐个扫描寻找前驱通常更费比较；稀疏数据前驱可能很近，线性扫描的常数成本较低。')
    add('本次sparse_10k上扫描DP的求解时间低于二分DP，符合这一解释；这不改变它O(n²)的最坏界。读取开销在端到端时间中占较大比例，比较求解效率时必须同时查看分阶段记录。')
    page('6 规模实验与最坏情况对照')
    add('6.1 同源数据规模实验',H2)
    add('从同一个stress_100k输入取前1,000、3,000、10,000、30,000、100,000条任务构成嵌套前缀。输入已在内存中，仅测求解，一次预热后五次取中位数；这与表1的读取＋求解口径不同，不能直接把两表的耗时差视为算法优化。')
    rows=[]
    for r in SCALE:
        if r['algorithm']=='dp':
            g=next(x for x in SCALE if x['n']==r['n'] and x['algorithm']=='greedy')
            rows.append([r['n'],f'{float(r["solve_ms_median"]):.3f}',f'{float(r["solve_ms_min"]):.3f}—{float(r["solve_ms_max"]):.3f}',f'{float(g["solve_ms_median"]):.3f}'])
    story.append(table(['任务数','DP中位ms','DP最小—最大ms','贪心中位ms'],rows,[90,110,175,124]))
    add('表3 固定来源、不同规模的求解时间。单次实验支持可扩展性的观察，不能仅靠若干计时点证明渐进复杂度；复杂度仍由操作次数分析得到。',SMALL)
    add('6.2 对抗实例验证扫描退化',H2)
    add('构造第i个任务为[0,i+1)，收益i+1，所有任务相互重叠。线性版本每次需扫描此前所有任务，二分版本仍通过有序结束时间查找。两者最优收益均为n，便于直接检查。各规模重复三次，仅测求解。')
    rows=[]
    for r in ADVERSARIAL:
        if r['algorithm']=='dp':
            l=next(x for x in ADVERSARIAL if x['n']==r['n'] and x['algorithm']=='linear')
            rows.append([r['n'],f'{float(r["solve_ms_median"]):.3f}',f'{float(l["solve_ms_median"]):.3f}'])
    story.append(table(['任务数','二分DP中位ms','扫描DP中位ms'],rows,[130,180,189]))
    add('表4 全重叠对抗实例。扫描版在规模翻倍时耗时接近四倍，体现其二次方最坏增长；二分版增长明显更缓。',SMALL)
    add('6.3 改进的实际意义',H2)
    add('核心改进是将前驱查找从逐项扫描替换为二分，保持同一DP递推与回溯逻辑，改善高重叠输入的最坏性能。同时提供可检查的任务证书、严格输入校验、固定种子独立核对和完整测量记录。这是标准算法的实现与实验分析，不声称提出新的调度理论。')
    page('7 局限与复现安排')
    add('7.1 局限与后续方向',H2)
    add('当前模型只考虑单台设备、固定起止时间、不可抢占任务，不处理多资源容量、任务依赖、切换开销和在线到达。扩展约束后需要重新设计模型与状态，不能直接套用当前递推。Python对象存储也有常数内存开销，后续可研究紧凑数组或编译语言实现。')
    add('数据均为模拟输入，性能只代表本机和本次批次；顺序执行、缓存与系统后台负载未完全控制。没有教师标准答案，尤其十万任务未独立穷举。当前内存口径为Python跟踪分配，不能据此推断操作系统实际峰值驻留内存。')
    add('7.2 运行与复现',H2)
    story.append(Preformatted('python -m unittest discover -s tests -v\npython main.py schedule --tasks data/sample.tsv --out results/check.tsv\npython main.py verify --tasks data/sample.tsv --result results/check.tsv\npython benchmark.py --repeats 5\npython scripts/demo.py',CODE))
    add('仓库包含源码、README、样例、全部调度题测试数据、实际结果和生成脚本。PDF、离线展示和字幕演示视频位于deliverables。材料重建依赖单列于requirements-artifacts.txt，求解本身不需要第三方包。私有仓库需授予教师读取权限后才能用于提交。')
    add('7.3 成员贡献安排与确认',H2)
    add('何煌辉：建议负责核心DP与二分、工程整合和现场运行；谭灿艺：建议负责测试、暴力对照、数据和实验；朱文哲：建议负责正确性证明、复杂度、报告与答辩组织。三位成员均需独立完成样例、反例和十万任务的运行，并交叉讲解其他成员模块。')
    add('本版代码、测试、实验和报告由AI辅助制作，以上为后续复现责任安排，不声明三人已经分别完成这些工作。正式提交前，依据真实复现、修改和Git记录确认成员贡献，并按教师的实际要求披露AI辅助范围。')
    add('材料来源',H2)
    add('[1] 《高级算法设计与分析》课程大作业说明，基本要求、提交与考核、评分标准及参考题02。\n[2] 课程学生版数据包README、manifest及02_scheduling各数据目录说明。\n[3] 本项目可复现实验记录：benchmark_raw.tsv、benchmark_summary.tsv、scaling.tsv、adversarial.tsv及environment.json。算法推导与证明见本报告第3节。',SMALL)
    doc=SimpleDocTemplate(str(OUT/'report.pdf'),pagesize=A4,rightMargin=48,leftMargin=48,topMargin=52,bottomMargin=48,title='带收益任务调度算法设计与实验',author='何煌辉、谭灿艺、朱文哲')
    doc.build(story,onFirstPage=header,onLaterPages=header)
    pdf=pymupdf.open(OUT/'report.pdf')
    if len(pdf)!=6: raise RuntimeError(f'report needs 6 pages, got {len(pdf)}')
    for i,page in enumerate(pdf):
        page.get_pixmap(matrix=pymupdf.Matrix(1.5,1.5)).save(BUILD/f'report-{i+1}.png')
    (BUILD/'report_text.txt').write_text('\n'.join(page.get_text() for page in pdf),encoding='utf-8')
    pdf.close()


def build_html():
    def h(s): return html.escape(str(s))
    def grid(headers,rows):
        return '<table><thead><tr>'+''.join('<th>'+h(v)+'</th>' for v in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+h(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table>'
    data=[]
    for name in NAMES:
        d=LOOKUP[name,'dp'];g=LOOKUP[name,'greedy']
        data.append([name,f'{int(d["max_value"]):,}',d['selected_count'],f'{float(d["total_ms_median"]):.2f}',f'{float(g["quality_ratio"])*100:.1f}%'])
    slides=[
        ('带收益任务调度','高级算法设计与分析 · 参考题 02',
         '<div class="big">让设备获得最大收益</div><p>何煌辉 · 谭灿艺 · 朱文哲</p><p>结束时间排序 → 二分查找 → 动态规划 → 任务回溯</p><div class="metric">100,000 条任务 <span>最优收益 1,253,115</span></div>'),
        ('最多任务不等于最大收益','单设备，半开区间 [start,end)，端点相接允许',
         grid(['任务','区间','收益'],[['A','[0,2)',1],['B','[2,4)',1],['C','[0,4)',10],['D','[4,5)',1]])+'<div class="columns"><p>最早结束贪心<br><strong>A + B + D = 3</strong></p><p>精确最优方案<br><strong>C + D = 11</strong></p></div>'),
        ('一个前驱决定一次转移','任务按结束时间排序，p(j) 是最后一个兼容任务',
         '<div class="formula">OPT(j) = max(OPT(j−1), vⱼ + OPT(p(j)))</div><p>不选 j：继承前 j−1 项最优值。</p><p>选择 j：收益 vⱼ，加上前 p(j) 项最优值。</p><p>手写二分求 p(j)，记录选择并回溯输出任务列表。</p><pre>源码：pred[i] = j  →  include = value[i] + dp[j+1]</pre>'),
        ('最优方案只有两种情况','含当前任务，或不含当前任务',
         '<p>不含 j 的解不超过 OPT(j−1)。</p><p>含 j 的解不超过 vⱼ + OPT(p(j))。</p><p>两种候选均可行，以 OPT(0)=0 归纳得到最优。</p>'+grid(['环节','时间'],[['排序','O(n log n)'],['n 次二分','O(n log n)'],['状态计算与回溯','O(n)']])+'<p>总时间 O(n log n)，额外空间 O(n)。</p>'),
        ('用独立枚举核对小实例','证明、实现对照、合法性检查各承担一层证据',
         '<div class="metric">200 组 <span>随机小实例与子集枚举逐一比较</span></div><p>9 个测试方法：边界、反例、输入错误、CLI、结果证书、全部正式数据。</p><p>四组≤10,000条数据对照两种DP；100,000条检查证书。</p><p class="note">verify 使用同一 DP；不能把它当作独立最优性证明。未与教师标准答案核对。</p>'),
        ('精确收益与运行代价一起看','五次中位数；总时间包含读取、排序、查找、DP和回溯',
         grid(['数据集','DP收益','选中数','总时间ms','贪心/最优'],data)+'<p class="note">稀疏输入上扫描可能更快；全重叠对抗实例显示扫描最坏二次方增长。内存是Python分配峰值，非RSS。</p>'),
        ('现场运行并核验结果','进入仓库根目录，在终端执行',
         '<pre>python main.py schedule --tasks data/sample.tsv --out results/live.tsv\n\npython main.py schedule --tasks data/stress_100k/tasks.tsv --out results/live_stress.tsv\n\npython main.py verify --tasks data/stress_100k/tasks.tsv --result results/live_stress.tsv</pre><p>样例：收益11，T1/T2/T4。十万任务：收益1,253,115，选中12,460。</p><p><a href="demo.mp4">打开实际CLI输出字幕演示</a> · <a href="report.pdf">打开6页报告</a></p>'),
        ('可复现与适用边界','单资源、固定区间、不可抢占；扩展约束需重新建模',
         '<p>源码、测试、相关数据、原始实验、环境哈希和材料生成脚本完整保留。</p><p>所有结果均来自实际程序运行；耗时会随机器和负载改变。</p><p>建议复现分工：何煌辉讲算法与运行，谭灿艺讲测试与实验，朱文哲讲证明与局限。</p><p class="note">AI辅助制作；成员实际贡献在三人复现后据实确认。答辩需现场运行，每位成员能说明本人工作。</p>'),
    ]
    sections=''.join(f'<section class="slide{(" active" if i==0 else "")}" aria-label="第{i+1}页"><div class="kicker">02 SCHEDULING / {i+1:02}</div><h1>{h(title)}</h1><div class="sub">{h(sub)}</div><div class="body">{body}</div></section>' for i,(title,sub,body) in enumerate(slides))
    content='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>带收益任务调度答辩</title>
<style>*{box-sizing:border-box}body{margin:0;background:#edf2f4;color:#153746;font:24px/1.55 "Microsoft YaHei","Noto Sans CJK SC",sans-serif}.slide{display:none;max-width:1280px;min-height:90vh;margin:auto;padding:42px 60px 100px}.slide.active{display:block}.kicker{font:15px Consolas,monospace;color:#417879;letter-spacing:2px}h1{font-size:42px;line-height:1.2;margin:20px 0 12px}.sub{color:#5a7079;font-size:21px;margin-bottom:25px}.big{font-size:58px;margin:55px 0 30px}.formula{font:32px/1.6 Georgia,serif;background:#dae7e8;padding:20px;margin:25px 0}p{margin:15px 0}.metric{margin-top:30px;padding:20px 0;font-size:40px;border-top:2px solid #3a7975}.metric span{font-size:24px;margin-left:30px}table{border-collapse:collapse;width:100%;font-size:21px}th,td{text-align:left;padding:10px 14px;border-bottom:1px solid #b9cbd0}th{background:#dae7e8}pre{background:#153746;color:#edf5f5;padding:22px;font:19px/1.6 Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere}.note{font-size:19px;color:#586d76}.columns{display:flex;gap:100px}.columns strong{font-size:36px}nav{position:fixed;bottom:0;width:100%;background:#edf2f4;border-top:1px solid #b9cbd0;padding:10px 30px;display:flex;justify-content:space-between;align-items:center;font-size:16px}button{font:inherit;padding:7px 20px;border:1px solid #97afb6;background:white;border-radius:3px;cursor:pointer}a{color:#206b69}button:focus{outline:3px solid #218b80}@media(max-width:800px){.slide{padding:25px 22px 100px}body{font-size:19px}h1{font-size:30px}.big{font-size:40px}table{font-size:15px}.metric span{display:block;margin:0}pre{font-size:15px}.columns{gap:25px}}@media print{.slide{display:block;min-height:0;page-break-after:always;padding:30px}nav{display:none}}</style>
'''+sections+'''<nav><div><button id="prev">上一页</button> <button id="next">下一页</button> <button id="full">全屏</button></div><span id="counter" aria-live="polite"></span><span>方向键翻页 · F全屏</span></nav><script>
const slides=[...document.querySelectorAll('.slide')];let i=0;function show(n){i=Math.max(0,Math.min(slides.length-1,n));slides.forEach((s,j)=>{s.classList.toggle('active',j===i);s.setAttribute('aria-hidden',j!==i)});document.getElementById('counter').textContent=(i+1)+' / '+slides.length;document.getElementById('prev').disabled=i===0;document.getElementById('next').disabled=i===slides.length-1;window.scrollTo(0,0)}function full(){if(document.fullscreenElement)document.exitFullscreen();else document.documentElement.requestFullscreen().catch(()=>{})}document.getElementById('prev').onclick=()=>show(i-1);document.getElementById('next').onclick=()=>show(i+1);document.getElementById('full').onclick=full;document.onkeydown=e=>{if(['ArrowRight','PageDown',' '].includes(e.key)){e.preventDefault();show(i+1)}if(['ArrowLeft','PageUp'].includes(e.key)){e.preventDefault();show(i-1)}if(e.key.toLowerCase()==='f')full()};show(0);
</script></html>'''
    (OUT/'defense.html').write_text(content,encoding='utf-8')


def build_video():
    transcript=json.loads((ROOT/'results/demo_transcript.json').read_text(encoding='utf-8'))
    scenes=[('真实命令输出演示','带收益任务调度 · 何煌辉 / 谭灿艺 / 朱文哲',None),
            ('课程样例：求解并输出任务','最优收益11，选择 T1、T2、T4',transcript[0]),
            ('核验样例结果','核验任务合法性、收益及DP目标值',transcript[1]),
            ('贪心反例：最早结束优先','贪心收益只有3，不能保证收益最优',transcript[2]),
            ('同一反例：动态规划','选择 C、D，最优收益11',transcript[3]),
            ('100,000 条任务：实际求解','最优收益1,253,115，选中12,460条',transcript[4]),
            ('100,000 条任务：核验输出','无区间冲突，累计收益与DP目标值一致',transcript[5]),
            ('现场演示与完整复现','所有命令及原始输出保存在 results/demo_transcript.json',None)]
    cjk=ImageFont.truetype(str(CJK),38)
    titlefont=ImageFont.truetype(str(CJK),56)
    mono=ImageFont.truetype(str(MONO),29)
    small=ImageFont.truetype(str(CJK),28)
    manifest=[]
    for index,(title,subtitle,scene) in enumerate(scenes):
        phases=[False,True] if scene else [True]
        for phase in phases:
            im=Image.new('RGB',(1920,1080),'#edf2f4')
            d=ImageDraw.Draw(im)
            d.text((85,60),'02 SCHEDULING  /  COURSE DEMO',font=mono,fill='#417879')
            d.text((85,120),title,font=titlefont,fill='#153746')
            d.text((85,205),subtitle,font=cjk,fill='#4e6873')
            d.rounded_rectangle((70,300,1850,920),radius=14,fill='#142832')
            d.text((110,325),'POWERSHELL / Python 3.12 / 实际CLI输出字幕演示',font=small,fill='#9fbdc5')
            y=400
            if scene:
                for line in textwrap.wrap('$ '+scene['command'],width=98):
                    d.text((110,y),line,font=mono,fill='#8ee2bc');y+=43
                if phase:
                    y+=30
                    result=json.loads(scene['stdout'])
                    for key,value in result.items():
                        d.text((110,y),f'{key}: {value}',font=mono,fill='#e2ebf0');y+=45
                    d.text((110,865),'EXIT CODE: 0',font=mono,fill='#8ee2bc')
            elif index==0:
                for line in ['课程样例求解与核验','贪心反例与DP精确结果对比','十万条任务求解与输出核验','视频由真实命令记录制作，无人声；不是实时屏幕录制。']:
                    d.text((110,y),line,font=cjk,fill='#e2ebf0');y+=88
            else:
                for line in ['核心工具仅依赖 Python 标准库','9个测试方法，含200组独立枚举对照','报告、数据、原始实验和生成脚本齐备','请三位成员实际复现，再完成现场演示与贡献确认。']:
                    d.text((110,y),line,font=cjk,fill='#e2ebf0');y+=88
            d.text((85,975),f'{index+1} / {len(scenes)}    源码与运行命令见 README',font=small,fill='#4e6873')
            img=BUILD/f'demo-{index}-{int(phase)}.png'
            im.save(img)
            duration=9 if not scene else (3 if not phase else 9)
            manifest.extend([f"file '{img.as_posix()}'",f'duration {duration}'])
    manifest.append(f"file '{img.as_posix()}'")
    manifest_path=BUILD/'video_frames.txt'
    manifest_path.write_text('\n'.join(manifest)+'\n',encoding='utf-8')
    command=[imageio_ffmpeg.get_ffmpeg_exe(),'-y','-hide_banner','-loglevel','error','-f','concat','-safe','0','-i',str(manifest_path),'-vf','fps=25,format=yuv420p','-c:v','libx264','-preset','fast','-crf','23','-movflags','+faststart',str(OUT/'demo.mp4')]
    subprocess.run(command,check=True)


if __name__=='__main__':
    build_pdf()
    build_html()
    build_video()
    print('Generated: report.pdf (6 pages), defense.html (8 pages), demo.mp4 (captioned CLI output)')
