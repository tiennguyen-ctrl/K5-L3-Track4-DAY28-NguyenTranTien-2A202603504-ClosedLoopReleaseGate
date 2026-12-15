"""ST2 · Săn ca nguy hiểm của `PercMLP_plus` bằng Cross-Entropy Method, so với Monte Carlo đều.

Chạy từ thư mục gốc:  python stretch/cem_hunter.py
Lỗi = va chạm hoặc min_ttc < 0,4 s. Mỗi lần săn có ngân sách 120 lượt gọi `lib.sim.run_episode`.
Lặp 50 seed để kết luận không phụ thuộc may rủi.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib import sim  # noqa: E402
from starter.scenarios import min_ttc  # noqa: E402

PLANNER = "PercMLP_plus"
BUDGET, POP, N_ELITE, N_SEEDS = 120, 20, 5, 50
TTC_FAIL = 0.4
NAMES = ("v_init", "gap_cut", "extra_delay_s")
LOW = np.array([1.4, 1.0, 0.0])
HIGH = np.array([2.0, 3.5, 0.8])
# Hai không gian tìm kiếm: (trễ thêm tối đa). "rare" theo dải trễ nhỏ của đề, lỗi hiếm hơn.
SPACES = {"wide_delay_0_to_0.8": 0.8, "rare_delay_0_to_0.2": 0.2}


def probe(x: np.ndarray) -> tuple[float, bool]:
    """Trả (độ nguy hiểm, có lỗi). Độ nguy hiểm = min_ttc (càng nhỏ càng nguy hiểm), va chạm = 0."""
    v_init, gap_cut, delay = (float(v) for v in x)
    scenario = {"v_init": v_init, "t_cut": 2.0, "gap_cut": gap_cut, "v_lead": 0.05}
    ep = sim.run_episode(PLANNER, scenario, extra_delay_s=delay)
    ttc = 0.0 if ep["collided"] else min(min_ttc(ep["gaps_m"], ep["ego_speeds"], ep["lead_speeds"]), 10.0)
    return ttc, bool(ep["collided"] or ttc < TTC_FAIL)


def monte_carlo(rng: np.random.Generator) -> list[tuple[np.ndarray, float, bool]]:
    return [(x, *probe(x)) for x in rng.uniform(LOW, HIGH, size=(BUDGET, len(NAMES)))]


def cem(rng: np.random.Generator) -> list[tuple[np.ndarray, float, bool]]:
    mean, std = (LOW + HIGH) / 2, (HIGH - LOW) / 2
    history = []
    for generation in range(BUDGET // POP):
        if generation == 0:
            xs = rng.uniform(LOW, HIGH, size=(POP, len(NAMES)))
        else:
            xs = np.clip(rng.normal(mean, std, size=(POP, len(NAMES))), LOW, HIGH)
        batch = [(x, *probe(x)) for x in xs]
        history += batch
        elite = np.array([x for x, _, _ in sorted(batch, key=lambda r: r[1])[:N_ELITE]])
        mean = elite.mean(axis=0)
        std = np.maximum(elite.std(axis=0), 0.05 * (HIGH - LOW))  # sàn độ lệch để không co sụp quá sớm
    return history


def uniform_grid() -> dict:
    """Quét lưới đều 5 x 6 x 4 = 120 lượt (tất định), duyệt theo thứ tự v_init -> gap_cut -> delay."""
    axes = [np.linspace(lo, hi, n) for lo, hi, n in zip(LOW, HIGH, (5, 6, 4))]
    flags = [probe(np.array([v, g, d]))[1] for v in axes[0] for g in axes[1] for d in axes[2]]
    fails = [i for i, failed in enumerate(flags) if failed]
    return {"failures_per_120": len(fails), "calls_to_first_failure": fails[0] + 1 if fails else None}


def summarize(search) -> dict:
    counts, firsts = [], []
    for seed in range(N_SEEDS):
        history = search(np.random.default_rng(seed))
        fails = [i for i, (_, _, failed) in enumerate(history) if failed]
        counts.append(len(fails))
        firsts.append(fails[0] + 1 if fails else BUDGET + 1)
    return {
        "mean_failures_per_120": float(np.mean(counts)),
        "median_calls_to_first_failure": float(np.median(firsts)),
        "runs_without_failure": int(sum(c == 0 for c in counts)),
    }


def max_failing_gap(v_init: float, delay: float) -> float | None:
    """Khoảng cắt lớn nhất vẫn còn lỗi, quét bước 0,01 m: cho thấy trục trễ đẩy biên đi bao xa."""
    failing = [g for g in np.arange(LOW[1], HIGH[1] + 1e-9, 0.01) if probe(np.array([v_init, g, delay]))[1]]
    return round(float(max(failing)), 2) if failing else None


def failure_kinds(history: list) -> dict:
    """Phân loại các lỗi tìm được: đâm vật cản phía trước, bị xe sau tông, hay chỉ suýt va (TTC < 0,4 s)."""
    kinds = {"front_collision": 0, "rear_collision": 0, "ttc_only": 0}
    for x, _, failed in history:
        if not failed:
            continue
        v_init, gap_cut, delay = (float(v) for v in x)
        scenario = {"v_init": v_init, "t_cut": 2.0, "gap_cut": gap_cut, "v_lead": 0.05}
        ep = sim.run_episode(PLANNER, scenario, extra_delay_s=delay)
        key = "front_collision" if ep["front_collision"] else "rear_collision" if ep["rear_collision"] else "ttc_only"
        kinds[key] += 1
    return kinds


def main() -> None:
    global HIGH
    out = {"planner": PLANNER, "budget": BUDGET, "seeds": N_SEEDS, "spaces": {}}
    out["max_failing_gap_m"] = {
        f"v={v}": {f"delay={d}": max_failing_gap(v, d) for d in (0.0, 0.2, 0.4, 0.8)} for v in (1.4, 1.7, 2.0)
    }
    for label, max_delay in SPACES.items():
        HIGH = np.array([2.0, 3.5, max_delay])
        mc, ce = summarize(monte_carlo), summarize(cem)
        history = cem(np.random.default_rng(0))
        worst_x, worst_ttc, _ = min(history, key=lambda r: (r[1], -r[0][1]))
        out["spaces"][label] = {
            "bounds": {n: [float(lo), float(hi)] for n, lo, hi in zip(NAMES, LOW, HIGH)},
            "uniform_grid": uniform_grid(),
            "monte_carlo": mc,
            "cem": ce,
            "failure_yield_ratio": ce["mean_failures_per_120"] / max(mc["mean_failures_per_120"], 1e-9),
            "cem_seed0_worst": {**{n: float(v) for n, v in zip(NAMES, worst_x)}, "min_ttc_s": worst_ttc},
            "cem_seed0_failure_kinds": failure_kinds(history),
        }
    (ROOT / "stretch" / "cem_hunter.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
