# Why does one glance help?

[Home](../README.md) · [Settings](setup.md) · [Full records](../results/README.md)

Open `./lab`. Pick the 16 mm pen and seed `2`. Try **Fixed start**, **Height only** and **Original grip**. Set playback speed to 0.25× and watch where the fingers are when the pen arrives.

## What is the hand doing?

The [published controller](https://github.com/Trinkle23897/beating-neural-nets/blob/0a8b3111993b4d71584fcee4a73641dab42c0d54/unitree/365b.py) stores eight poses. One pose contains 22 numbers, one target angle for each joint. The simulator's low-level motors try to move each joint toward its target. Contact with the pen can prevent a finger from getting there.

The controller cycles through those poses, spending six 20 ms commands at each one. A complete cycle takes 960 ms. The start can fall partway through a pose. The hand only has to decide **where to enter the cycle**. It uses the pen’s apparent height and the direction in which it points. After release it gets no more observations.

Try `./lab poses`. Each row is one joint. Each column is a pose. The second table shows how the adjusted grip differs for exactly the same camera input. Of 176 values, 62 changed. The largest absolute change is 0.042 radians, about 2.4 degrees. This experiment does not identify which of those changes mattered most.

## Change the input, keep the motion library

We used Codex to build and run this learning exercise. Both published grips were visible from the start. Our edits change which observations reach the original controller. They isolate one part of a known solution. We did not independently discover the eight poses or rerun the author’s original search. No LLM or neural controller is called by the simulation.

The [three branches in plan()](../penlab/sim.py) call the same `play` function. The camera gives the pen center in `eye[0:3]` and the direction of its long axis in `eye[3:6]`, both relative to the palm. Positions are noisy and compressed by a tanh function. The value in `eye[2]` is an encoded height. It must be decoded before measuring distance.

### 1. Start the loop at the same point every time

```python
intro, loop = play([0, 0, 0, 1, 0, 0])
```

We replaced the camera with a constant reading. The hand still made the same eight poses. It passed **6 of 16** practice drops. Of the ten failures, eight hit the floor before one second. Improving the initial catch looked more promising than changing the last few seconds of motion.

### 2. Account for fall time

```python
intro, loop = play([0, 0, eye[2], 1, 0, 0])
```

Higher releases can give the fingers more time to move. We restored the height input, keeping a fixed direction. This fell to **4 of 16**. It rescued seeds 5 and 9 but lost 1, 6, 7 and 14. Height by itself did not explain which starting pose would catch these drops.

### 3. Account for the angle of approach

```python
intro, loop = play(eye)
```

A pen at the same height can land across different fingers. We restored the original use of the observed direction. This passed **12 of 16**. To isolate the effect, compare the controller inputs. The published code reads the encoded height and the two horizontal direction components. It does not use the horizontal coordinates of the pen center.

## Check fresh drops

We froze the variants before checking seeds 1000–1031. All versions got the same random releases and sensor errors. Run `./lab lesson` to reproduce both stages. This executes 144 simulated minutes.

| Camera input | [Practice, 0–15](../results/pen/practice) | [Fresh, 1000–1031](../results/pen/held-out) |
| --- | ---: | ---: |
| Fixed start | 6/16 | 8/32 |
| Height only | 4/16 | 5/32 |
| Original one-look grip | 12/16 | 30/32 |

The strongest evidence here is that using direction helped **this controller** on a matched set of drops. Neither small group estimates a universal success rate. The larger 128-drop CPU run of the original grip passed 86.7%. Do not replace that number with the more flattering 30/32.

## Write your first edit

Open [my_policy.py](../my_policy.py). It calls the original grip, then adds `change` to the first index finger joint in each row. Leave it at zero for one run. Save `0.02` for a second run. That is roughly one degree. Start with the same small practice set each time.

```sh
./lab run --policy mine --seed 20 --trials 8
```

Each command saves your code and every outcome in a new folder. If the success count stays the same, check whether the same seeds succeeded. A change can rescue one drop and lose another. Choose a fresh set only after you decide which version to keep.

### Questions worth investigating next

- **Catch timing.** Thirteen of the 17 original-grip failures on the 16 mm pen hit the floor in the first second. Can a small timing adjustment help at a particular height and angle without hurting the rest?
- **Grip sensitivity.** Which of the 62 changed targets help with the thick pen? Try changing one finger group at a time, then check both diameters on a fresh set.
- **Late slip.** On seed 845298 the adjusted grip passed the turn threshold and still failed. Could the rate of change in the last few seconds help diagnose a slowing spin? Measure it as an extra diagnostic without changing the success rule.

These are open questions. The tutorial does not claim a new best controller.
