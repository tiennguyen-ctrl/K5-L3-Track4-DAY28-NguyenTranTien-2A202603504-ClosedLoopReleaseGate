"""ST1 · So độ rộng khoảng tin cậy 95 %: bootstrap theo lượt chạy và bootstrap theo cụm cảnh.

Chạy từ thư mục gốc:  python stretch/cluster_bootstrap.py
  Thí nghiệm A: 60 kịch bản của data/my_data, 15 cụm theo `cluster_id`.
  Thí nghiệm B (dựng thêm): 15 cảnh gốc, mỗi cảnh 4 biến thể gần giống nhau, để các lượt trong cụm thật sự tương quan.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib import sim  # noqa: E402
from lib.io import load_pack  # noqa: E402
from starter.diagnosis import scene_cluster_bootstrap_ci  # noqa: E402

N_BOOT, SEED = 2000, 13
PACKAGES = {
    "v1": ("SafeRule", "v1"),
    "v2_monolith": ("PercMLP", "v2"),
    "v2_staged_patch": ("PercMLP_plus", "v2_patched"),
}


def intraclass_corr(success: np.ndarray, clusters: np.ndarray) -> float:
    """ICC một chiều (cụm cùng cỡ): 0 = các lượt trong cụm độc lập, 1 = giống hệt nhau."""
    groups = [success[clusters == c] for c in np.unique(clusters)]
    k, n = len(groups), len(groups[0])
    means = np.array([g.mean() for g in groups])
    between = n * np.sum((means - success.mean()) ** 2) / (k - 1)
    within = sum(np.sum((g - g.mean()) ** 2) for g in groups) / (k * (n - 1))
    denom = between + (n - 1) * within
    return float((between - within) / denom) if denom > 0 else 0.0


def compare(success: np.ndarray, clusters: np.ndarray) -> dict:
    episode = scene_cluster_bootstrap_ci(success, np.arange(len(success)), N_BOOT, SEED)
    cluster = scene_cluster_bootstrap_ci(success, clusters, N_BOOT, SEED)
    width_ep, width_cl = episode[1] - episode[0], cluster[1] - cluster[0]
    return {
        "success_rate": float(success.mean()),
        "icc": intraclass_corr(success, clusters),
        "episode_ci": episode,
        "cluster_ci": cluster,
        "width_ratio": float(width_cl / width_ep) if width_ep > 0 else None,
    }


def run(scenarios: list[dict], planner: str, delays: np.ndarray, missed: np.ndarray) -> np.ndarray:
    return np.array(
        [
            sim.run_episode(planner, sc, det_detect_delay_s=float(delays[i]), det_missed=bool(missed[i]))["success"]
            for i, sc in enumerate(scenarios)
        ],
        dtype=float,
    )


def correlated_scenes(seed: int = SEED) -> tuple[list[dict], np.ndarray]:
    """15 cảnh gốc x 4 lượt chỉ khác nhau rất ít (như nhiều cửa sổ cắt từ cùng một đoạn phố)."""
    rng = np.random.default_rng(seed)
    scenarios, clusters = [], []
    for scene in range(15):
        base = {"v_init": rng.uniform(1.55, 1.95), "t_cut": rng.uniform(2.0, 3.6),
                "gap_cut": rng.uniform(1.0, 3.0), "v_lead": rng.uniform(0.0, 0.35), "gap_rear": rng.uniform(1.85, 2.45)}
        for _ in range(4):
            sc = dict(base)
            sc["gap_cut"] += rng.uniform(-0.05, 0.05)
            sc["v_init"] += rng.uniform(-0.02, 0.02)
            scenarios.append({k: float(v) for k, v in sc.items()})
            clusters.append(scene)
    return scenarios, np.array(clusters)


def main() -> None:
    data = load_pack(ROOT / "data" / "my_data").scenarios
    keys = ("v_init", "t_cut", "gap_cut", "v_lead", "gap_rear")
    mine = [{k: float(data[k][i]) for k in keys} for i in range(len(data["v_init"]))]
    out = {"A_my_data": {}, "B_correlated": {}}
    for name, (planner, det) in PACKAGES.items():
        success = run(mine, planner, data[f"{det}_delay"], data[f"{det}_missed"])
        out["A_my_data"][name] = compare(success, data["cluster_id"])

    scenes, clusters = correlated_scenes()
    zeros = np.zeros(len(scenes))
    for planner in ("PercMLP", "SafeRule"):
        out["B_correlated"][planner] = compare(run(scenes, planner, zeros, zeros.astype(bool)), clusters)

    (ROOT / "stretch" / "cluster_bootstrap.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
