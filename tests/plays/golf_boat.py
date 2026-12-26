"""Golf, year 3. He leans to the side the boat is tipping to until the ring gets far enough, and hits when it's about to be on the green."""
import math


def boat(me, game):
    import boat as b
    if game.part in ("leap", "count") or game.wet > 0:
        return
    now, leads = game.secs, {"slow": 0.3, "normal": 0.65}.get(me.name, 0.9)
    if now - getattr(me, "looked", -9) > 0.05:                  # what the boat is going to do in the next second and a half
        me.looked, me.coming = now, []
        tilt, tips, lean, plan = game.boat.tilt, game.tips, game.lean, getattr(me, "lean", None)
        since, swings = game.side_since, me.clicks and getattr(me, "swings", False)
        for i in range(90):
            t = now + i / 60
            if game.part == "wave":
                far = game.reach(game.wave_tilt(t))
            else:
                goal = (1 if tips < 0 else -1) if swings else 0 if not plan or not plan[1] <= t < plan[2] else 1 if plan[0] == "right" else -1
                if goal * lean <= 0 and goal:
                    since = t
                lean += (goal - lean) * 0.2
                tips += (b.W * b.W * (game.leans_to(t, lean, tips, since) - tilt) - b.SLOWS * tips) / 60
                tilt += tips / 60
                far = game.reach(tilt)
            green = game.green_at(t + 1) * leads + game.green * (1 - leads)
            me.coming.append((t, abs(b.GREEN - game.away + far - green), tips))
    # the hit: the best moment that's coming, and he doesn't wait forever for a birdie
    if game.ball_in < 0.3 and (game.part != "wave" or game.left_in):
        if getattr(me, "ball", None) != game.hits:
            me.ball, me.since, me.pick = game.hits, now, None
        if me.pick is None or now > me.pick + 0.35:
            later = [c for c in me.coming if c[0] > now + me.sees * 0.7]
            t, off = min(later, key=lambda c: c[1])[:2]
            if game.part == "wave":
                t, off = next((c[:2] for c in later if c[1] < 20), (t, off))
            me.pick = t if off < 13 or off < 34 and (now - me.since > 1.6 or not game.near) else None
        if me.pick:
            what = "ball %.2f" % me.pick
            if me.clicks:
                me.hold("mouse", what, into=me.pick - now, till=me.pick - now + 0.1)
            else:
                me.press("space", what, into=me.pick - now)
    # the leaning: with every swing a little more, until it's enough
    if game.part in ("calm", "wave"):
        return
    want, much = (game.back_to - b.CALM) / b.MORE + 2, math.sqrt(game.boat.tilt ** 2 + (game.tips / b.W) ** 2)
    if me.clicks:
        # with a mouse he swings from one side to the other, and stays in the middle when it's enough
        me.swings, soon = much < want, me.coming[int(me.sees * 60)][2]
        return me.aim(game.boat.x + (0 if not me.swings else -52 if soon > 0 else 52), 215)
    if getattr(me, "lean", None) is None or now > me.lean[2]:
        flip = next((c for c in me.coming[3:] if (c[2] > 0) != (me.coming[2][2] > 0)), None)
        me.lean = ("left" if flip and flip[2] > 0 else "right", flip[0], flip[0] + 0.7, now) if flip and much < want else None
    if me.lean:
        side, begins, ends, name = me.lean
        me.hold(side, "lean %.2f" % name, into=begins - now, till=ends - now)
