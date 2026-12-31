# What counts as success

This is a simulation of dexterous manipulation. It does not establish walking performance, robustness on hardware or eligibility for the real-robot challenge.

## Before testing

1. Use the [published CPU protocol](https://github.com/Trinkle23897/beating-neural-nets/tree/0a8b3111993b4d71584fcee4a73641dab42c0d54/unitree). Freeze the two source files, evaluator and scene by [SHA-256](../penlab/source.py). Use Python 3.12, MuJoCo 3.15.0 and NumPy 2.2.6.
2. Compare the original controller on 16 mm and 17.6 mm pens, then the published adjustment on the 17.6 mm pen. Give each the same consecutive seeds 845230–845357. Report every run, including failures. This is a reproduction set already visible to us.
3. For the camera lesson, use 16 mm and develop on seeds 0–15. Compare three frozen input variants of the same eight poses on separate seeds 1000–1031. The order is fixed start, height alone, then the published one-look input. The question is whether the last version catches more drops. Count all 32 outcomes for each version. No tuning on this group.
4. Report the fraction passing, including a descriptive 90% reference line. Never substitute partial clips, cherry-picked seeds or a different environment for an evaluation.

## One trial

A stationary 35 g cylinder, 230 mm long, falls over an open hand with a fixed wrist and 22 joints. Independently sample the center in a 3 cm square centered at (−10 cm, 0), height 35–65 cm, yaw ±180° and pitch ±10°. The policy gets one noisy observation at release. It receives no seed, reward, simulator state or later updates. Every 20 ms the motors receive target angles. Four 5 ms physics steps follow each command.

A pass requires hand contact, **no floor contact for 60 seconds**, at least **10 effective turns**, and no physics warning. For each pair of consecutive unit pen directions, add `x₁y₂ − y₁x₂`. Divide the absolute sum by 2π. This discounts nearly upright motion and cancels reversals. Stop counting at the first floor contact. The simulation continues through 60 s for scoring unless a physics warning interrupts it. A pass does not require spinning at the end. Inspect the replay before concluding the motion stayed continuous.

## Future hardware record

No hardware trial has occurred. Zero-shot transfer rate, number of real-feedback revisions and time spent closing the simulation gap are **unmeasured**. Simulated trials cannot fill those fields.

For any future hardware study, record the public coding model and its availability, prompts, policy and interface commits, calibration, test configuration, success rule and ordered randomized starts before testing. Keep the same policy and isolate necessary sensor and motor adapters. Preserve every result, synchronized commands, observations and uncut real footage with a run identifier. Report the untouched first version separately, log every failure-driven edit and repeat the fixed test after freezing. A hardware review and independent reproduction would still be necessary. This repository contains no robot interface.
