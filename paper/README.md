# ChessLM 中英文论文 · LaTeX

　　正文 8 页，参考文献 1 页。主文档只报告可核对的训练日志、发布方结果与复测。SFT2 是主模型，粗体表示主模型，下划线标识其他组内模型。五个版本及 ChessLM 是本文的组织方式。ZCY-1 和 ZCY-2 暂按 500 万局面和 4.5 万成对排序两项日志编号，仍需与实际评测权重核对。署名待组内确认。

## 中文编译

　　使用安装了 ctex、Fandol、TikZ、natbib 和 fancyhdr 的 TeX Live 和 XeLaTeX、BibTeX。在仓库的 `paper/` 目录中依次运行以下命令。

```text
xelatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
xelatex -interaction=nonstopmode -halt-on-error main.tex
xelatex -interaction=nonstopmode -halt-on-error main.tex
```

　　生成 main.pdf。默认的 main.tex 只使用实测与已发布数据。若需组内讨论版，将上述四条命令中的 main 全部改为 team。两版的大表均位于正文第 5 页。team.tex 的表 3 包含模拟值，仅供讨论。首次编译可能提示缺少引用，完成全部四步后再检查日志。

<a id="english"></a>

## English edition

　　The [English paper](../docs/ChessLM-en.pdf) follows the Chinese edition page for page, with eight pages of text, figures and tables and one page of references. The [English preview](../docs/ChessLM-en-preview-simulated.pdf) includes simulated values in Table 3 on page 5 and is for layout review only. Individual authorship is pending team confirmation.

　　Run these commands from `paper/` with pdfLaTeX and BibTeX. The build uses the bundled ICLR 2025 style, Times, TikZ, microtype, float, colortbl, natbib and hyperref. TeX Live 2025 was used for the published PDFs.

```sh
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error english.tex
bibtex english
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error english.tex
pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error english.tex
```

　　The output is `english.pdf`. To build the layout preview, replace `english` with `english-team` in all four commands. Keep the full `paper/` tree when editing. [english.tex](english.tex) contains the abstract and introduction. Files in [en/](en/) mirror the Chinese sections. The two editions share [equations](shared.tex), [references](references.bib), the board and figure data. Keep [en/benchmark.tex](en/benchmark.tex) in sync with [benchmark.tex](benchmark.tex). The first branch serves the preview and the second supplies the main paper. The model IDs identify configurations, and formatting does not indicate rank.

　　英文实测版入口为 [english.tex](english.tex)，预览版为 [english-team.tex](english-team.tex)。请保留整个 `paper/` 目录，在该目录中编译。更新数据时同步修改两种语言的表格，复算共用下方脚本。

## 修改位置

| 文件 | 用途 |
|---|---|
| main.tex | 标题、摘要、引言、版式与章节顺序 |
| setup.tex、training.tex、models.tex | 问题定义、数据、监督目标、整步评分和模型配置 |
| results.tex、ablations.tex、matchtext.tex | 五个版本的历史记录，固定权重的配对分析，单步延迟 |
| cases.tex、discussion.tex | 训练曲线、案例、相关工作、总结反思 |
| figures | TikZ 绘图和棋盘。独立重绘棋盘可在该目录运行 pdflatex board.tex |
| references.bib、shared.tex | 文献库、符号和公式 |
| benchmark.tex | 第 5 页表 3。TeamDraft 为组内预览分支，else 为实测分支。数据单位与统计条件见表头 |
| analysis | 统计复算、脱敏记录和早期 SFT1 发布说明 |

## 复算数据

　　使用 Python 3.10 以上与 NumPy，在 `paper/` 目录运行下列命令。计算不依赖网络、模型或显卡，仅复核归档数据所支持的统计量。

```text
python -B analysis/verify.py
python -B analysis/sft2.py
```

- static.csv.gz 来自本轮 SFT2 的 5,000 个局面与单步计时，包含匿名来源组号、两种预测、候选和计时，不含对局标识或问答。原始文件的每个局面、所选合法走法和单步返回已逐行核对。硬件为 RTX 4090 D。
- tactics.csv.gz 来自本轮全部 5,004 道题，记录主口径、严格题解判定和首着将死。主口径允许任意立即将死。提取时依次回放每一步并枚举题面合法着，压缩记录只含重算计数所需字段。
- sft2.csv、openings.csv、fallback.csv 和 SFT2.pgn 覆盖固定 SFT2 的 400 盘。安装 chess 1.11.2 后，运行 python -B analysis/sft2.py --pgn 可逐盘核对棋谱。
- paired.csv 记录固定 SFT1 的 400 盘，每档 50 个开局换色，Stockfish 19 每步 0.1 秒。match_row 为训练库匹配行，0 表示无匹配。positions.csv.gz 为该版本独立抽样的静态复测。不同于 SFT2 对 SFT1 的 400 盘直接交手。
- train.csv 来自固定首选 46,875 步训练中的 46,863 条连续日志，按训练步每千步取均值，首个记录为第 13 步。validation.csv.gz 保存同一批验证局面在两个检查点的整步预测。
- sample-cp.json.gz 是发布训练库第 500 行起每隔 1,000 行抽取的引擎候选分值。release/aggregates.json 记录发布方的样本量和战绩，配套论文引用提供模型卡链接。发布方汇总不能恢复逐局不确定性。
- 置信区间以来源对局、战术题或开局为单位成组重抽十万次，种子为 20261225。静态和战术的程序对具有相同样本量和两项净差值的组计数，等价于对组有放回抽取。区间反映给定模型下样本构成的波动。

　　仓库保留复算所需字段，不含模型、通用问答、整套训练库或远程运行环境。完整训练与推理、逐盘引擎重放及全训练库重合扫描不属于本仓库能单独重现的范围。