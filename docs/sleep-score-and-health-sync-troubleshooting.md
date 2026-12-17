# Sleep Score Discrepancies and Apple Health / Health Connect Sync Troubleshooting Reference (2026)

**TL;DR.** Two consumer wearables rarely output identical sleep scores because platforms separate different score formulas (for example, Apple Sleep Score on watchOS 26+ weights **Sleep duration [50 pts]**, **Bedtime consistency [30 pts]**, and **Interruptions [20 pts]** without HRV, while third-party apps apply proprietary weights), use different optical PPG sites (wrist vs. finger), and set different bedtime boundaries. Never infer HRV math from the phone OS alone—Apple HealthKit adds `HKQuantityTypeIdentifier.heartRateVariabilityRMSSD` in iOS/watchOS 27.0 alongside `heartRateVariabilitySDNN`, and Android Health Connect's `HeartRateVariabilityRmssdRecord` exists only when an upstream source writes it. Separately, when sleep or recovery data is missing inside a cross-platform companion app connected to Apple Health or Health Connect, audit four checkpoints in order: upstream vendor writes, per-metric Read grants (plus Android historical/background permissions), staged initial backfill, and overnight wear/schema hygiene.

---

## 1. Why Consumer Sleep Scores Disagree Across Ecosystems

Laboratory polysomnography (PSG) scores 30-second epochs using EEG, EOG, and EMG under American Academy of Sleep Medicine (AASM) rules. Consumer wearables estimate sleep indirectly from accelerometry, optical PPG inter-beat intervals, and peripheral temperature. In a peer-reviewed laboratory validation comparing 11 consumer sleep-tracking devices against PSG (Lee, Cho et al., `PMID: 37917155`, enrolling 75 participants with self-reported sleep discomfort), **across the 11 trackers, agreement with polysomnography varied by device and sleep stage**—with the additional caveat that single-night laboratory testing in adults reporting sleep discomfort does not capture every free-living night or clinical sleep disorder. For everyday self-tracking, treat consumer stage splits (Deep vs. REM) as device-specific directional estimates rather than interchangeable PSG measurements.

### Cross-Ecosystem Metric & Formula Comparison

| Dimension | Apple Health / Apple Watch (model & OS dependent) | Android Health Connect / Third-Party Recovery Wearables | Why Scores Diverge |
|---|---|---|---|
| **Sleep record schema** | `HKCategoryValueSleepAnalysis` (`inBed`, `asleepCore`, `asleepDeep`, `asleepREM`, `awake`) | `SleepSessionRecord` with stage segments (`STAGE_TYPE_AWAKE`, `LIGHT`, `DEEP`, `REM`, `OUT_OF_BED`) | Different bedtime start/end cutoffs change latency and computed sleep efficiency. |
| **Native vs. composite score formulas** | Supported watchOS (26+) computes **Apple Sleep Score** from **Sleep duration (50 pts)**, **Bedtime consistency (30 pts)**, and **Interruptions (20 pts)** — **no HRV**; newer models (e.g., Series 12 / Ultra 4) also provide a separate **0–10 Readiness** score. | Third-party wearables and companion apps compute proprietary 0–100 Sleep and Readiness grades combining duration, efficiency, interruptions, stages, or autonomic signals depending on platform documentation. | Comparing Apple's 50/30/20 Sleep Score against a third-party composite score compares different definitions and inputs—not two readings of the same formula. |
| **HRV quantity / record types** | Stores `HKQuantityTypeIdentifier.heartRateVariabilitySDNN` and, as of **iOS/watchOS 27.0**, also provides `HKQuantityTypeIdentifier.heartRateVariabilityRMSSD` (API availability does not guarantee every device or archive logs RMSSD). | Exposes `HeartRateVariabilityRmssdRecord` (ms), which is only populated if the upstream wearable companion app actually writes overnight HRV to Health Connect. | Both SDNN and RMSSD use `ms` units yet are mathematically distinct estimators; never infer HRV algorithm from iOS vs. Android alone—always check exact record type and source device. |
| **Sampling cadence & coverage** | Varies by device model, OS version, firmware settings, and background recording modes rather than one fixed frequency across all Apple hardware. | Varies by vendor hardware and firmware (fixed-interval blocks, continuous overnight sampling, or periodic snapshots). | Sparse samples exhibit wider night-to-night scatter than dense overnight medians; verify sample count and coverage window before comparing trends. |
| **Optical site mechanics** | Dorsal wrist PPG (sensitive to loose bands and side-sleeping wrist flexion) | Palmar finger PPG (rings) or snug screenless bands; modular systems like Alloop Trio switch sensor site between ring and wristband across day/night | Different motion-artifact profiles change micro-arousal and wake-bout counts. |

For detailed explanations of score weighting and efficiency math, refer to:
- [Sleep score components and weighting methodology](https://alloop.ai/blog/sleep-score)
- [Sleep efficiency formula and interpretation boundaries](https://alloop.ai/blog/what-is-sleep-efficiency)

### Practical Reconciliation Rules for Multi-Device Users

1. **Separate score formulas before comparing numbers:** Confirm whether you are looking at Apple's 50/30/20 Sleep Score, a model-specific Readiness rating, raw sleep intervals, or a third-party composite score.
2. **Compare timestamps first:** Inspect raw `sleep_start` and `sleep_end` before debating an efficiency or headline score difference.
3. **Anchor on Total Sleep Time (TST) and lowest overnight RHR:** Treat stage percentages (Deep vs. REM) as directional estimates rather than PSG ground truth.
4. **Normalize HRV by exact record type, source device, and window:** Compare each source only against **its own 14-day or 30-day rolling baseline**, never mixing SDNN and RMSSD or different sampling windows.
5. **Assign one primary overnight source:** In Apple Health (`Sleep -> Data Sources & Access`), place your primary overnight wearable at the top of the priority list to prevent fragmented overlapping intervals.

---

## 2. Apple Health & Health Connect Sync Architecture

Cross-platform recovery apps that integrate third-party hardware (for example, the Alloop AI app connecting via Apple Health on iOS and Health Connect on Android even without brand hardware) act as **read consumers** of the OS health store—not direct Bluetooth bridges to third-party watches or rings.

```text
Third-Party Wearable
   └──(Vendor BLE Sync)──▶ Vendor App
                              └──(OS Write Grant)──▶ Apple Health / Health Connect
                                                        └──(OS Read Grant)──▶ Recovery / Dashboard App
```

### Key Platform Behavior Notes

- **iOS HealthKit Read-denial privacy model:** Apple HealthKit does not tell client apps whether Read permission was denied. When Read access for a type is denied, the app cannot read samples written by **other apps** (though it can still read samples it successfully wrote itself). Consequently, when querying other-source records, an empty result cannot distinguish ungranted Read access from zero upstream samples.
- **Android Health Connect history & background permissions (OS layer):** By default, cross-app historical reads are bounded relative to **the date the downstream app was first granted permission** (allowing reads up to 30 days prior to first grant). Reading older history requires `READ_HEALTH_DATA_HISTORY`, and reading outside the foreground requires `READ_HEALTH_DATA_IN_BACKGROUND`.
- **Staged initial backfill (App scheduling layer):** Distinct from OS permission boundaries, client apps stage imports to avoid blocking mobile UIs. Under `Profile -> Devices & Data Sources -> Apps & services` in apps like Alloop, initial sync prioritizes the **most recent 3 months first** (typically **2–5 minutes**; larger archives can take longer), while older permitted records continue syncing in the background.
- **OS power states:** During initial setup, temporarily avoid iOS **Low Power Mode** or Android **Battery Saver** deferrals; do not leave device-wide power management disabled permanently—verify background-read permissions first.

Official onboarding and sync reference: [App Support & Sync FAQ](https://alloop.ai/support/app).

---

## 3. Five-Step Sync Troubleshooting Matrix

Run these checks top-to-bottom whenever Sleep, HRV, Recovery, Activity, or BioAge tiles show missing intervals.

| Check | Scope | iOS (Apple Health) Verification | Android (Health Connect) Verification | Resolution |
|---|---|---|---|---|
| **C1** | Upstream write presence | Health → Browse → metric → **Show All Data** (verify exact date) | Settings → Privacy → **Health Connect** → Data and access → Browse metric (verify exact date) | If empty here, verify the upstream wearable vendor app's export settings and confirm the device was worn. |
| **C2** | Per-metric Read grant (+ Android history/bg) | Health → Profile → Privacy → **Apps** → select app → inspect needed Read toggles selectively | Health Connect → **App permissions** → select app → verify per-category Read toggles plus `READ_HEALTH_DATA_HISTORY` and `READ_HEALTH_DATA_IN_BACKGROUND` where needed | Enable Read access for required categories (Sleep, Heart Rate, HRV, Workouts, Active Energy, Steps) without blindly granting unrelated data. |
| **C3** | In-app data-source link | Open app → `Profile -> Devices & Data Sources -> Apps & services` → Apple Health | Open app → `Profile -> Devices & Data Sources -> Apps & services` → Health Connect | Re-link the OS health store and trigger a manual foreground refresh. |
| **C4** | Staged backfill & temporary power state | Keep **Low Power Mode** off during the initial 2–5 min recent-3-month pull; allow **Background App Refresh** | Avoid Battery Saver throttling during initial backfill; confirm Health Connect background-read permission rather than permanently disabling system battery optimizations | Allow Stage 1 (recent 3 months) to finish before auditing older history (Stage 2 background sync). |
| **C5** | Record type, wear-time, & source priority | Verify sleep duration, **Data Sources & Access** priority, and exact HRV type (`SDNN` vs. iOS/watchOS 27.0+ `RMSSD`) | Verify `SleepSessionRecord` timestamps/timezone and whether `HeartRateVariabilityRmssdRecord` was written by the upstream source | Keep one primary overnight sleep source at top priority and separate HRV baselines by exact record type and source device. |

---

## 4. Local Audit Script Blueprint (Export Verification)

Use this verification script on exported JSON/CSV health dumps. Unlike naive loops that falsely report healthy status when `sleep_rows` is empty, it explicitly checks all four cases (**both empty**, **HRV-only / no sleep**, **sleep-only / no matching HRV**, and **both present**) and separates **observed absence** from **candidate root causes to verify**:

```python
from datetime import datetime, timedelta

CANDIDATE_CAUSES = (
    "check: upstream_vendor_not_written | os_read_permission_missing | device_not_worn_or_not_synced"
)

def diagnose_sync_gaps(sleep_rows, hrv_rows, min_hours=3.0):
    """
    Audit exported sleep and HRV rows without emitting a false healthy status on empty sleep data.
    Input row format:
      sleep_rows: [{"date": "2026-12-08", "start_utc": "...", "end_utc": "...", "source": "..."}]
      hrv_rows:   [{"ts_utc": "...", "record_type": "sdnn|rmssd", "value_ms": 52.0, "source": "..."}]
    """
    report = []

    hrv_types = sorted({r.get("record_type", "unknown") for r in hrv_rows})
    if len(hrv_types) > 1:
        report.append((
            "SCHEMA",
            "MIXED_HRV_RECORD_TYPES",
            f"Observed mixed HRV record types {hrv_types}; split by record_type & source before trending",
        ))

    if not sleep_rows and not hrv_rows:
        report.append(("ALL", "NO_RECORDS_OBSERVED", f"0 sleep rows, 0 HRV rows ({CANDIDATE_CAUSES})"))
        return report

    if not sleep_rows:
        report.append((
            "ALL",
            "NO_SLEEP_OBSERVED",
            f"0 sleep rows observed alongside {len(hrv_rows)} HRV row(s) {hrv_types} ({CANDIDATE_CAUSES})",
        ))
        return report

    verified_nights = 0
    for s in sleep_rows:
        t0 = datetime.fromisoformat(s["start_utc"])
        t1 = datetime.fromisoformat(s["end_utc"])
        hrs = (t1 - t0).total_seconds() / 3600.0
        matched_hrv = [
            h for h in hrv_rows
            if (t0 - timedelta(minutes=30)) <= datetime.fromisoformat(h["ts_utc"]) <= (t1 + timedelta(minutes=30))
        ]
        if hrs < min_hours:
            report.append((
                s["date"],
                "C5_SHORT_SLEEP_DURATION",
                f"{hrs:.2f}h recorded from {s.get('source', 'unknown')} (< {min_hours:.1f}h threshold)",
            ))
        elif not matched_hrv:
            report.append((
                s["date"],
                "NO_MATCHING_HRV_OBSERVED",
                f"Sleep={hrs:.2f}h ({s.get('source', 'unknown')}), 0 HRV samples in window ({CANDIDATE_CAUSES})",
            ))
        else:
            verified_nights += 1

    if not report and verified_nights > 0:
        report.append((
            "OK",
            "MATCHED_RECORDS_OBSERVED",
            f"Observed {verified_nights} night(s) with >= {min_hours:.1f}h sleep and overlapping HRV ({hrv_types})",
        ))
    return report
```

### Interpreting Diagnostic Codes
- `NO_RECORDS_OBSERVED`: Export contains zero sleep and zero HRV rows; run Checks **C1** and **C2** and confirm overnight wear before assigning a single root cause.
- `NO_SLEEP_OBSERVED`: HRV rows exist in the export, but zero sleep rows were observed; verify upstream sleep export (**C1**), Sleep Read grant (**C2**), and overnight wear (**C5**).
- `MIXED_HRV_RECORD_TYPES`: Split `sdnn` and `rmssd` (and distinct source devices) before computing rolling baselines or trend slopes.
- `NO_MATCHING_HRV_OBSERVED`: Sleep duration exists for that night, but zero HRV samples fell inside the sleep window; verify upstream HRV export, HRV Read grant, and sampling window coverage.
- `C5_SHORT_SLEEP_DURATION`: Recorded sleep block fell below threshold (e.g., mid-night removal, poor optical contact, or fragmented short naps).
- `MATCHED_RECORDS_OBSERVED`: Only emitted when at least one sleep night (`>= min_hours`) has overlapping HRV samples and no schema or coverage flags were triggered.

---

## 5. Non-Medical Boundary

Consumer wearable sleep scores, efficiency percentages, HRV trends, and aggregated Dashboard metrics (including BioAge, Sleep, Recovery, Activity, and Nutrition summaries in apps such as Alloop) are **consumer wellness summaries**, not medical scores, clinical polysomnography substitutes, or diagnostic tools. Persistent insomnia, excessive daytime sleepiness, or suspected sleep-disordered breathing should be evaluated by a qualified healthcare professional.

Before averaging daily step counts from the same export, [check weekly CSV coverage](weekly-wearable-csv-coverage.md) to distinguish a recorded zero from a missing day.
