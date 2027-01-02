"""How somebody plays the kitchen. tools/people.py says what me can do."""


def plays(me, game):
    if game.closing:
        me.won = "culinary-teacher" in [who.picture for who in game.fed]
    if not game.me:
        return
    # he clicks on the toast in the air, or runs to where it's going to land. It takes a moment to see where that is
    toast = [a for a in game._all if a.picture == "toast" and a.clicks and a._trip]
    if toast and me.clicks:
        return me.click(toast[0])
    if toast and me.thinks(toast[0], 0.4):
        return me.go(toast[0]._trip.b[0], near=20)
    # Thor goes to everything somebody clicks, one after the other. Whoever knows that clicks on the next thing while he's still running
    sent = game._queue if me.clicks else []
    if len(sent) > me.knows("he remembers every click", 0.7):
        return me.thinks((sent[0], "he's on his way"), 99)
    held = [plate.picture for plate in game.me.carrying] + [s.dish for s in sent if s in game.stoves and s.picture == s.dish for i in range(s.plates)]
    waiting = sorted((who for who in game.guests if who.bubble and who.wants and me.thinks(who, 0.6)), key=lambda who: who.bar)
    for who in waiting:
        # a judge only takes what has the next number, and that's the one in the bubble
        for dish in [dish for dish in (who.wants[:1] if game.level == 3 else who.wants) if dish in held]:
            if who not in sent:
                return me.use(who) if me.clicks else me.go(who.x, near=20)
            held.remove(dish)
    # the arrow comes when he's stuck, and it shows him what to do next
    if game.arrow in game.stoves and game.arrow not in sent and me.thinks((game.arrow, "arrow"), 0.4):
        return me.use(game.arrow)
    # the bubbles show what everybody wants now, and the cards on the counter what they want after that
    now = [dish for who in waiting for dish in (who.wants[:1] if game.level == 3 else who.wants) if who not in sent]
    cook(me, game, now, held, sent) or cook(me, game, [dish for who in waiting for dish in who.wants if who not in sent], held, sent)


def cook(me, game, wanted, held, sent):
    """The next thing to do at the pans, or None when there's nothing to do for what they want."""
    pans = [s for s in game.stoves if s not in sent]
    done = [s for s in pans if s.picture == s.dish and (s.dish in wanted and s.dish not in held)]
    if done:
        me.use(min(done, key=lambda s: s.bar if s.bar is not None and s.good < 99 else 1))
        return True
    # the pan he has just sent a cook to is taken care of
    busy = [cook.stove for cook in game.cooks] + sent
    for s in pans:
        if s.picture == "mess":
            me.use(s)
            return True
        soon = sum(o.plates for o in game.stoves if o.dish == s.dish and o is not s and (o.picture != o.empty or o in busy))
        if wanted.count(s.dish) > held.count(s.dish) + soon and (s.by_hand or s.picture == s.empty and s not in busy):
            me.use(s)
            return True
