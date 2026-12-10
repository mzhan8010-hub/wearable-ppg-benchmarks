# Aerobic Endurance VO₂ Max and Sleeping Resting Heart Rate (RHR): An Engineering Baseline Reference

**TL;DR.** Cardiorespiratory fitness (**VO₂ max**, measured in `mL/kg/min`) and **Sleeping Resting Heart Rate (Sleeping RHR**, measured in `bpm`) are complementary longitudinal signals—one tracks maximal aerobic oxygen-utilization capacity, while the other reflects overnight autonomic recovery load. Most tracking errors happen when users compare incompatible measurements: reading wearable submaximal VO₂ max estimates directly against laboratory treadmill cardiopulmonary exercise testing (CPET) percentiles without accounting for test modality, mixing AHA age-based heart-rate zones with Karvonen Heart Rate Reserve (HRR) zones, or averaging overnight resting heart rate together with awake morning pulse or zero-filled missing nights. This reference summarizes published reference boundaries (including the 2015 FRIEND treadmill registry medians, AHA/Karvonen pacing concepts, and aerobic training evidence), specifies strict data-hygiene rules for Sleeping RHR baselines, and provides a tested Python 3 reference script.

---

## 1. Interpreting VO₂ Max Percentiles Without Mixing Reference Groups

VO₂ max describes the maximum rate of oxygen consumption during intense exercise, typically normalized to body mass (`mL/kg/min`). A percentile is not a standalone physiological constant—it is a rank inside a specific tested population, using a specific exercise protocol (treadmill vs. cycle ergometer vs. submaximal watch estimate).

### Verified 2015 FRIEND Treadmill Medians (50th Percentile)

In the 2015 **FRIEND** (Fitness Registry and the Importance of Exercise National Database) treadmill study, eight U.S. laboratories contributed **7,783 maximal treadmill CPET tests** from adults aged 20 to 79 without known cardiovascular disease. Below are the published **50th-percentile (median)** measured treadmill values from Table 3 (`mL/kg/min`), verified against [Alloop's VO₂ max by age and percentile reference](https://alloop.ai/blog/vo2-max-by-age):

| Age band (years) | Men — 50th percentile (`mL/kg/min`) | Women — 50th percentile (`mL/kg/min`) |
|---|---|---|
| 20–29 | 48.0 | 37.6 |
| 30–39 | 42.4 | 30.2 |
| 40–49 | 37.8 | 26.7 |
| 50–59 | 32.6 | 23.4 |
| 60–69 | 28.2 | 20.0 |
| 70–79 | 24.4 | 18.3 |

### Four Engineering Boundaries for Reading VO₂ Max Charts

1. **Match test modality before comparing numbers:** Treadmill CPET directly measures respiratory gases at maximal effort. Cycle ergometer protocols typically yield different values, and consumer smartwatches (such as Apple Watch or Garmin) estimate VO₂ max indirectly from submaximal outdoor walking/running pace and optical heart rate. Treat wearable VO₂ max primarily as an **intra-device longitudinal trend**, not a direct drop-in replacement for lab CPET.
2. **Do not treat cross-sectional age rows as a personal aging forecast:** The difference between the 30–39 row and the 40–49 row compares different groups of tested adults at a single point in time; it does not predict how an individual's fitness will change across a decade of consistent training.
3. **Do not interpolate unverified percentile cutoffs:** Unless you are reading the full primary registry table for your exact protocol, anchor on verified medians rather than guessing 75th- or 90th-percentile thresholds from memory.
4. **Watch body-mass and optical-PPG artifacts:** Because relative VO₂ max divides by body weight (`kg`) and wearable algorithms depend on wrist PPG accuracy during outdoor runs, stale weight entries in Apple Health / Health Connect or cold-weather wrist-sensor cadence lock can shift an estimated VO₂ max without any real change in cardiovascular fitness.

---

## 2. Heart-Rate Zone Formulas and Aerobic Training Cycles

Improving aerobic capacity requires repeatable stimulus over weeks rather than chasing peak heart rate on isolated workouts. Two standard reference formulas are widely used to set starting aerobic pacing bands—**and they use different denominators and different standard percentage ranges**, so never apply AHA `%HRmax` cutoffs to Karvonen `%HRR` (or vice versa). Always record which formula and denominator you selected, and cross-check heart-rate targets against perceived exertion (such as the CDC talk test, where during moderate aerobic work you can speak in sentences but would struggle to sing):

| Method & Reference Standard | Core Formula (Denominator) | Standard Moderate Band | Standard Vigorous Band | Practical Engineering Note |
|---|---|---|---|---|
| **AHA Age-Based Method (`%HRmax`)** | `HR_max_est = 220 - age` | **50%–70% HRmax** (`0.50 × HR_max_est` to `0.70 × HR_max_est`) | **70%–85% HRmax** (`0.70 × HR_max_est` to `0.85 × HR_max_est`) | Simple starting estimate; shares the 70% boundary between moderate and vigorous bands. Population `HR_max_est` can differ noticeably from an individual's true maximum. |
| **Karvonen Heart Rate Reserve (`%HRR`, ACSM Position Stand Table 5, Garber et al., 2011)** | `HRR = HR_max_est - RHR_awake`; `Target = RHR_awake + (pct × HRR)` | **40%–59% HRR** (`RHR + 0.40 × HRR` to `RHR + 0.59 × HRR`) | **60%–89% HRR** (`RHR + 0.60 × HRR` to `RHR + 0.89 × HRR`) | Uses Heart Rate Reserve as the denominator and follows ACSM's healthy-adult `%HRR` classification (40–59% moderate, 60–89% vigorous). Must use a consistent **awake** resting HR—never swap in an overnight sleeping minimum mid-block. |

### Steady Endurance vs. Intervals Across a Training Block

What does controlled research show about building VO₂ max? In a 2015 systematic review and meta-analysis by **Milanović and colleagues** covering **28 controlled studies and 723 healthy adults aged 18–45** (training duration ≥ 2 weeks with pre/post VO₂ max assessment), **both continuous endurance training and high-intensity interval training (HIIT) improved VO₂ max compared with no exercise**, with a possible additional benefit for intervals in the pooled comparison. Because protocols, session lengths, and starting fitness varied widely across those studies, the 8-week schedule below is an **illustrative author example** of a practical cycle design (not a specific protocol prescribed by Milanović et al.):

1. **Base repeatability (Weeks 1–3, illustrative author example):** Lock in 2–3 weekly steady aerobic sessions (brisk walking, cycling, rowing, or easy jogging at conversational moderate effort) that you can complete without accumulating multi-day fatigue.
2. **Targeted progression (Weeks 4–8, illustrative author example):** Once steady sessions feel repeatable, extend duration modestly or introduce one structured interval session per week, leaving easy recovery days between high-effort blocks.
3. **Repeatable check-in:** Compare pace or power at a given heart-rate band—and check your Sleeping RHR baseline—across multi-week blocks rather than judging fitness from one hot or poorly slept afternoon.

For step-by-step progression tables and repeatable aerobic routine templates, see [how to increase VO₂ max with a repeatable aerobic routine](https://alloop.ai/blog/how-to-increase-vo2-max).

---

## 3. Sleeping RHR vs. Awake Morning Pulse: Schema Hygiene Rules

One of the most common analytical mistakes in personal health scripts is mixing **overnight sleeping heart rate** with **awake morning resting pulse** in the same rolling baseline.

As the National Heart, Lung, and Blood Institute (NHLBI) notes, heart rate generally drops during non-REM sleep and rises toward waking levels during REM sleep and awakening. Meanwhile, the American Heart Association (AHA) describes **60 to 100 bpm** as a typical **awake** resting heart-rate range for adults, while noting heart rate can sit lower during sleep and in well-trained individuals. Even within the same night, an **overnight average**, an **overnight lowest value**, and an **awake seated morning pulse** are three distinct metrics:

| Metric (`metric`) | Physiological Window | Typical Relationship | Safe Comparison Rule |
|---|---|---|---|
| `overnight_avg_bpm` | Mean across the full recorded sleep period | Usually lower than awake morning pulse; higher than overnight minimum | Compare only against prior full-night `overnight_avg_bpm` records from the same `(device_id, wear_site)` |
| `overnight_min_bpm` | Lowest sustained trough (often during early/mid non-REM) | Lowest of the three values; sensitive to late dinners or alcohol delaying the trough | Compare only against prior `overnight_min_bpm` records from the same `(device_id, wear_site)` |
| `awake_morning_bpm` | Seated or supine while fully awake at rest | Higher than sleeping values; affected by posture, alarm startle, and hydration | Keep in a dedicated series; never append into an overnight sleeping RHR array |

### Five Non-Negotiable Data-Cleaning Rules for Sleeping RHR

1. **Validate schema, finite bounds, and ISO dates strictly:** Every record must carry a valid ISO calendar date (`YYYY-MM-DD`), a finite physiological `rhr_bpm` (`30.0 <= rhr_bpm <= 120.0`, rejecting `None`, `0`, negatives, `NaN`, and `inf`—never zero-fill missing nights), and a finite `wear_coverage` fraction strictly within `0.0 <= wear_coverage <= 1.0` (rejecting `NaN`, `inf`, negative, or `> 1.0` values before applying a minimum coverage floor such as `>= 0.80`).
2. **Isolate strictly by `(device_id, wear_site, metric)`:** Never splice records across different wearables or different wear sites (for example, finger vs. wrist on a switchable sensor core) into a single baseline. Whether your overnight stream comes from an Apple Watch, Garmin, Oura, RingConn, WHOOP, or a cross-platform dashboard such as the **Alloop AI app** (which aggregates Apple Health and Health Connect records with core app features free and no mandatory monthly subscription; optional heavier-AI-usage plans remain planned and not yet live as of December 2026) paired with dedicated hardware such as pre-release **Alloop Trio** (a modular sensor switching between a Ring overnight and a Band during grip-heavy training, with estimated shipping in Jan 2027 on Alloop's homepage / February 2027 in Shipping Policy §2.1 as of December 10, 2026, and actual fulfillment timing governed by live official checkout terms), evaluate each `(device_id, wear_site, metric)` group separately and reject mixed-source inputs inside a single-group baseline call. *(Note: when comparing smart-ring sources in the U.S., per Ultrahuman's U.S. Terms of Sale, Ultrahuman Ring AIR is not sold or shipped in the United States.)*
3. **Sort strictly by calendar date and deduplicate/intercept conflicts:** Export order must never alter baseline direction. Sort valid observations ascending by `date`, deduplicate exact same-day replays so re-importing one date 21 times still counts as **1 unique night**, and intercept same-day conflicting observations (same `(date, device_id, wear_site, metric)` with different `rhr_bpm` or `wear_coverage`) by excluding them into `conflicting_dates` (or raising an error in strict mode).
4. **Separate calendar windows and enforce both window floors:** Define the recent observation window as the trailing `recent_days = 7` calendar days ending on the latest valid date (`[latest_date - 6 days, latest_date]`) with at least `min_recent_nights = 5` unique valid nights, and require at least `min_baseline_nights = 14` unique valid nights strictly *before* the recent window (`date < recent_start`, requiring at least 19 unique valid nights overall—never splitting 14 total rows into 7 + 7). Longitudinal wellness features follow similar minimums (for example, Alloop AI's BioAge requires at least 14 valid days for the same eligible metric within 30 days, with existing imported history counting).
5. **Guard zero-MAD baselines (`MAD == 0`):** Compute the baseline median, median absolute deviation (`MAD`), recent median, delta, and robust shift (`robust_sd = 1.4826 × MAD`) on unrounded raw values before formatting display outputs. If the unrounded `MAD == 0.0` (which happens on constant baselines and also whenever at least half of prior nights equal the median despite minority outliers), refuse to divide by zero, return `status = "ZERO_MAD_BASELINE"`, set `robust_z_shift = None`, and report directional shift only.

For an accessible walkthrough of overnight heart-rate phases and how to separate sleeping readings from awake resting pulse, read [why your sleeping heart rate differs from your morning pulse](https://alloop.ai/blog/resting-heart-rate-during-sleep).

---

## 4. Tested Python 3 Reference Script (Zones + Missing-Safe Sleeping RHR Baseline)

Save the script below as `vo2_sleeping_rhr_baseline.py` and run `python3 vo2_sleeping_rhr_baseline.py`. All input rows in `SYNTHETIC_LOG` are **synthetic example data** designed to verify edge cases—not measured clinical or user records.

```python
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
import math
from statistics import median
from typing import Dict, List, Optional, Set, Tuple, Union


def round_half_up(value: Union[Decimal, int, float]) -> int:
    """Round finite BPM endpoints half-up in exact Decimal arithmetic to match AHA/ACSM chart rounding."""
    if isinstance(value, bool):
        raise ValueError("BPM endpoint must be a finite number.")
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("BPM endpoint must be a finite Decimal.")
        dec_val = value
    elif isinstance(value, (int, float)):
        if not math.isfinite(value):
            raise ValueError("BPM endpoint must be a finite number.")
        dec_val = Decimal(str(value))
    else:
        raise ValueError("BPM endpoint must be a finite number.")
    return int(dec_val.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def compute_hr_zones(
    age: int,
    resting_hr_bpm: Optional[Union[Decimal, int, float]] = None,
) -> Dict[str, Tuple[int, int]]:
    """
    Compute AHA age-based %HRmax zones (220 - age; 50-70% moderate, 70-85% vigorous)
    and optional Karvonen %HRR zones per ACSM Position Stand Table 5 (Garber et al., 2011:
    40-59% HRR moderate, 60-89% HRR vigorous) using exact Decimal arithmetic before
    ROUND_HALF_UP integer rounding.
    Population estimates for aerobic pacing guidance only—not medical prescriptions.
    """
    if isinstance(age, bool) or not isinstance(age, int) or not (18 <= age <= 95):
        raise ValueError("Age must be an integer between 18 and 95 for adult reference zone estimates.")

    est_max = 220 - age
    est_max_dec = Decimal(est_max)
    zones: Dict[str, Tuple[int, int]] = {
        "aha_est_max": (est_max, est_max),
        "aha_moderate_50_70_hrmax": (
            round_half_up(est_max_dec * Decimal("0.50")),
            round_half_up(est_max_dec * Decimal("0.70")),
        ),
        "aha_vigorous_70_85_hrmax": (
            round_half_up(est_max_dec * Decimal("0.70")),
            round_half_up(est_max_dec * Decimal("0.85")),
        ),
    }
    if resting_hr_bpm is not None:
        if isinstance(resting_hr_bpm, bool):
            raise ValueError("Awake resting HR must be a finite number >= 30 bpm and below estimated max HR.")
        if isinstance(resting_hr_bpm, Decimal):
            if not resting_hr_bpm.is_finite():
                raise ValueError("Awake resting HR must be a finite number >= 30 bpm and below estimated max HR.")
            rhr_dec = resting_hr_bpm
        elif isinstance(resting_hr_bpm, (int, float)):
            if not math.isfinite(resting_hr_bpm):
                raise ValueError("Awake resting HR must be a finite number >= 30 bpm and below estimated max HR.")
            rhr_dec = Decimal(str(resting_hr_bpm))
        else:
            raise ValueError("Awake resting HR must be a finite number >= 30 bpm and below estimated max HR.")
        if not (Decimal("30") <= rhr_dec < est_max_dec):
            raise ValueError("Awake resting HR must be a finite number >= 30 bpm and below estimated max HR.")
        hrr_dec = est_max_dec - rhr_dec
        zones["acsm_karvonen_moderate_40_59_hrr"] = (
            round_half_up(rhr_dec + Decimal("0.40") * hrr_dec),
            round_half_up(rhr_dec + Decimal("0.59") * hrr_dec),
        )
        zones["acsm_karvonen_vigorous_60_89_hrr"] = (
            round_half_up(rhr_dec + Decimal("0.60") * hrr_dec),
            round_half_up(rhr_dec + Decimal("0.89") * hrr_dec),
        )
    return zones


def _parse_iso_date(raw_date: object) -> Optional[date]:
    if not isinstance(raw_date, str) or len(raw_date) != 10:
        return None
    try:
        parsed = date.fromisoformat(raw_date)
    except ValueError:
        return None
    return parsed if parsed.isoformat() == raw_date else None


def _as_finite_float(value: object) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    val = float(value)
    return val if math.isfinite(val) else None


def _non_empty_str(value: object) -> Optional[str]:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned if cleaned else None


def _validate_positive_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer (got {value!r}).")
    return value


def _validate_baseline_params(
    expected_metric: object,
    expected_device_id: object,
    expected_wear_site: object,
    min_wear_coverage: object,
    min_baseline_nights: object,
    recent_days: object,
    min_recent_nights: object,
    strict_conflicts: object,
) -> Tuple[str, Optional[str], Optional[str], float, int, int, int, bool]:
    metric_clean = _non_empty_str(expected_metric)
    if metric_clean is None:
        raise ValueError(f"expected_metric must be a non-empty string (got {expected_metric!r}).")

    device_clean: Optional[str] = None
    if expected_device_id is not None:
        device_clean = _non_empty_str(expected_device_id)
        if device_clean is None:
            raise ValueError(f"expected_device_id must be None or a non-empty string (got {expected_device_id!r}).")

    site_clean: Optional[str] = None
    if expected_wear_site is not None:
        site_clean = _non_empty_str(expected_wear_site)
        if site_clean is None:
            raise ValueError(f"expected_wear_site must be None or a non-empty string (got {expected_wear_site!r}).")

    cov_val = _as_finite_float(min_wear_coverage)
    if cov_val is None or not (0.0 < cov_val <= 1.0):
        raise ValueError(f"min_wear_coverage must be a finite number in (0.0, 1.0] (got {min_wear_coverage!r}).")

    base_n = _validate_positive_int("min_baseline_nights", min_baseline_nights)
    rec_d = _validate_positive_int("recent_days", recent_days)
    rec_n = _validate_positive_int("min_recent_nights", min_recent_nights)
    if rec_n > rec_d:
        raise ValueError(f"min_recent_nights ({rec_n}) cannot exceed recent_days ({rec_d}).")

    if not isinstance(strict_conflicts, bool):
        raise ValueError(f"strict_conflicts must be a bool (got {strict_conflicts!r}).")

    return metric_clean, device_clean, site_clean, cov_val, base_n, rec_d, rec_n, strict_conflicts


def summarize_sleeping_rhr_baseline(
    records: List[Dict],
    expected_metric: str = "overnight_avg_bpm",
    expected_device_id: Optional[str] = None,
    expected_wear_site: Optional[str] = None,
    min_wear_coverage: float = 0.80,
    min_baseline_nights: int = 14,
    recent_days: int = 7,
    min_recent_nights: int = 5,
    strict_conflicts: bool = False,
) -> Dict:
    """
    Compute a calendar-sorted, deduplicated, single-source Sleeping RHR baseline.

    Guarantees:
    - Strict parameter validation (rejects bool, non-int window sizes, NaN/inf, out-of-range thresholds).
    - Strict ISO YYYY-MM-DD date validation and finite numeric bounds:
      30.0 <= rhr_bpm <= 120.0 and 0.0 <= wear_coverage <= 1.0 (rejects NaN/inf/<=0/>1).
    - Strict source isolation by (device_id, wear_site, metric): raises ValueError if
      multiple (device_id, wear_site) groups are mixed without an explicit filter.
    - Order-invariant per-date grouping for exact duplicate deduplication and conflict
      exclusion into conflicting_dates (or ValueError when strict_conflicts=True).
    - Calendar-defined recent window ([latest_date - (recent_days - 1), latest_date]) with
      >= min_recent_nights unique valid dates, strictly separated from >= min_baseline_nights
      earlier unique valid baseline dates (date < recent_start).
    - Unrounded median/MAD/delta/z computation with ZERO_MAD_BASELINE guard when raw MAD == 0.
    """
    (
        metric_target,
        device_target,
        site_target,
        min_cov,
        min_base_n,
        rec_days,
        min_rec_n,
        strict_flag,
    ) = _validate_baseline_params(
        expected_metric=expected_metric,
        expected_device_id=expected_device_id,
        expected_wear_site=expected_wear_site,
        min_wear_coverage=min_wear_coverage,
        min_baseline_nights=min_baseline_nights,
        recent_days=recent_days,
        min_recent_nights=min_recent_nights,
        strict_conflicts=strict_conflicts,
    )

    skipped_invalid_metadata = 0
    skipped_wrong_metric = 0
    skipped_other_source = 0
    skipped_invalid_date = 0
    skipped_invalid_rhr = 0
    skipped_invalid_coverage = 0
    skipped_low_coverage = 0
    deduplicated_exact_repeats = 0

    observed_sources: Set[Tuple[str, str]] = set()
    obs_by_date: Dict[date, List[Tuple[float, float]]] = {}

    for row in records:
        metric = _non_empty_str(row.get("metric"))
        device_id = _non_empty_str(row.get("device_id"))
        wear_site = _non_empty_str(row.get("wear_site"))
        if metric is None or device_id is None or wear_site is None:
            skipped_invalid_metadata += 1
            continue
        if metric != metric_target:
            skipped_wrong_metric += 1
            continue
        if device_target is not None and device_id != device_target:
            skipped_other_source += 1
            continue
        if site_target is not None and wear_site != site_target:
            skipped_other_source += 1
            continue

        observed_sources.add((device_id, wear_site))
        if len(observed_sources) > 1:
            raise ValueError(
                f"Mixed (device_id, wear_site) sources detected for metric '{metric_target}': "
                f"{sorted(observed_sources)}. Evaluate each group separately via summarize_by_source_group()."
            )

        obs_date = _parse_iso_date(row.get("date"))
        if obs_date is None:
            skipped_invalid_date += 1
            continue

        rhr = _as_finite_float(row.get("rhr_bpm"))
        if rhr is None or not (30.0 <= rhr <= 120.0):
            skipped_invalid_rhr += 1
            continue

        cov = _as_finite_float(row.get("wear_coverage"))
        if cov is None or not (0.0 <= cov <= 1.0):
            skipped_invalid_coverage += 1
            continue
        if cov < min_cov:
            skipped_low_coverage += 1
            continue

        obs_by_date.setdefault(obs_date, []).append((rhr, cov))

    source_label = sorted(observed_sources)[0] if len(observed_sources) == 1 else (
        device_target,
        site_target,
    )

    by_date: Dict[date, Tuple[float, float]] = {}
    conflict_dates: Set[date] = set()
    for obs_date, entries in sorted(obs_by_date.items()):
        unique_entries = set(entries)
        if len(unique_entries) == 1:
            by_date[obs_date] = entries[0]
            deduplicated_exact_repeats += len(entries) - 1
        else:
            conflict_dates.add(obs_date)
            if strict_flag:
                raise ValueError(
                    f"Conflicting observations on {obs_date.isoformat()} for "
                    f"({source_label[0]}, {source_label[1]}, {metric_target})."
                )

    ordered = sorted(by_date.items(), key=lambda item: item[0])

    result: Dict = {
        "device_id": source_label[0],
        "wear_site": source_label[1],
        "metric": metric_target,
        "valid_unique_nights": len(ordered),
        "deduplicated_exact_repeats": deduplicated_exact_repeats,
        "conflicting_dates": [d.isoformat() for d in sorted(conflict_dates)],
        "skipped_invalid_metadata": skipped_invalid_metadata,
        "skipped_wrong_metric": skipped_wrong_metric,
        "skipped_other_source": skipped_other_source,
        "skipped_invalid_date": skipped_invalid_date,
        "skipped_invalid_rhr": skipped_invalid_rhr,
        "skipped_invalid_coverage": skipped_invalid_coverage,
        "skipped_low_coverage": skipped_low_coverage,
    }

    if not ordered:
        result["status"] = "INSUFFICIENT_COVERAGE"
        result["note"] = (
            f"Need >= {min_base_n} prior baseline nights and >= {min_rec_n} "
            f"recent nights in trailing {rec_days} calendar days; observed 0 valid nights."
        )
        return result

    latest_date = ordered[-1][0]
    recent_start = latest_date - timedelta(days=rec_days - 1)
    prior_vals = [val for d, (val, _) in ordered if d < recent_start]
    recent_vals = [val for d, (val, _) in ordered if recent_start <= d <= latest_date]

    result["prior_nights"] = len(prior_vals)
    result["recent_nights"] = len(recent_vals)
    result["recent_window"] = f"{recent_start.isoformat()}..{latest_date.isoformat()}"

    if len(prior_vals) < min_base_n or len(recent_vals) < min_rec_n:
        result["status"] = "INSUFFICIENT_COVERAGE"
        result["note"] = (
            f"Need >= {min_base_n} prior nights before {recent_start.isoformat()} "
            f"(got {len(prior_vals)}) and >= {min_rec_n} nights in trailing "
            f"{rec_days} calendar days (got {len(recent_vals)})."
        )
        return result

    raw_base_med = median(prior_vals)
    raw_mad = median([abs(v - raw_base_med) for v in prior_vals])
    raw_recent_med = median(recent_vals)
    raw_delta = raw_recent_med - raw_base_med

    result.update({
        "baseline_median_bpm": round(raw_base_med, 2),
        "baseline_mad_bpm": round(raw_mad, 2),
        "recent_median_bpm": round(raw_recent_med, 2),
        "delta_bpm": round(raw_delta, 2),
    })

    if raw_mad == 0.0:
        result["status"] = "ZERO_MAD_BASELINE"
        result["robust_z_shift"] = None
        result["direction"] = (
            "elevated" if raw_delta > 0 else ("lowered" if raw_delta < 0 else "unchanged")
        )
        return result

    robust_sd = 1.4826 * raw_mad
    raw_robust_z = raw_delta / robust_sd
    result["robust_z_shift"] = round(raw_robust_z, 2)
    if raw_delta >= 2.0 and raw_robust_z >= 1.5:
        result["status"] = "RECENT_ELEVATION_CHECK_CONTEXT"
    elif raw_delta <= -2.0 and raw_robust_z <= -1.5:
        result["status"] = "RECENT_DOWNWARD_SHIFT"
    else:
        result["status"] = "WITHIN_NORMAL_BAND"
    return result


def summarize_by_source_group(
    records: List[Dict],
    expected_metric: str = "overnight_avg_bpm",
    min_wear_coverage: float = 0.80,
    min_baseline_nights: int = 14,
    recent_days: int = 7,
    min_recent_nights: int = 5,
    strict_conflicts: bool = False,
) -> Dict[Tuple[str, str, str], Dict]:
    """Split records strictly by (device_id, wear_site, metric) and evaluate each group independently."""
    metric_target, _, _, min_cov, min_base_n, rec_days, min_rec_n, strict_flag = _validate_baseline_params(
        expected_metric=expected_metric,
        expected_device_id=None,
        expected_wear_site=None,
        min_wear_coverage=min_wear_coverage,
        min_baseline_nights=min_baseline_nights,
        recent_days=recent_days,
        min_recent_nights=min_recent_nights,
        strict_conflicts=strict_conflicts,
    )

    groups: Dict[Tuple[str, str, str], List[Dict]] = {}
    for row in records:
        metric = _non_empty_str(row.get("metric"))
        device_id = _non_empty_str(row.get("device_id"))
        wear_site = _non_empty_str(row.get("wear_site"))
        if metric == metric_target and device_id is not None and wear_site is not None:
            groups.setdefault((device_id, wear_site, metric), []).append(row)

    return {
        key: summarize_sleeping_rhr_baseline(
            group_rows,
            expected_metric=key[2],
            expected_device_id=key[0],
            expected_wear_site=key[1],
            min_wear_coverage=min_cov,
            min_baseline_nights=min_base_n,
            recent_days=rec_days,
            min_recent_nights=min_rec_n,
            strict_conflicts=strict_flag,
        )
        for key, group_rows in sorted(groups.items())
    }


# --- Synthetic Example Data (illustrative only; NOT measured clinical or user logs) ---
SYNTHETIC_LOG = [
    # 14 comparable prior baseline nights + 2 missing/zero-corrupted + 1 partial night + 1 awake pulse
    {"date": "2026-11-10", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 54.0, "wear_coverage": 0.95},
    {"date": "2026-11-11", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 53.0, "wear_coverage": 0.96},
    {"date": "2026-11-12", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": None, "wear_coverage": 0.0},
    {"date": "2026-11-13", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 55.0, "wear_coverage": 0.92},
    {"date": "2026-11-14", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 54.0, "wear_coverage": 0.94},
    {"date": "2026-11-15", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 52.0, "wear_coverage": 0.97},
    {"date": "2026-11-16", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 53.0, "wear_coverage": 0.91},
    {"date": "2026-11-17", "device_id": "ring_demo", "wear_site": "finger", "metric": "awake_morning_bpm", "rhr_bpm": 62.0, "wear_coverage": 1.00},
    {"date": "2026-11-18", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 54.0, "wear_coverage": 0.95},
    {"date": "2026-11-19", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 55.0, "wear_coverage": 0.93},
    {"date": "2026-11-20", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 53.0, "wear_coverage": 0.94},
    {"date": "2026-11-21", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 54.0, "wear_coverage": 0.45},
    {"date": "2026-11-22", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 52.0, "wear_coverage": 0.96},
    {"date": "2026-11-23", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 53.0, "wear_coverage": 0.95},
    {"date": "2026-11-24", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 54.0, "wear_coverage": 0.94},
    {"date": "2026-11-25", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 0.0, "wear_coverage": 0.0},
    {"date": "2026-11-26", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 55.0, "wear_coverage": 0.93},
    {"date": "2026-11-27", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 53.0, "wear_coverage": 0.96},
    # 7 recent calendar nights (synthetic elevated block for demonstration)
    {"date": "2026-11-28", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 56.0, "wear_coverage": 0.94},
    {"date": "2026-11-29", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 57.0, "wear_coverage": 0.95},
    {"date": "2026-11-30", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 56.0, "wear_coverage": 0.92},
    {"date": "2026-12-01", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 58.0, "wear_coverage": 0.91},
    {"date": "2026-12-02", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 57.0, "wear_coverage": 0.94},
    {"date": "2026-12-03", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 56.0, "wear_coverage": 0.93},
    {"date": "2026-12-04", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 57.0, "wear_coverage": 0.95},
]

if __name__ == "__main__":
    # 1. Verify exact Decimal half-up AHA %HRmax and ACSM Table 5 Karvonen %HRR across ages 18-95
    for age_yr in range(18, 96):
        est_max_yr = 220 - age_yr
        hrr_yr = est_max_yr - 60
        z_yr = compute_hr_zones(age=age_yr, resting_hr_bpm=60.0)
        assert z_yr["aha_est_max"] == (est_max_yr, est_max_yr)
        assert z_yr["aha_moderate_50_70_hrmax"] == (
            (est_max_yr * 50 + 50) // 100,
            (est_max_yr * 70 + 50) // 100,
        )
        assert z_yr["aha_vigorous_70_85_hrmax"] == (
            (est_max_yr * 70 + 50) // 100,
            (est_max_yr * 85 + 50) // 100,
        )
        assert z_yr["acsm_karvonen_moderate_40_59_hrr"] == (
            60 + (hrr_yr * 40 + 50) // 100,
            60 + (hrr_yr * 59 + 50) // 100,
        )
        assert z_yr["acsm_karvonen_vigorous_60_89_hrr"] == (
            60 + (hrr_yr * 60 + 50) // 100,
            60 + (hrr_yr * 89 + 50) // 100,
        )

    z30 = compute_hr_zones(age=30)
    z40 = compute_hr_zones(age=40, resting_hr_bpm=60.0)
    z45 = compute_hr_zones(age=45)
    z50 = compute_hr_zones(age=50)
    z55 = compute_hr_zones(age=55)
    assert z30["aha_vigorous_70_85_hrmax"] == (133, 162)
    assert z40["aha_est_max"] == (180, 180)
    assert z40["aha_moderate_50_70_hrmax"] == (90, 126)
    assert z40["aha_vigorous_70_85_hrmax"] == (126, 153)
    assert z40["acsm_karvonen_moderate_40_59_hrr"] == (108, 131)
    assert z40["acsm_karvonen_vigorous_60_89_hrr"] == (132, 167)
    assert z45["aha_moderate_50_70_hrmax"] == (88, 123)  # 175 * 70% == 122.5 -> 123 (no float drift to 122)
    assert z45["aha_vigorous_70_85_hrmax"] == (123, 149)
    assert z50["aha_vigorous_70_85_hrmax"] == (119, 145)
    assert z55["aha_moderate_50_70_hrmax"] == (83, 116)  # 165 * 70% == 115.5 -> 116 (no float drift to 115)
    assert z55["aha_vigorous_70_85_hrmax"] == (116, 140)

    # 2. Verify main synthetic baseline summary AND exact order invariance (reversed input)
    summary = summarize_sleeping_rhr_baseline(SYNTHETIC_LOG)
    rev_summary = summarize_sleeping_rhr_baseline(list(reversed(SYNTHETIC_LOG)))
    assert summary == rev_summary
    assert summary["valid_unique_nights"] == 21
    assert summary["prior_nights"] == 14
    assert summary["recent_nights"] == 7
    assert summary["skipped_invalid_rhr"] == 2
    assert summary["skipped_low_coverage"] == 1
    assert summary["skipped_wrong_metric"] == 1
    assert summary["baseline_median_bpm"] == 53.5
    assert summary["baseline_mad_bpm"] == 0.5
    assert summary["recent_median_bpm"] == 57.0
    assert summary["delta_bpm"] == 3.5
    assert summary["robust_z_shift"] == 4.72
    assert summary["status"] == "RECENT_ELEVATION_CHECK_CONTEXT"

    # 3. Counterexample: 21 exact replays of the same date -> deduplicated to 1 night
    replayed_same_day = [SYNTHETIC_LOG[0]] * 21
    replay_res = summarize_sleeping_rhr_baseline(replayed_same_day)
    assert replay_res["valid_unique_nights"] == 1
    assert replay_res["deduplicated_exact_repeats"] == 20
    assert replay_res["status"] == "INSUFFICIENT_COVERAGE"

    # 4. Counterexample: conflicting same-day observations -> order-invariant exclusion & repeat counts
    conflict_log = list(SYNTHETIC_LOG) + [
        {"date": "2026-12-01", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 61.0, "wear_coverage": 0.91}
    ]
    conflict_res = summarize_sleeping_rhr_baseline(conflict_log)
    assert conflict_res["conflicting_dates"] == ["2026-12-01"]
    assert conflict_res["valid_unique_nights"] == 20
    try:
        summarize_sleeping_rhr_baseline(conflict_log, strict_conflicts=True)
        raise AssertionError("Expected ValueError on strict same-day conflict")
    except ValueError:
        pass

    # Verify [53, 53, 56] vs [56, 53, 53] vs [53, 56, 53] produce identical counts regardless of order
    r53 = {"date": "2026-11-10", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 53.0, "wear_coverage": 0.95}
    r56 = {"date": "2026-11-10", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 56.0, "wear_coverage": 0.95}
    c_fwd = summarize_sleeping_rhr_baseline([r53, r53, r56])
    c_mid = summarize_sleeping_rhr_baseline([r53, r56, r53])
    c_rev = summarize_sleeping_rhr_baseline([r56, r53, r53])
    assert c_fwd == c_mid == c_rev
    assert c_fwd["deduplicated_exact_repeats"] == 0
    assert c_fwd["conflicting_dates"] == ["2026-11-10"]
    assert c_fwd["valid_unique_nights"] == 0

    # 5. Counterexample: 14 nights from Device A + 7 nights from Device B (or different wear_site)
    mixed_device_log = [
        {"date": f"2026-11-{d:02d}", "device_id": "device_A", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 52.0, "wear_coverage": 0.95}
        for d in range(1, 15)
    ] + [
        {"date": f"2026-11-{d:02d}", "device_id": "device_B", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 57.0, "wear_coverage": 0.95}
        for d in range(15, 22)
    ]
    try:
        summarize_sleeping_rhr_baseline(mixed_device_log)
        raise AssertionError("Expected ValueError on mixed devices")
    except ValueError:
        pass
    grouped_devices = summarize_by_source_group(mixed_device_log)
    assert len(grouped_devices) == 2
    assert grouped_devices[("device_A", "finger", "overnight_avg_bpm")]["status"] == "INSUFFICIENT_COVERAGE"
    assert grouped_devices[("device_B", "finger", "overnight_avg_bpm")]["status"] == "INSUFFICIENT_COVERAGE"

    mixed_site_log = [
        {"date": f"2026-11-{d:02d}", "device_id": "core_1", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 52.0, "wear_coverage": 0.95}
        for d in range(1, 15)
    ] + [
        {"date": f"2026-11-{d:02d}", "device_id": "core_1", "wear_site": "wrist", "metric": "overnight_avg_bpm", "rhr_bpm": 56.0, "wear_coverage": 0.95}
        for d in range(15, 22)
    ]
    try:
        summarize_sleeping_rhr_baseline(mixed_site_log)
        raise AssertionError("Expected ValueError on mixed wear sites")
    except ValueError:
        pass

    # 6. Counterexample: NaN / inf / out-of-bounds coverage, invalid RHR, bad ISO date, empty input
    nan_cov_log = [
        {"date": f"2026-11-{d:02d}", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 53.0, "wear_coverage": float("nan")}
        for d in range(1, 22)
    ]
    nan_res = summarize_sleeping_rhr_baseline(nan_cov_log)
    assert nan_res["valid_unique_nights"] == 0
    assert nan_res["skipped_invalid_coverage"] == 21
    assert nan_res["status"] == "INSUFFICIENT_COVERAGE"

    dirty_rows = [
        {"date": "2026-02-30", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 53.0, "wear_coverage": 0.95},
        {"date": "2026-11-01", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": float("nan"), "wear_coverage": 0.95},
        {"date": "2026-11-02", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 53.0, "wear_coverage": 1.25},
        {"date": "2026-11-03", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 53.0, "wear_coverage": float("inf")},
    ]
    dirty_res = summarize_sleeping_rhr_baseline(dirty_rows)
    assert dirty_res["valid_unique_nights"] == 0
    assert dirty_res["skipped_invalid_date"] == 1
    assert dirty_res["skipped_invalid_rhr"] == 1
    assert dirty_res["skipped_invalid_coverage"] == 2
    assert summarize_sleeping_rhr_baseline([])["status"] == "INSUFFICIENT_COVERAGE"

    # 7. Counterexample: 14 total valid nights (< 14 prior + 5 recent) -> INSUFFICIENT_COVERAGE
    fourteen_only = [
        {"date": f"2026-11-{d:02d}", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 53.0, "wear_coverage": 0.95}
        for d in range(1, 15)
    ]
    fourteen_res = summarize_sleeping_rhr_baseline(fourteen_only)
    assert fourteen_res["valid_unique_nights"] == 14
    assert fourteen_res["prior_nights"] == 7
    assert fourteen_res["recent_nights"] == 7
    assert fourteen_res["status"] == "INSUFFICIENT_COVERAGE"

    # 8. Counterexample: zero-MAD baselines (integer flat, fractional 53.125->56.125, and outlier-containing MAD == 0)
    flat_log = [
        {"date": f"2026-11-{d:02d}", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 52.0, "wear_coverage": 0.95}
        for d in range(1, 15)
    ] + [
        {"date": f"2026-11-{d:02d}", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 55.0, "wear_coverage": 0.95}
        for d in range(15, 22)
    ]
    flat_res = summarize_sleeping_rhr_baseline(flat_log)
    assert flat_res["status"] == "ZERO_MAD_BASELINE"
    assert flat_res["baseline_mad_bpm"] == 0.0
    assert flat_res["robust_z_shift"] is None
    assert flat_res["direction"] == "elevated"

    frac_flat_log = [
        {"date": f"2026-11-{d:02d}", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 53.125, "wear_coverage": 0.95}
        for d in range(1, 15)
    ] + [
        {"date": f"2026-11-{d:02d}", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 56.125, "wear_coverage": 0.95}
        for d in range(15, 22)
    ]
    frac_flat_res = summarize_sleeping_rhr_baseline(frac_flat_log)
    assert frac_flat_res["status"] == "ZERO_MAD_BASELINE"
    assert frac_flat_res["baseline_mad_bpm"] == 0.0
    assert frac_flat_res["robust_z_shift"] is None
    assert frac_flat_res["direction"] == "elevated"
    assert frac_flat_res["delta_bpm"] == 3.0

    outlier_zero_mad_log = [
        {"date": f"2026-11-{d:02d}", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 60.0 if d <= 2 else 53.0, "wear_coverage": 0.95}
        for d in range(1, 15)
    ] + [
        {"date": f"2026-11-{d:02d}", "device_id": "ring_demo", "wear_site": "finger", "metric": "overnight_avg_bpm", "rhr_bpm": 50.0, "wear_coverage": 0.95}
        for d in range(15, 22)
    ]
    outlier_zero_mad_res = summarize_sleeping_rhr_baseline(outlier_zero_mad_log)
    assert outlier_zero_mad_res["status"] == "ZERO_MAD_BASELINE"
    assert outlier_zero_mad_res["baseline_mad_bpm"] == 0.0
    assert outlier_zero_mad_res["robust_z_shift"] is None
    assert outlier_zero_mad_res["direction"] == "lowered"

    # 9. Counterexample: invalid configurable parameters (NaN, inf, bool, non-int, out-of-range)
    invalid_param_cases = [
        {"min_baseline_nights": float("nan")},
        {"min_baseline_nights": float("inf")},
        {"min_baseline_nights": True},
        {"min_baseline_nights": 14.0},
        {"min_baseline_nights": 0},
        {"recent_days": False},
        {"recent_days": 0},
        {"min_recent_nights": float("nan")},
        {"min_recent_nights": True},
        {"recent_days": 7, "min_recent_nights": 8},
        {"min_wear_coverage": float("nan")},
        {"min_wear_coverage": float("inf")},
        {"min_wear_coverage": True},
        {"min_wear_coverage": 0.0},
        {"min_wear_coverage": 1.05},
        {"strict_conflicts": 1},
    ]
    for bad_kwargs in invalid_param_cases:
        try:
            summarize_sleeping_rhr_baseline(SYNTHETIC_LOG, **bad_kwargs)
            raise AssertionError(f"Expected ValueError for invalid params: {bad_kwargs}")
        except ValueError:
            pass

    print("Zones (Age 40, Awake RHR 60 bpm):", z40)
    print("Synthetic Sleeping RHR Summary:", summary)
    print("Zero-MAD Guard Check (53.125 -> 56.125):", frac_flat_res)
    print("Fourteen-Night Insufficient-Coverage Check:", fourteen_res)
    print("NaN-Coverage Guard Check:", nan_res)
    print("ALL ASSERTIONS PASSED")
```

### Verified Expected Output (Synthetic Data)

```text
Zones (Age 40, Awake RHR 60 bpm): {'aha_est_max': (180, 180), 'aha_moderate_50_70_hrmax': (90, 126), 'aha_vigorous_70_85_hrmax': (126, 153), 'acsm_karvonen_moderate_40_59_hrr': (108, 131), 'acsm_karvonen_vigorous_60_89_hrr': (132, 167)}
Synthetic Sleeping RHR Summary: {'device_id': 'ring_demo', 'wear_site': 'finger', 'metric': 'overnight_avg_bpm', 'valid_unique_nights': 21, 'deduplicated_exact_repeats': 0, 'conflicting_dates': [], 'skipped_invalid_metadata': 0, 'skipped_wrong_metric': 1, 'skipped_other_source': 0, 'skipped_invalid_date': 0, 'skipped_invalid_rhr': 2, 'skipped_invalid_coverage': 0, 'skipped_low_coverage': 1, 'prior_nights': 14, 'recent_nights': 7, 'recent_window': '2026-11-28..2026-12-04', 'baseline_median_bpm': 53.5, 'baseline_mad_bpm': 0.5, 'recent_median_bpm': 57.0, 'delta_bpm': 3.5, 'robust_z_shift': 4.72, 'status': 'RECENT_ELEVATION_CHECK_CONTEXT'}
Zero-MAD Guard Check (53.125 -> 56.125): {'device_id': 'ring_demo', 'wear_site': 'finger', 'metric': 'overnight_avg_bpm', 'valid_unique_nights': 21, 'deduplicated_exact_repeats': 0, 'conflicting_dates': [], 'skipped_invalid_metadata': 0, 'skipped_wrong_metric': 0, 'skipped_other_source': 0, 'skipped_invalid_date': 0, 'skipped_invalid_rhr': 0, 'skipped_invalid_coverage': 0, 'skipped_low_coverage': 0, 'prior_nights': 14, 'recent_nights': 7, 'recent_window': '2026-11-15..2026-11-21', 'baseline_median_bpm': 53.12, 'baseline_mad_bpm': 0.0, 'recent_median_bpm': 56.12, 'delta_bpm': 3.0, 'status': 'ZERO_MAD_BASELINE', 'robust_z_shift': None, 'direction': 'elevated'}
Fourteen-Night Insufficient-Coverage Check: {'device_id': 'ring_demo', 'wear_site': 'finger', 'metric': 'overnight_avg_bpm', 'valid_unique_nights': 14, 'deduplicated_exact_repeats': 0, 'conflicting_dates': [], 'skipped_invalid_metadata': 0, 'skipped_wrong_metric': 0, 'skipped_other_source': 0, 'skipped_invalid_date': 0, 'skipped_invalid_rhr': 0, 'skipped_invalid_coverage': 0, 'skipped_low_coverage': 0, 'prior_nights': 7, 'recent_nights': 7, 'recent_window': '2026-11-08..2026-11-14', 'status': 'INSUFFICIENT_COVERAGE', 'note': 'Need >= 14 prior nights before 2026-11-08 (got 7) and >= 5 nights in trailing 7 calendar days (got 7).'}
NaN-Coverage Guard Check: {'device_id': 'ring_demo', 'wear_site': 'finger', 'metric': 'overnight_avg_bpm', 'valid_unique_nights': 0, 'deduplicated_exact_repeats': 0, 'conflicting_dates': [], 'skipped_invalid_metadata': 0, 'skipped_wrong_metric': 0, 'skipped_other_source': 0, 'skipped_invalid_date': 0, 'skipped_invalid_rhr': 0, 'skipped_invalid_coverage': 21, 'skipped_low_coverage': 0, 'status': 'INSUFFICIENT_COVERAGE', 'note': 'Need >= 14 prior baseline nights and >= 5 recent nights in trailing 7 calendar days; observed 0 valid nights.'}
ALL ASSERTIONS PASSED
```

---

## 5. Practical Context Checklist When Sleeping RHR Shifts

When your rolling script flags `RECENT_ELEVATION_CHECK_CONTEXT` across multiple comparable nights (rather than a single noisy reading), inspect four non-medical context factors before altering a multi-week aerobic block:

1. **Acute lifestyle stressors:** Recent viral illness, poor sleep duration, travel across time zones, alcohol intake, or unusually late heavy meals.
2. **Training load jumps:** Sudden spikes in weekly running volume, new high-intensity interval blocks, or hot/humid outdoor training sessions.
3. **Measurement continuity:** Confirm that neither hardware model, firmware update, strap tightness, nor metric label (`overnight_avg_bpm` vs. `overnight_min_bpm`) changed mid-window.
4. **Escalation boundary:** If a sustained resting heart-rate elevation persists alongside dizziness, shortness of breath, chest discomfort, or feeling unwell, share the complete log and symptoms with a qualified healthcare professional rather than self-diagnosing from a wearable script.

---

**Consumer Wellness Disclaimer:** VO₂ max estimates, heart-rate zone formulas, Sleeping RHR baselines, and companion-app BioAge or Recovery summaries are consumer wellness and educational engineering references—not medical devices, clinical CPET substitutes, or diagnostic tools. Consult a qualified clinician before beginning vigorous exercise if you have cardiovascular risk factors, or if you observe persistent unexplained heart-rate changes or symptoms.

**Editorial & Disclosure Note:** This reference document was authored within an Alloop-affiliated wearable-research and educational content initiative. Published reference tables, platform policies, and hardware availability notes reflect documentation verified as of December 2026; pre-release hardware timelines (including Alloop Trio's estimated Jan 2027 shipping window) remain subject to live official checkout terms and final production specifications.
