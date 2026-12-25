# ChessLM · 基于多候选监督与整步评分的国际象棋决策

　　复旦大学《模式识别与机器学习》课程项目。我们研究 Qwen3.5-2B 如何利用引擎给出的多种候选走法，以及在固定权重时，比较完整合法走法能否改善选棋。引擎用于离线标注和担任评测对手，模型在落子时不调用引擎。

**[阅读中文论文（实测版）](docs/ChessLM.pdf)**　·　[下载整个仓库](https://github.com/Chineseyf/chesslm-paper/archive/refs/heads/main.zip)　·　[LaTeX 源码与复算说明](paper/README.md)　·　[400 盘棋谱](paper/analysis/SFT2.pgn)

> [组内排版预览（含模拟数据）](docs/ChessLM-preview-simulated.pdf) 的第 5 页表 3 含人为补入的模拟值，仅供排版讨论。引用结果请使用上方实测版，缺测项在实测版中用横线标出。

## SFT2 配对复测

　　两种方法使用相同的模型参数和输入。贪心生成依次选择下一个符号，整步评分比较所有合法着法的完整回答概率。实战遇到生成无效时回退至整步评分，静态与战术任务将无效生成计错。

| 指标 | 贪心生成 | 整步评分 | 差值（百分点） |
| --- | ---: | ---: | ---: |
| 首项一致率 · 5,000 个局面 | 43.52% | 46.38% | +2.86 |
| 前五覆盖率 · 5,000 个局面 | 81.54% | 84.36% | +2.82 |
| 整题解出率 · 5,004 道战术题 | 61.39% | 63.13% | +1.74 |
| 实战得分率 · 每种方法 200 盘 | 57.50% | 67.75% | +10.25 |

　　实战对手为 Stockfish 19，1320、1600 两档每步 0.1 秒。双方从相同的 50 个开局换色对弈，和棋计半分。按开局配对重抽后，得分率差的 95% 区间为 [4.00, 16.75] 个百分点。上述 400 盘与论文中的 SFT2 对 SFT1 直接对弈、固定 SFT1 权重复测各自独立。

## 一起改稿

| 想做的事 | 文件 |
| --- | --- |
| 改摘要或引言 | [main.tex](paper/main.tex) |
| 改训练方法或五个版本的配置 | [数据与任务](paper/setup.tex) · [监督目标](paper/training.tex) · [训练与解码](paper/models.tex) |
| 更新第 5 页大表或实验分析 | [表 3](paper/benchmark.tex) · [主结果](paper/results.tex) · [配对评测](paper/ablations.tex) · [实战](paper/matchtext.tex) |
| 修改案例、相关工作或文献 | [案例](paper/cases.tex) · [讨论](paper/discussion.tex) · [BibTeX](paper/references.bib) |
| 检查复算输入 | [整理后的评测记录与脚本](paper/analysis/) |

　　表 3 的 `TeamDraft` 分支用于预览，`else` 分支用于实测版。补入新的实测值时，请一并记录权重版本、样本范围、解码方式、时间预算和分母。ZCY 两版与实际待测权重的对应关系仍待确认。

## 本地复算

　　使用 Python 3.10 以上版本，在仓库根目录运行以下命令即可核对归档统计并重放 400 盘棋谱。复算不需要模型权重、GPU 或 Stockfish。

```sh
python -m pip install -r requirements.txt
python -B paper/analysis/verify.py
python -B paper/analysis/sft2.py --pgn
```

　　在 [paper](paper/) 目录用 XeLaTeX 和 BibTeX 编译 `main.tex` 得到实测版。组内预览入口为 `team.tex`。完整命令、数据来源和复算范围见[说明](paper/README.md)。

　　仓库包含论文、图表源文件、模型发布资料摘录和脱敏评测记录。模型权重、训练语料和原始通用问答未收录。ICLR 样式文件保留原有版权说明，SFT1 归档所附的[许可证](paper/analysis/release/LICENSE)适用于对应材料。
