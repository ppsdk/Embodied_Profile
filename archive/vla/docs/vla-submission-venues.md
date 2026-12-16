# 单机器人 VLA 推理系统的投稿对照

核对日期为 2026-12-09。CCF 采用 2026 年第七版，中科院采用 2025 年 3 月升级版的**大类**。会议只列 CCF。期刊处的分区均为计算机科学大类。[CCF 目录正式版](https://lib.zjgsu.edu.cn/2026/0414/c1056a221631/page.htm)

## 候选期刊及其适用条件

### 本轮 LetPub 补查

| 期刊 | 2025 中科院计算机科学大类 | LetPub 网友审稿速度 | LetPub 网友录用反馈 | 当前判断 |
|---|---|---|---|---|
| Science China Information Sciences（SCIS） | 1 区；CCF A | 网友平均 10.8 个月；两份官方说明均写评审可能需 90 天 | 容易 | 跨架构的选择规律与系统验证均充分时可冲刺。常规研究稿在[期刊方 PDF](https://scis.scichina.com/download/scis-info-for-authors.pdf)中为最多 16 个印刷页，在[Springer 作者指南所链接的 PDF](https://link.springer.com/journal/11432/submission-guidelines)中为最多 15 个印刷页。按 15 页准备，未核实哪份取代另一份。 [LetPub](https://www.letpub.com.cn/index.php?journalid=7404&page=journalapp&view=detail) |
| Frontiers of Computer Science（FCS） | 2 区；CCF B | 网友 6–12 周；[官网](https://journal.hep.com.cn/fcs/EN/home)给出投稿至首个决定中位数 40 天 | 容易 | 系统实现与跨模型证据成形后可作为二区选择。曾发表 [Accelerating BERT inference with GPU-efficient exit prediction](https://doi.org/10.1007/s11704-022-2341-9)，此处只作刊内选题先例。公开指南未列常规 Research Article 硬上限，3 个印刷页仅适用于 Letter。 [LetPub](https://www.letpub.com.cn/index.php?journalid=8816&page=journalapp&view=detail) · [作者指南](https://journal.hep.com.cn/fcs/EN/guidelines) |
| IEEE Transactions on Mobile Computing（TMC） | 1 区；CCF A | 平均 7.5 个月 | 较易 | 只有把问题明确落到移动或边缘机器人设备、资源受限部署或移动计算场景，才值得加入主投序列。仅单 GPU VLA 推理优化的契合度低于 TC、TPDS。 [LetPub](https://www.letpub.com.cn/index.php?journalid=3403&page=journalapp&view=detail) · [CCF 2026 正式目录](https://lib.zjgsu.edu.cn/2026/0414/c1056a221631/page.htm) |
| IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems（TCAD） | 3 区；CCF A | 一般 3–8 周 | 容易 | 只有做成硬件、编译器或芯片级映射、资源约束和硬件验证才匹配。纯 GPU runtime 论文不建议作为二区以上候选。 [LetPub](https://www.letpub.com.cn/index.php?journalid=3374&page=journalapp&view=detail) · [CCF 2026 正式目录](https://lib.zjgsu.edu.cn/2026/0414/c1056a221631/page.htm) |
| IEEE Transactions on Services Computing（TSC） | 2 区；CCF A | 大于 12 周，或约稿 | 较易 | 刊内有 [GPU 推理算子调度论文](https://doi.org/10.1109/TSC.2023.3345952)。多租户不是必要条件；若能说明可复用推理服务怎样满足时延约束，可考虑。对当前数据通路和单卡并行问题，TC、TPDS 更直接。 [LetPub](https://www.letpub.com.cn/index.php?journalid=8542&page=journalapp&view=detail) |
| IEEE Transactions on Industrial Informatics（TII） | 1 区；CCF C | 平均 4.5 个月 | 较难 | 研究稿初投**最多 10 页**。学会明确要求工业环境中的应用；若 Piper 显示在实际操作中降低超时比例、改善工序节拍，才优先考虑这一刊。 [LetPub](https://www.letpub.com.cn/index.php?page=journalapp&view=detail&journalid=3392) · [学会范围](https://www.ieee-ies.org/pubs/transactions-on-industrial-informatics) · [新稿清单](https://www.ieee-ies.org/pubs/transactions-on-industrial-informatics/new-submission?view=article&id=423:tii-checklist-for-manuscript-submissions&catid=17) |
| Robotics and Computer-Integrated Manufacturing（RCIM） | 1 区；CCF 未列 | 网友 6–12 周；LetPub 另转引 Elsevier 21.7 周，两者决定节点不明 | 容易 | 有实际制造任务、生产节拍和实验验证时才考虑，不宜只以机械臂演示支撑制造系统贡献。未核实常规研究稿页数上限（出版方指南本轮 403）。 [LetPub](https://www.letpub.com.cn/index.php?page=journalapp&view=detail&journalid=7313) · [作者指南](https://www.sciencedirect.com/journal/robotics-and-computer-integrated-manufacturing/publish/guide-for-authors) |
| ACM Transactions on Embedded Computing Systems（TECS） | 3 区；CCF B | 平均 6 个月 | 容易 | 适合有嵌入式设备证据的工作，但不满足 2025 大类二区及以上要求。 [LetPub](https://www.letpub.com.cn/index.php?page=journalapp&view=detail&journalid=31) |

“网友”表示 LetPub 投稿者经验栏，未给出可比的分母、时间窗或决定节点。“容易”、百分比和网友周期不能当作官方录用率、送审后首轮时长或投稿至接收时间。“转引”为 LetPub 另列的出版方口径。FCS 的首个决定可能包含编辑初筛；SCIS 的 90 天是指南表述，不是统计中位数或保证。分区读取各刊详情中“2025年3月升级版”的可见大类字段，未采用 JCR 或 2026 新锐分区。TII、TECS 的 CCF 分级见[第七版目录](https://lib.zjgsu.edu.cn/2026/0414/c1056a221631/page.htm)第 69、3 页。下表区分收费基准与初投稿上限。

| 期刊 | CCF / 中科院大类 | 审稿时间 | LetPub 录用反馈 | 常规研究稿篇幅与来源 |
| --- | --- | --- | --- | --- |
| IEEE Transactions on Computers（TC） | A / 2 区 | 网友 6 个月 | 50% | 通常 10–12 页，超页付费通常最多 14 页，罕见情形经主编预批可至 16 页。含参考文献与作者简介。 [LetPub](https://www.letpub.com.cn/index.php?journalid=3375&page=journalapp&view=detail) · [IEEE 作者指南](https://www.computer.org/csdl/journal/tc/write-for-us/15066?title=Author%20Information) |
| IEEE Transactions on Parallel and Distributed Systems（TPDS） | A / 2 区 | 网友 7.5 个月 | 约 25% | 标准 12 页，投稿可至 18 页，超页适用收费政策。含参考文献与作者简介。 [LetPub](https://www.letpub.com.cn/index.php?journalid=3410&page=journalapp&view=detail) · [IEEE 作者指南](https://www.computer.org/csdl/journal/td/write-for-us/15085?title=Author%20Information) |
| ACM Transactions on Architecture and Code Optimization（TACO） | A / 3 区 | 网友 6–12 周。HiPEAC 征稿页说明首轮反馈平均 46 天，95% 在两个月内，未标出这项统计的年度 | “容易” | 未核实常规稿现行硬上限。 [LetPub](https://www.letpub.com.cn/index.php?journalid=24&page=journalapp&view=detail) · [HiPEAC 征稿说明](https://www.hipeac.net/2027/glasgow/#/call-for-papers/) · [ACM 期刊](https://dl.acm.org/journal/taco) |
| Future Generation Computer Systems（FGCS） | C / 2 区 | 网友 4–8 周；LetPub 转引 Elsevier 为 15.4 周，页面未对齐两者的起止点 | “容易” | 未核实常规稿现行硬上限。 [LetPub](https://www.letpub.com.cn/index.php?journalid=2972&page=journalapp&view=detail) · [作者指南](https://www.sciencedirect.com/journal/future-generation-computer-systems/publish/guide-for-authors) |
| IEEE Transactions on Emerging Topics in Computing（TETC） | 未列 / 2 区 | LetPub 汇总栏空白 | 空白 | 通常 10–12 整页，扣除参考文献与作者简介至少 8 页。可超至 16 页，超过 16 页须事先获主编批准。 [LetPub](https://www.letpub.com.cn/index.php?journalid=10210&page=journalapp&view=detail) · [IEEE 作者指南](https://www.computer.org/csdl/journal/ec/write-for-us/15071?title=Author%20Information) |
| IEEE Transactions on Automation Science and Engineering（T-ASE） | B / 2 区 | 网友 3 个月；学会流程手册给出 3 个月的编辑处理目标 | “较易” | 流程手册按 10 页写常规稿，作者页按终稿超过 12 页讨论超页费。现行公开文字对计费门槛有不一致，未核实统一的初稿绝对上限。 [LetPub](https://www.letpub.com.cn/index.php?journalid=3365&page=journalapp&view=detail) · [流程手册](https://www.ieee-ras.org/publications/t-ase/t-ase-procedure-manual/) · [作者页](https://www.ieee-ras.org/publications/t-ase/information-for-authors/) |
| IEEE Transactions on Robotics（T-RO） | B / 1 区 | 网友 6 个月 | “较易” | 常规稿初投至多 18 页，终稿至多 20 页，终稿超过 12 页收费。 [LetPub](https://www.letpub.com.cn/index.php?journalid=3417&page=journalapp&view=detail) · [RAS 作者指南](https://www.ieee-ras.org/publications/t-ro/t-ro-information-for-authors/) |
| IEEE Robotics and Automation Letters（RA-L） | 未列 / 2 区 | RAS 规定首轮 3 个月内，如需再审，投稿起 5 个月内终决 | 空白 | 标准 6 页、付费最多 8 页，含图表和参考文献。 [LetPub](https://www.letpub.com.cn/index.php?journalid=10953&page=journalapp&view=detail) · [RAS 作者指南](https://www.ieee-ras.org/publications/ra-l/ra-l-information-for-authors/) |
| Journal of Systems Architecture（JSA） | B / 3 区 | 网友 6 个月；LetPub 转引 Elsevier 为 10.9 周 | 约 25% | 未核实常规稿现行硬上限。 [LetPub](https://www.letpub.com.cn/index.php?journalid=5214&page=journalapp&view=detail) · [作者指南](https://www.sciencedirect.com/journal/journal-of-systems-architecture/publish/guide-for-authors) |
| Journal of Parallel and Distributed Computing（JPDC） | B / 3 区 | 网友汇总空白；LetPub 转引 Elsevier 为 24.7 周 | “容易” | 第三方摘要写常规稿 20 页，未在出版方指南确认，暂不作为投稿上限。 [LetPub](https://www.letpub.com.cn/index.php?journalid=4988&page=journalapp&view=detail) · [第三方记录](https://scraiber.com/journals/journal-of-parallel-and-distributed-computing) · [作者指南](https://www.sciencedirect.com/journal/journal-of-parallel-and-distributed-computing/publish/guide-for-authors) |

对本稿，TC 和 TPDS 均适合呈现同一套数据通路与运行时。TC 需要解释布局如何通过写入、重排和多轮读取改变硬件关键路径。TPDS 需要解释在真实依赖和同卡争用下，运行时如何选择分组与串并行，以及规则迁移后的实测代价。TACO 适合有内核、图执行与硬件计数器证据的版本。若学校要求中科院大类二区及以上，FGCS、TETC 可作系统方向的扩展选择；T-ASE 更看生产节拍和自动化任务，T-RO 与 RA-L 更看机器人闭环能力。只给出单卡平均时延，对后三本的说服力有限。

## 候选会议

分子为录用数，分母为该来源所报投稿数。只在来源支持时把比例称为长文录用率。篇幅是对应届次主研究论文的初投正文上限，不计参考文献；其中 ICCAD 另限制参考文献至 1 页。ECRTS 用 LIPIcs 单栏，其余为双栏。

| 会议 | CCF | 往届录用数据 | 初投稿篇幅 |
| --- | --- | --- | --- |
| ASPLOS | A | 2024 年共同主席回顾写 194/922（21.0%），2026 年为 152/1,048（14.5%）。ACM 年报另指出 2024 当届刊发的 193 篇中有 23 篇来自上届大修。 [2024 主席回顾](https://dants.github.io/index_pubs.html) · [ACM 年报，第 26 页](https://www.acm.org/binaries/content/assets/sigs/sgb/annual-reports/fy-24-annual-report/appendix-d-fy24-sig-annual-reports.pdf#page=26) · [2026 中科院信工所报道](https://www.iie.cas.cn/xwdt/kydt/202604/t20260423_8190678.html) | 2027 届 11 页，附录另计。 [CFP](https://www.asplos-conference.org/asplos2027/cfp/) |
| ISCA | A | 2024 年 83/423（19.6%），2025 年 132/570（23.2%），2026 年作者公开记录 161/845（19.1%）。 [2024–25 汇编](https://openaccept.org/c/sys/isca/) · [2026 作者记录](https://adwaitjog.com/pubs.html) | 2027 届 11 页，含附录。 [规则](https://iscaconf.org/isca2027/submit/guidelines.php) |
| MICRO | A | 2023 年 101/434（23.3%），2024 年 113/497（22.7%），2025 年 123/597（20.6%），采用同一统计汇编。2026 年主席确认主赛道 213 篇，另有工业赛道 7 篇。 [历史统计](https://openaccept.org/c/sys/micro/) · [2026 主席说明](https://www.linkedin.com/posts/sophia-shao-8040b711_micro-2026-activity-7509710120965128192-lr5B) | 2026 届 11 页，禁止附录；2027 届规则待核。 [规则](https://www.microarch.org/micro59/submit/guidelines.php) |
| HPCA | A | 2024 年 75/410（18.3%），2025 年 112/534（21.0%），2026 年 119/602（19.8%）。 [历史统计](https://openaccept.org/c/sys/hpca/) | 2027 届 11 页。 [主赛道](https://conf.researchr.org/track/hpca-2027/hpca-2027-main-conference) |
| ICCAD | B | 2024 年 195/802（24.3%），2025 年 266/1,078（24.7%），来自[历史汇编](https://openaccept.org/c/sys/iccad/)；2026 年[大会 HotCRP](https://iccad26.hotcrp.com/) 显示 371/1,464（25.3%），未按稿型单列。 | 2026 届初投正文至多 8 页，另允许 1 页参考文献；终稿免费正文 6 页，不能当成初投上限。2027 届规则未核实。 [官方 CFP，第 5 页](https://confcats-siteplex.s3.amazonaws.com/iccad/files/iccad26-cfp_web-17.pdf#page=5) · [终稿说明](https://iccad.com/2026/final-author-instructions) |
| IPDPS | B | 2024 年 88/337（26.1%），2025 年 105/425（24.7%），2026 年 101/434（23.3%），均为[历史汇编](https://openaccept.org/c/sys/ipdps/)的主赛道口径。 | 2027 届 10 页，参考文献不限；摘要及全文截止分别为 2026-10-01、10-08（AoE），已关闭。 [官方 CFP](https://www.ipdps.org/ipdps2027/2027-call-for-papers.html) |
| PACT | B | 大会投稿系统显示 2024 年 27/69（39.1%），2025 年 34/118（28.8%），2026 年 62/143（43.4%）。系统只给出 accepted 总数，未拆出常规长文，技术日程另列研究海报。 [2024](https://pact24.hotcrp.com/) · [2025](https://pact25.hotcrp.com/) · [2026](https://pact26.hotcrp.com/) · [2026 日程](https://pact2026.github.io/program/) | 2026 届 10 页；2027 届规则待核。 [CFP](https://pact2026.github.io/submit) |
| ACM Computing Frontiers（CF） | C | 主席年报按长文录用，2022 年 18/68（26.5%），2023 年 19/69（27.5%）；加上短文分别为 24/68（35.3%）、24/69（34.8%）。 [2022 年报](https://www.acm.org/binaries/content/assets/about/annual-reports/appendix-d-fy23-sgb-annual-report-.pdf#page=87) · [2023 年报](https://www.acm.org/binaries/content/assets/about/annual-reports/appendix-d-fy24-sig-annual-reports.pdf#page=119) | 2026 届长文 8 页，含附录；2027 官网说明篇幅待公布。 [2026 规则](https://www.computingfrontiers.org/2026/index.html#call-for-papers) · [2027 官网](https://www.computingfrontiers.org/2027/) |
| ISPASS | C | 2024 年主会长文名单 24 篇、投稿 70 篇（34.3%），同期 HotCRP 合计 43 次录用决定。2025 年 28/99（28.3%），2026 年 54/138（39.1%）。 [2024 长文名单](https://ispass.org/ispass2024/accepted-papers.php) · [2024 投稿系统](https://ispass2024.hotcrp.com/) · [2025、2026 作者记录](https://adwaitjog.com/pubs.html) · [2026 投稿系统](https://ispass2026.hotcrp.com/) | 2027 届 9 页，含附录。 [规则](https://ispass.org/2027/submission/) |
| ECRTS | 未列 | 主席前言列明 2024 年 17/62（27.4%），2025 年 21/55（38.2%），2026 年 23/63（36.5%）。 [2024](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECRTS.2024.0) · [2025](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECRTS.2025.0) · [2026](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECRTS.2026.0) | 2027 届 20 页单栏，含首页和附录。 [规则](https://www.ecrts.org/submission-instructions/) |
| MLSys | 未列 | 2025 年 61/271（22.5%）；2026 年两处公开记录为 133/504（26.4%）与 135/504（26.8%），未核到主席对差额的解释。 [2025 作者记录](https://minjiazhang.github.io/publication.html) · [2026 作者记录](https://hojoonleokim.com/publications/) · [历届汇编](https://conf.lingeq.com/c/mlsys/) | 2027 届研究赛道 10 页，可在同一截止时间另交附录。 [CFP](https://mlsys.org/Conferences/2027/CallForResearchPapers) |

截至 2026-12-09，ISPASS 2027 的摘要和全文截止日为 2026-12-11、12-18（AoE）。CF 2027 的摘要和全文为 2027-01-18、01-25（AoE）。ECRTS 2027 的全文为 2027-02-26。ASPLOS、HPCA、ISCA 和 MLSys 的 2027 届常规全文窗口均已结束。 [ISPASS](https://ispass.org/2027/submission/) · [CF](https://www.computingfrontiers.org/2027/) · [ECRTS](https://www.ecrts.org/call-for-papers/)

### 五个优先目标：由最强实测结论选会

这是同一项 KV 数据通路与运行时工作，以下为选题判断，不是录用门槛。ISCA、MICRO、HPCA 为 CCF A；ICCAD、IPDPS 为 CCF B（[CCF 第七版](https://lib.zjgsu.edu.cn/2026/0414/c1056a221631/page.htm)，体系结构方向第 5–7 页）。

| 目标 | 哪个结果会提高优先级 |
| --- | --- |
| HPCA | 首选体系结构目标。能在真机 GPU 上把首轮等待、多轮 KV 流量以及并发后变慢的 kernel 分开，解释布局或分组为什么改变整块就绪。换一种缓存容量或带宽与计算之比不同的设备检验交叉点，比只列第二台机器的加速比更有价值。 [HPCA 2027](https://conf.researchr.org/track/hpca-2027/hpca-2027-main-conference) |
| MICRO | 当最强增量是具体的软硬件接口，例如生产者怎样按组让 KV 可见、消费者怎样直接读取、怎样制约两类 kernel 的争用时，优先考虑。与已有原位 KV 强基线、匹配图边界的对照是关键；量化额外事件、重排与潜在的融合损失。 [MICRO 正式 CFP](https://www.microarch.org/micro59/submit/papers.php) |
| ISCA | 冲刺目标。需要能超出某个后端的架构结论：哪类生产者与反复读取它的消费者值得改变交接机制，现有设计为什么受限；用不同模型与硬件条件检验预测，以及对存储或执行接口的设计意义。 [ISCA 2027](https://iscaconf.org/isca2027/submit/callforpapers.php) |
| IPDPS | 如果最强增量是从不同模型的真实依赖自动生成分组、预测何时串行或重叠，且冻结规则在留出模型接近实测最佳，它是最直接的并行系统目标。其 ML/AI 赛道明确包括 GPU 并行和软件流水，单卡不必人为扩成多机。 [IPDPS 2027](https://www.ipdps.org/ipdps2027/2027-call-for-papers.html) |
| ICCAD | 当系统能把模型依赖、缓冲容量、带宽或执行时限作为输入，自动选择并生成可执行映射，并在相同探索预算下优于顺序调参时优先级上升。2026 官方 CFP 1.11 明列 sensorimotor loops、VLA 与 edge foundation models 的硬件架构；不必为此另起一套机器人任务。 [ICCAD 2026，第 2 页](https://confcats-siteplex.s3.amazonaws.com/iccad/files/iccad26-cfp_web-17.pdf#page=2) |

截至 2026-12-09，HPCA、IPDPS、ISCA 的 2027 主赛道全文分别已于 2026-07-31、10-08、11-16 截止。本次未核到 MICRO 和 ICCAD 2027 届主研究赛道的正式截止日；2026 届信息只作选题和篇幅参考。
