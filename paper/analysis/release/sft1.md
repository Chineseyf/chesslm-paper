# Chess-Qwen3.5-2B-SFT1

[Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) 全参数微调，用来下国际象棋（预测 Stockfish 的着法），同时保留原模型的对话能力。这是第一阶段 SFT 的最终模型（2026-12-10）。

- 纯文本模型（`Qwen3_5ForCausalLM`），没有原模型的视觉部分。
- 权重为 bf16，约 3.8 GB。**下棋时请按 float32 加载**，`chess_qwen.py` 已经这样做了。原因见下面的“精度”一节。
- 已用 transformers 5.25.1 测试。

## 文件

| 文件 | 说明 |
|---|---|
| `model.safetensors`, `config.json`, `generation_config.json` | 权重和配置 |
| `tokenizer.json`, `tokenizer_config.json`, `chat_template.jinja` | 分词器和对话模板，和原模型相同 |
| `chess_qwen.py` | 把局面拼成提示词、选出着法的脚本，也可以当作库用 |
| `LICENSE` | Apache-2.0，原模型的许可证 |

## 快速上手

```bash
pip install torch transformers python-chess
# 从开局走若干步（UCI 格式）后，问模型下一步
python chess_qwen.py --model . --moves e2e4 e7e5 g1f3 b8c6 f1b5
#   best move: g8f6 (Nf6)
#     g8f6   Nf6     0.188
#     a7a6   a6      0.142
#     ...
# 任意局面：FEN + 走到这个局面的最近几步
python chess_qwen.py --model . --fen "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3" --history e2e4 e7e5 g1f3 b8c6
# 在终端里和它下一盘（--white 表示你执白）
python chess_qwen.py --model . --play --white
```

作为库使用：

```python
import chess
from chess_qwen import load, best_move
model, tok = load(".")                      # 有 GPU 就用 GPU
move, probs = best_move(model, tok, chess.Board(fen), history=["e2e4", "e7e5"])   # history: 最近最多 8 步，从早到晚
```

## 输入格式（必须和训练时完全一致）

模型只在下面这种格式上训练过。换成 FEN、PGN 或自然语言来问，它基本不会下棋。

```
<|im_start|>user
board: a8_r b8_. c8_b d8_q e8_k f8_b g8_n h8_r a7_p ... h1_R
turn: b  castling: KQkq  ep: -
history: e2 e4, e7 e5, g1 f3, b8 c6, f1 b5
Best move?<|im_end|>
<|im_start|>assistant
<think>

</think>

move:
```

- `board`：64 个格子按 a8, b8, …, h8, a7, …, h1 的顺序排列，每格写成 `格子名_棋子`。大写是白方，小写是黑方，`.` 表示空格。
- `turn`：轮到哪方走，`w` 或 `b`。`castling`：易位权，写法同 FEN，没有时写 `-`。`ep`：只在真的能吃过路兵时写那个格子，否则写 `-`。
- `history`：走到这个局面的最近最多 8 步，从早到晚排列，每步写成 ` 起点 终点`。开局第一步没有历史，这一行就不写。
- 模型的回答形如 ` g8 f6<|im_end|>`；升变写成 ` e7 e8 q`。
- 这正是 `tok.apply_chat_template([{"role": "user", "content": ...}], add_generation_prompt=True, enable_thinking=False)` 的输出，再在末尾接上 `move:`。`chess_qwen.prompt()` 会生成这个提示词。

## 两种选着法的方式

| 方式 | 做法 | 测试集一致率 / 前 5 名 | 合法率 |
|---|---|---|---|
| `score`（默认） | 计算每个合法着法的对数概率，取最大的那个 | 39.6% / 77.3% | 100% |
| `generate` | 普通的贪心生成（vLLM 等推理服务就是这样） | 36.2% / 74.1% | 99.6% |

- 两种方式选出同一步的比例约为 76%，打分方式的一致率高约 3 个百分点。差别的来源：贪心生成是一个 token 一个 token 地取最大值，而打分是比较整步着法的概率。
- 用推理服务时，按上面的格式拼好提示词，设置 `temperature=0`、`max_tokens=7`。拿到回答后用 `chess_qwen.parse_move()` 解析，并检查着法是否合法。

## 精度

- bf16 权重按 float32 加载后，在 2000 个测试局面上选出的着法和原来的 float32 权重有 99.8% 相同，一致率 39.0% 对 39.05%。
- 如果整个模型都用 bf16 计算，着法打分会带上约 0.2 的数值噪声，3.4% 的局面会选出不同的着法，但总体一致率没有变化（39.1%）。
- 想加快速度，可以另外装 `flash-linear-attention` 和 `causal-conv1d`，可选。不装时 transformers 会退回到较慢的 PyTorch 实现，结果相同。

## 训练

- **象棋数据：** 约 634 万个局面，来自 Lichess 2024-06 和 2026-10 两个月的标准对局（覆盖各个分段）和 Lichess 战术题库。用 Stockfish 19 标注，每个局面算 50 万节点，取前 5 名着法。
- **训练目标（软标签）：** 每次从前 5 名着法里按胜率差抽样一步作为目标：p ∝ exp((胜率 − 最佳胜率) / 2)，胜率以百分点计。
- **保留对话能力：** 用原模型对约 73 万条通用问题自己生成回答（自蒸馏，覆盖思考和不思考两种模式），每步混入训练，损失权重 0.2。
- **超参：** 每步 64 个局面 + 16 条通用样本，学习率 1e-5（预热 3%，恒定到第 90000 步，再线性衰减 9000 步到 0），共 99000 步。

## 评测

测试局面和战术题都来自训练时没见过的对局和题目。

| 项目 | 本模型 | 原 Qwen3.5-2B |
|---|---|---|
| 与 Stockfish 最佳着法一致率 / 前 5 名（5000 个对局局面） | 39.6% / 77.3% | 约 8%（500 个验证局面，同样格式和打分方式） |
| 战术题第一步正确 / 整题解出（5004 道） | 66.8% / 50.0%（约相当于题目分 1600） | — |
| 对 Stockfish `UCI_Elo` 1320 档（每步 0.1 秒，100 盘，`generate` 方式） | 21 胜 56 和 23 负，得分 49% | — |
| 对 Stockfish `UCI_Elo` 1600 档 | 4 胜 36 和 60 负，得分 22% | — |
| GSM8K 不思考 / 思考 | 69.4% / 57.0% | 79.2% / 42.0% |

- 按 Elo 档的得分粗估，棋力大约在 1300–1400 分（Stockfish 的 Elo 刻度）。这个估计只适合相对比较。
- 思考模式的 GSM8K 反而比原模型高，主要是因为模型更少陷入重复循环：能在 7168 token 内写完思考的比例从 21% 升到 53%。
- 不思考模式比原模型低约 10 个百分点。

## 已知局限

- 只在上面那种棋盘格式里会下棋。用自然语言聊棋（给它 FEN 让它分析、讨论开局原则等）和原模型一样不行，还常常出错。
- 让它用思维链来下棋不会更好，反而更差。下棋请用不思考模式。
- 会说自己是 Qwen3.5，因为通用数据是原模型自己生成的。
- 日常对话、写作、代码、多轮对话和原模型相当，但不思考模式的数学能力有下降（见上表）。

## 许可证

Apache-2.0（见 `LICENSE`）。本模型基于 Qwen/Qwen3.5-2B 修改：全参数微调，只保留语言模型部分，权重转为 bf16。训练所用的 Lichess 对局和题库是 CC0。
