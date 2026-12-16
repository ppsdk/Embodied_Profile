"""Draw the worked timing examples in Section 4 of the manuscript."""

import argparse
from fractions import Fraction
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle


PERIOD = Fraction(1000, 30)
EXECUTED_STEPS = 15
OLD_STEPS_RESERVED = 8
REQUEST_TO_VALID_MS = 120
FIRST_HANDOFF = EXECUTED_STEPS * PERIOD
ILLUSTRATIVE_SPEEDUP_MS = 30
DISPATCH_OFFSET_MS = 1
FIGURE_WIDTH = 6.60

INK = "#1c2925"
MUTED = "#43564d"
GUIDE = "#c3cdc8"
PREFIX = "#136a9a"
READY = "#a04814"
WAIT = "#edf1ee"
ACTION = ("#536d77", "#25634d", "#6a5282")


def choose_font(font_path):
    if font_path is not None:
        font_manager.fontManager.addfont(font_path)
        return font_manager.FontProperties(fname=font_path).get_name()
    for name in ("Microsoft YaHei", "Noto Sans CJK SC", "Source Han Sans SC", "SimHei"):
        try:
            font_manager.findfont(name, fallback_to_default=False)
            return name
        except ValueError:
            continue
    raise RuntimeError("Pass --font with an installed font file that supports Simplified Chinese.")


def canvas(height, x_limits, y_limits):
    fig, axis = plt.subplots(figsize=(FIGURE_WIDTH, height))
    fig.subplots_adjust(left=0.21, right=0.965, bottom=0.19, top=0.86)
    axis.set_xlim(*x_limits)
    axis.set_ylim(*y_limits)
    axis.spines[["top", "left", "right"]].set_visible(False)
    axis.spines["bottom"].set_color(GUIDE)
    axis.tick_params(axis="x", length=3, color=GUIDE, pad=4)
    axis.tick_params(axis="y", length=0, pad=9)
    return fig, axis


def band(axis, start, end, y, height, color):
    axis.add_patch(Rectangle((float(start), y - height / 2), float(end - start), height,
                             facecolor=color, edgecolor="none"))


def marker(axis, x, y, symbol, color, filled=True):
    axis.plot(float(x), y, marker=symbol, markersize=4.6, linestyle="none", zorder=4,
              markerfacecolor=color if filled else "white", markeredgecolor=color,
              markeredgewidth=1.05)


def chunks_and_requests():
    for index, observed in enumerate((200, 700)):
        old_start = index * FIRST_HANDOFF
        launch = old_start + (EXECUTED_STEPS - OLD_STEPS_RESERVED) * PERIOD
        validated = launch + REQUEST_TO_VALID_MS
        planned_handoff = old_start + FIRST_HANDOFF
        yield observed, launch, validated, planned_handoff


def draw_adjacent_chunks():
    fig, axis = canvas(3.28, (-26, 1100), (0.09, 4.50))
    fig.text(0.035, 0.927, "30 Hz · K = 15 · D = 8", size=9.2, weight="bold")
    fig.text(0.965, 0.927, "演算示例 / Worked example", size=8.2, color=MUTED, ha="right")
    lanes = (4.02, 3.15, 2.27, 1.35, 0.52)
    axis.set_yticks(lanes, ["相机采集\nCamera", "请求与推理\nInference",
                          "就绪后等待\nReady to handoff", "控制指令\nPolicy commands",
                          "B 请求的旧动作\nOld actions for B"])
    axis.set_xticks([0, float(7 * PERIOD), 500, float(22 * PERIOD), 1000],
                    ["0\ntick 0", "233.3\ntick 7", "500\ntick 15",
                     "733.3\ntick 22", "1000\ntick 30"])
    axis.set_xlabel("共同时间轴 / Time (ms)", labelpad=4)

    for old_start, end, label, color in (
        (0, 500, "A[0–14]", ACTION[0]),
        (500, 1000, "B[8–22]", ACTION[1]),
        (1000, 1090, "C[8…]", ACTION[2]),
    ):
        band(axis, old_start, end, lanes[3], 0.41, color)
        axis.text((old_start + end) / 2, lanes[3], label, ha="center", va="center",
                  color="white", size=7.3, weight="bold")

    for old, letter, (observed, launch, validated, handoff) in zip("AB", "BC", chunks_and_requests()):
        dispatch = handoff + DISPATCH_OFFSET_MS
        marker(axis, observed, lanes[0], "o", PREFIX, filled=False)
        axis.text(float(observed) + 11, lanes[0] + 0.13, f"{letter} · t_obs", color=INK, va="bottom")
        band(axis, launch, validated, lanes[1], 0.34, "#d8e9f2")
        marker(axis, launch, lanes[1], "s", PREFIX)
        marker(axis, validated, lanes[1], "D", READY)
        axis.text(float(launch - 13), lanes[1], "t_req", ha="right", va="center", color=PREFIX)
        axis.text(float(validated + 14), lanes[1], "t_valid", ha="left", va="center", color=READY)
        axis.text(float((launch + validated) / 2), lanes[1] + 0.25, f"{letter} · 120 ms",
                  ha="center", va="bottom", size=7.1, weight="medium")
        axis.text(float((launch + validated) / 2), lanes[1] - 0.28, f"RTC 开 / on · {old} → {letter}",
                  ha="center", va="top", size=7.0, color=MUTED)
        band(axis, validated, handoff, lanes[2], 0.33, WAIT)
        axis.text(float((validated + handoff) / 2), lanes[2], f"{float(handoff - validated):.1f} ms",
                  ha="center", va="center", size=7.2, color=MUTED)
        axis.vlines(float(handoff), lanes[3] + 0.22, lanes[2] + 0.26,
                    colors=ACTION[1], linestyles="--", linewidth=1.0)
        marker(axis, dispatch, lanes[3] + 0.27, "v", ACTION[1])

    _, first_request, first_valid, first_handoff = next(chunks_and_requests())
    old_actions = [tick * PERIOD for tick in range(7, 15)]
    assert sum(step < first_valid for step in old_actions) == 4
    assert len(old_actions) == int((first_handoff - first_request) / PERIOD) == 8
    tick_y = lanes[-1] + 0.24
    for step in old_actions:
        marker(axis, step, tick_y, "o", PREFIX, filled=step < first_valid)
    axis.text(float((first_request + first_handoff) / 2), lanes[-1] - 0.02,
              "就绪前 4 步 · 接管前 8 步", ha="center", va="center", size=7.3, color=INK)
    axis.text(float((first_request + first_handoff) / 2), lanes[-1] - 0.26,
              "4 before ready · 8 before handoff", ha="center", va="center", size=7.1, color=MUTED)
    axis.text(787, lanes[-1] + 0.19, "▼ 首条新指令 / First new command",
              ha="center", va="center", size=7.25, color=ACTION[1])
    return fig


def eligible_slot(candidate):
    for index in range(4):
        slot = OLD_STEPS_RESERVED * PERIOD + index * PERIOD
        if slot >= candidate:
            return slot
    raise ValueError("Example must complete within the plotted slots.")


def draw_slot_comparison():
    fig, axis = canvas(3.07, (99, 320), (0.23, 5.05))
    fig.subplots_adjust(bottom=0.27, top=0.87)
    fig.text(0.035, 0.93, "就绪均提前 30 ms / Ready 30 ms earlier", size=8.8, weight="bold")
    fig.text(0.965, 0.93, "演算示例 / Worked example", size=8.1, color=MUTED, ha="right")
    planned = OLD_STEPS_RESERVED * PERIOD
    axis.set_xticks([100, 150, 200, 250, float(planned), 300], ["100", "150", "200", "250", "266.7", "300"])
    axis.set_xlabel("距请求发起 / Time since request (ms)", labelpad=4)
    axis.set_yticks([3.84, 3.05, 1.63, 0.84],
                    ["基线\nBaseline", "提速\nFaster", "基线\nBaseline", "提速\nFaster"])

    for baseline, rows, header, comparison in (
        (150, (3.84, 3.05), 4.66, "同一时槽 / Same slot"),
        (280, (1.63, 0.84), 2.41, "跨过时槽 / Crosses a slot"),
    ):
        optimized = baseline - ILLUSTRATIVE_SPEEDUP_MS
        delta = eligible_slot(baseline) - eligible_slot(optimized)
        axis.text(101, header, comparison, va="center", weight="bold", color=INK)
        axis.text(317, header, f"发令提前 / Dispatch gain  {float(delta):g} ms"
                  if not delta else f"发令提前 / Dispatch gain  {float(delta):.1f} ms",
                  ha="right", va="center", color=ACTION[1], weight="bold", size=7.8)
        axis.vlines(float(planned), min(rows) - 0.29, max(rows) + 0.29,
                    color=GUIDE, linewidth=0.8, linestyles=(0, (3, 3)), zorder=0)
        for t_valid, y in zip((baseline, optimized), rows):
            dispatch = eligible_slot(t_valid)
            axis.hlines(y, t_valid, float(dispatch), colors="#84968d", linewidth=1.2)
            marker(axis, t_valid, y, "o", READY, filled=False)
            marker(axis, dispatch, y, "D", ACTION[1])
            axis.text(t_valid - 3, y, str(t_valid), ha="right", va="center", color=READY)
            axis.text(float(dispatch) + 3, y, f"{float(dispatch):.1f}", ha="left", va="center",
                      color=ACTION[1], weight="medium")

    assert eligible_slot(150) - eligible_slot(120) == 0
    assert eligible_slot(280) - eligible_slot(250) == PERIOD
    handles = [
        Line2D([], [], color=READY, marker="o", markerfacecolor="white", linestyle="none",
               label="通过预校验 / Valid"),
        Line2D([], [], color=ACTION[1], marker="D", linestyle="none", label="首条新指令 / First command"),
        Line2D([], [], color=GUIDE, linestyle="--", label="计划时槽 / Planned slot"),
    ]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.55, 0.025),
               ncol=3, frameon=False, fontsize=7.1, handletextpad=0.24, columnspacing=0.85)
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent)
    parser.add_argument("--qa-pdf-dir", type=Path)
    parser.add_argument("--font", type=Path, help="Path to a Simplified Chinese font file")
    args = parser.parse_args()
    plt.rcParams.update({
        "font.family": choose_font(args.font), "font.size": 8.0, "text.color": INK,
        "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "pdf.fonttype": 42,
    })
    args.output.mkdir(parents=True, exist_ok=True)
    if args.qa_pdf_dir:
        args.qa_pdf_dir.mkdir(parents=True, exist_ok=True)
    for name, draw in (("adjacent-chunks", draw_adjacent_chunks), ("handoff-slots", draw_slot_comparison)):
        figure = draw()
        figure.savefig(args.output / f"{name}.png", dpi=300, facecolor="white")
        if args.qa_pdf_dir:
            figure.savefig(args.qa_pdf_dir / f"{name}.pdf", facecolor="white")
        plt.close(figure)


if __name__ == "__main__":
    main()
