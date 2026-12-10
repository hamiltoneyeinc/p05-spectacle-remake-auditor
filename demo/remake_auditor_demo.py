#!/usr/bin/env python3
"""Public Open Demo — P05 Single-Order Spectacle Pose, Minkwitz Swim & Vertical Prism Auditor.

Demonstrates the verified separation between ordered Rx, vertex-shifted lensometer target,
and Martin's oblique as-worn power, plus Prentice vertical prism and Minkwitz PAL gradient floor.
Batch optical-lab integration and multi-rule remake root-cause classification reside in the
commercial dual-licensed engine outside this public repository.
"""
from __future__ import annotations

import argparse
import json
import math


def audit_single_order(
    s_od_D: float,
    s_os_D: float,
    n_lens: float = 1.50,
    tilt_deg: float = 10.0,
    dv_mm: float = 0.0,
    y_read_mm: float = 10.0,
    add_D: float = 2.0,
    corridor_mm: float = 14.0,
    cyl_alert_D: float = 0.25,
    prism_alert_PD: float = 1.50,
) -> dict:
    for v in (s_od_D, s_os_D, n_lens, tilt_deg, dv_mm, y_read_mm, add_D, corridor_mm, cyl_alert_D, prism_alert_PD):
        if not math.isfinite(v):
            raise ValueError(f"Non-finite input: {v}")
    if n_lens <= 1.0 or y_read_mm < 0.1 or corridor_mm < 1.0 or add_D < 0.0 or cyl_alert_D <= 0.0 or prism_alert_PD <= 0.0:
        raise ValueError("Invalid physical bounds (require n>1, y_read>=0.1 mm, corridor>=1.0 mm, positive alerts)")
    if not (0.0 <= tilt_deg < 45.0):
        raise ValueError("tilt_deg must lie in [0, 45)")

    th = math.radians(tilt_deg)
    s2 = math.sin(th) ** 2
    t2 = math.tan(th) ** 2
    dv_m = dv_mm * 1e-3

    def eye_pose(s0: float) -> dict:
        den = 1.0 - dv_m * s0
        if den <= 0.2:
            raise ValueError("Vertex shift outside valid optical domain")
        s_v = s0 / den
        s_p = s_v * (1.0 + s2 / (2.0 * n_lens))
        c_ind = s_p * t2
        dse = (s_p + 0.5 * c_ind) - s0
        for val in (s_v, s_p, c_ind, dse):
            if not math.isfinite(val):
                raise ValueError("Derived optical quantity overflowed")
        return {
            "ordered_S_D": s0,
            "vertex_target_D": s_v,
            "as_worn_S_D": s_p,
            "induced_cyl_D": c_ind,
            "pose_dSE_D": dse,
            "exceeds_cyl_alert": bool(abs(c_ind) > cyl_alert_D),
        }

    p_vert_PD = abs(s_od_D - s_os_D) * (y_read_mm * 0.1)
    mink_floor_D_mm = (2.0 * add_D) / corridor_mm
    if not (math.isfinite(p_vert_PD) and math.isfinite(mink_floor_D_mm)):
        raise ValueError("Derived prism or Minkwitz value is non-finite")
    return {
        "OD": eye_pose(s_od_D),
        "OS": eye_pose(s_os_D),
        "vertical_prism_imbalance_PD": p_vert_PD,
        "exceeds_vertical_prism_alert": bool(p_vert_PD > prism_alert_PD),
        "minkwitz_floor_D_per_mm": mink_floor_D_mm,
        "high_wrap_thick_raytrace_recommended": bool(max(abs(s_od_D), abs(s_os_D)) >= 5.0 and tilt_deg >= 12.0),
    }


def main() -> None:
    p = argparse.ArgumentParser(description="P05 Open Single-Order Spectacle Remake Auditor Demo")
    p.add_argument("--od", type=float, default=-1.0, help="OD sphere (D)")
    p.add_argument("--os", type=float, default=-4.0, help="OS sphere (D)")
    p.add_argument("--n", type=float, default=1.67, help="Refractive index")
    p.add_argument("--tilt", type=float, default=15.0, help="Frame tilt/wrap angle (deg)")
    p.add_argument("--add", type=float, default=2.0, help="PAL add power (D)")
    p.add_argument("--corridor", type=float, default=14.0, help="PAL corridor length (mm)")
    args = p.parse_args()
    print(json.dumps(
        audit_single_order(args.od, args.os, args.n, args.tilt, add_D=args.add, corridor_mm=args.corridor),
        indent=2,
        allow_nan=False,
    ))


if __name__ == "__main__":
    main()
