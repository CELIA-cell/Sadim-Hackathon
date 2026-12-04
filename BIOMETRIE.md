# BioAstra biometric reference

Every five minutes, the onboard model estimates six expected biometric values for each of the five known astronauts. It uses the context available at that time, including sleep and exercise over the previous 24 hours. Each signed residual is the observed value minus the expected value. The engine reads the current biometric measurements after making its prediction.

## Rebuild or run the model

From this directory, run `python biometrics.py` with Python, NumPy, and pandas 2 or later. The script reads the source archive and writes the cleaned, joined dataset, predictions, metrics, and fitted model to `biometric_results/`. The original data stays in the archive.

To score new measurements offline with the saved model, run `python biometrics.py --score new_measurements.csv --output predictions.csv`. Supply `timestamp` (UTC), `mission_day`, `crew_id`, `lighting_mode`, and the six context columns listed in `CONTEXT` at the top of the script. Use the units from the archive. The six observed biometrics are optional. To compute alerts, supply recent observations for the same astronaut at five-minute intervals.

## Data cleaning and evaluation

The pipeline converts timestamps to UTC and checks that keys are unique before joining crew and cabin records. For historical Unix timestamps, it corrects a one-hour offset only when the mission day, rounded to the nearest five-minute interval, confirms the correction. It preserves all 444 missing heart rate variability (HRV) readings. The provenance, scenario, and cabin-event columns let contributors audit which rows were selected. Packet priorities and annotations are excluded from the biometric predictor’s inputs.

Synthetic days [0,219), [221,292), and [294,365) form the training, validation, and test sets, respectively. Two-day gaps separate the sets. The nominal reference excludes the first six hours of the transition from historical to synthetic data, individual episodes and their recovery periods, and cabin events. Model selection minimizes the mean of the target-specific absolute errors after scaling each by its training standard deviation. The fitted regression reference stays fixed during scoring so an ongoing episode cannot redefine the baseline. It accounts for adaptation through mission day and the individual astronaut’s profile.

## Interpret the baseline results

The output contains the six observed and expected values and their residuals in the original units. The baseline score combines standardized residuals smoothed over the past hour. It requires at least six observations per usable biomarker and at least four usable biomarkers. A gap in the five-minute sequence resets the window. The leading biomarker has the largest absolute smoothed, standardized residual.

The baseline uses the 99th and 99.9th percentiles of nominal validation scores as experimental Advisory and Critical thresholds. The annotations identify scenarios and recovery periods but provide no severity labels. Forecasts at 6, 12, 24, and 48 hours use the current score to estimate whether an injected scenario will be active at each horizon. The Brier score compares forecast quality against a constant prediction based on the training frequency. Lower scores are better.

The hackathon data supports evaluation of prediction error. Counting true and false alerts would require annotations. The generator uses three historical days from the same astronauts to establish their profiles, so the transfer test evaluates a different data distribution for a known crew. A 24-hour exercise total gives limited information about whether an astronaut is exercising at the time of a reading.

## Baseline results on the archive

| Measurement | Nominal simulation test MAE | Hackathon data MAE |
| --- | ---: | ---: |
| Heart rate (bpm) | 4.02 | 6.88 |
| HRV (ms) | 2.41 | 6.31 |
| Systolic blood pressure (mmHg) | 2.13 | 3.72 |
| Diastolic blood pressure (mmHg) | 1.22 | 2.10 |
| SpO₂ (percentage points) | 0.128 | 0.332 |
| Core temperature (°C) | 0.057 | 0.154 |

The personal mean, linear contextual regression, and regression with piecewise terms and time-of-day harmonics achieved normalized validation errors of 0.597, 0.402, and 0.397, respectively. The engine uses the third model. A separate comparison on the final week of official data appears under `original_last_week_mae` in `metrics.json`. A reference fitted to the first few official days predicted HRV more accurately that week. The synthetic reference had lower mean absolute error (MAE) for the other five targets.

During the final 71 simulated days, all ten fully observed episodes reached at least Advisory. The median time to the first alert was 11.2 hours, with a range of 3.1 to 19.5 hours. Alerts covered 14.1% of annotated time steps, including recovery, and 1.18% of reference time steps. An episode could therefore trigger an alert and still spend much of its duration below the alert threshold. At 48 hours, the Brier score was 0.102, compared with 0.120 for the constant-frequency forecast. This evaluation includes episodes already underway, so it does not establish how well the engine anticipates a new onset.

## Offline episode monitoring

To replay new joined observations, run this command from the `ML engine` directory.

```sh
python temporal.py --score new_measurements.csv --output decisions.csv
```

The saved model at `biometric_results/temporal_model.json` contains the Ridge regression, reference ranges by astronaut and lighting mode, triage calibration, and forecast parameters. Use the same input schema as `biometrics.py`. Supply the session history on each replay. Separate calls on independent fragments start with fresh state. The pair `crew_id` and `episode_id` identifies an episode. The latter is its opening time in Unix seconds (UTC). An incomplete history can change the reconstructed start time.

- **Readings and context.** Each row reports six expected values, six empirical central 90% intervals, signed residuals, two leading contributors, and a triage level. Each interval applies to one biomarker. Separate context fields flag short sleep, elevated CO₂, or elevated radiation relative to the personal reference, even when the biometrics match expectations under those conditions.
- **Fast and slow changes.** Two exponential moving averages with spans of 5 and 48 time steps track deviations. The two largest biometric deviations contribute to the score, and adverse context can increase it. The baseline score over the past hour provides confirmation. Each complete, sufficiently stable six-hour block can slightly adjust future predictions. The engine caps these adjustments and excludes suspect or incomplete blocks.
- **Early detection.** A regularized logistic regression trained on past simulated episodes works alongside checks for changes that persist over two hours. The engine accounts for nominal covariance when measuring joint drift. It compares recent readings with an earlier, non-overlapping window. Slow detectors that use personal ranges require historical coverage consistent with calibration. The `reference_status` field identifies an unusual distribution or insufficient history.
- **Escalation and recovery.** Critical requires three consecutive severe time steps with confirmation across sensor families. For this decision, both blood pressure readings form one family, and heart rate and HRV form another. Three steps without confirmation bring the episode back to Advisory. Six recovery steps close it. After an interruption longer than 30 minutes, escalation requires fresh evidence. Entering Critical sets a priority flag and supplies a stable `priority_event_key` for deduplicating requests during replay.
- **Onboard protocols.** Options come from the onboard catalog. Replay uses initial stock by default. Supply current quantities with `--inventory stock.json`, using a JSON object that maps resource names to quantities. Sleep and radiation options require a matching explanatory factor. An ambiguous indication goes to the commander for review. Suggestions consume no stock.
- **Risk outlook.** At each of the 6-, 12-, 24-, and 48-hour horizons, the engine estimates whether a simulated scenario will be active, including the continuation of an episode already underway. It computes these probabilities onboard using the score available at the time.

To rebuild, run `python biometrics.py` followed by `python temporal.py`. The second script reserves simulated days [221,241) for interval calibration and [243,292) for threshold selection. Selection accounts for both new alert openings and time spent in alert during nominal validation periods. The report at `biometric_results/temporal_metrics.json` compares the two monitoring methods on days [294,365). A detection counts when a new alert opens within an episode. On the unannotated official data, time spent in alert can be measured, while alert accuracy remains unknown. The detailed replay is in `temporal_replay.csv.gz`. Run `python test_temporal.py` to check that future observations cannot change past predictions, and to verify missing-data handling, inventory checks, and offline scenario injection.

## Application integration

```python
from temporal import assess

decisions = assess(joined_history, inventory=current_stock)
latest_per_astronaut = decisions.groupby("crew_id", sort=False).tail(1)
```

The engine accepts a DataFrame in any row order and returns rows sorted by astronaut and UTC timestamp. All six current biometrics are optional. An unknown astronaut, an unrecognized lighting mode, or missing context produces an `Insufficient` state. Duplicate keys and invalid inventory values raise explicit errors. Supply each astronaut’s history to reproduce the same decisions across calls.

The column `scenario_probability_48h` estimates whether an episode will be active at the 48-hour mark. The column `new_scenario_within_48h` estimates whether a new episode will begin during the next 48 hours. When `onset_forecast_method` is `base_rate`, display the simulator’s overall frequency. The available data does not support interpreting that frequency as an individual risk estimate.

Run `python test_temporal.py`, `python independent_missions.py`, and `python stress_replay.py --seed 83157 --mission-seed 20290209 --repetitions 25` to reproduce the robustness checks. The scripts verify the archived simulator’s checksum before running it in a temporary directory. The last test applies twelve scenarios to non-overlapping nominal windows, including sensor faults, drift with two missing biomarkers, and a gap in the sampling schedule. A missed deadline produces a nonzero exit code and is recorded in the JSON report.

## Mission calibration

The default model includes a synthetic reference for the five astronauts. If a mission has approved reference periods, use the joined observations from those periods to create a profile, then apply it to later measurements.

```sh
python mission_reference.py --approved-csv reference.csv --output mission_profile.json
python temporal.py --model mission_profile.json --score subsequent_measurements.csv --output decisions.csv
```

Supply at least nine days covering all six time-of-day slots and both lighting modes for each astronaut being calibrated. The model uses daily medians to correct personal offsets in four-hour slots. It reserves the final three days for calibrating intervals and rapid changes. A separate detector compares the median of the latest 15 minutes with the previous hour across multiple sensor families. The 48-hour probabilities still come from the simulator. Run `python mission_reference.py` without arguments to reproduce the official-data experiment. This experiment produces no operational profile.

## Engine performance and limitations

- **Independent mission replays.** Three missions generated with new random seeds contained 60 episodes. The engine opened a new alert during 58. For the other two, an alert was already open at onset and stayed active throughout the episode. For new alerts, the median delay was 4.89 hours and the maximum was 54.08 hours. Depending on the mission, the engine opened 0.19 to 0.23 alerts per astronaut-day under nominal conditions. All missions used the same five profiles and the original generator. The third seed was reserved for the final iteration. [Per-episode report](biometric_results/independent_missions.json)
- **Stress tests.** On a fourth, separately generated mission, twelve scenarios were applied to 25 non-overlapping nominal windows. The engine met 296 of 300 criteria. All four failures involved moderate drift. Three alerts arrived after the four-hour deadline, and the fourth injection triggered no new alert during the ten-hour observation period. All 50 acute changes, including those with both blood pressure readings missing, triggered an alert within one hour. The pass criterion for sensor artifacts was that none should cause escalation to Critical. [Stress test results](biometric_results/stress_83157.json)
- **Triage on official data.** The default engine classified 5.21% of measurements in the unannotated official archive as Critical, compared with 8.99% for the previous temporal model. The lower alert rate alone cannot establish whether those decisions were correct.
- **Personal calibration trial.** The trial used the first ten official days as a candidate reference and reserved the final seven days for testing. Heart rate MAE fell from 7.20 to 5.08 bpm, and HRV MAE fell from 7.29 to 4.69 ms. The nominal 90% intervals covered 80.6% to 87.9% of observations, depending on the target. Over that same week, time spent in Critical fell from 9.92% to 4.48%. Of 30 artificial changes superimposed on the data, 29 were evaluable because one control was already in Critical. The personal profile flagged 26 of those 29 within an hour. These results measure responses to the injections. The original historical episodes have no severity labels. [Transfer trial results](biometric_results/official_calibration_trial.json)
