"""Your editable controller. Choose 'mine' in the lab to try a change."""


def play(eye, original):
    # One camera reading at release. The first 3 numbers encode position.
    # The last 3 give the direction in which the pen points.
    intro, loop = original(eye)

    # Each row is a 20 ms command. Each column is a joint angle in radians.
    # Try 0.02, save, then re-run the same seed. Joint 0 bends the index finger.
    change = 0.0
    for pose in loop:
        pose[0] += change

    # The hand runs intro once, then repeats loop for the rest of the minute.
    return intro, loop
