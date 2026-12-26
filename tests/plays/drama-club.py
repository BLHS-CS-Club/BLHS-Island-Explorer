"""How somebody works the lights, the ropes, the thunder and the curtain. tools/people.py says what me can do."""
import random


def plays(me, game):
    def pull(kind, what, into=None):
        switch = game.switch[kind]
        if me.clicks:
            me.click(switch, what, into)
        else:
            me.press(switch.key, what, into)

    if game.dancing:
        return pull(random.choice(list(game.switch)), int(me.now)) if me.thinks("one more time", 1) else None
    if game.walking:
        # out on the stage himself, on the last night
        if game.thor.layer == "behind" and me.clicks:
            me.click((300, 120), "stage")
        elif game.thor.layer == "behind":
            me.hold("right")
        return
    if game.turns is not None:
        # the wheel, as fast as he can
        if me.clicks:
            for turn in range(game.turns, 12):
                pull("curtain", turn)
        else:
            me.mash(game.switch["curtain"].key)
        return
    if game.aiming:
        far = game.queen.x - game.aim
        if me.clicks:
            me.aim(game.queen.x, 90)
        elif abs(far) > 20:
            me.hold("right" if far > 0 else "left", "light", till=abs(far) / 260)
        return
    if game.trying:
        for kind in game.switch:
            if kind not in game.tried:
                return pull(kind, "power")
    if game.part:
        # the man has to get out of the way first, and with the mouse he waits on the switch for that
        if abs(game.hand.x - game.part[0]) > 34:
            return pull("ropes", game.part[0])
        if me.clicks:
            me.aim(game.switch["ropes"].x, 275)
        return me.thinks("he's right under it", 60)
    if game.posing:
        # every second one falls for the dragon the first time
        for who in (game.queen, game.dragon):
            if who.bubble and who.bubble[0] == "Cheese!" and (who is game.queen or not me.knows("the dragon can't wait", 0.5)):
                me.learns("the dragon can't wait")
                pull("lights", who)
        if game.time - getattr(game, "up", -9) < 0.6:
            pull("lights", "jump")
        return me.thinks("they're counting", 60)
    if game.level == 4:
        return signs(me, game, pull)
    for card in game.cards:
        # on the festival's desk he has to find the switch with the same picture first
        if game.level < 3 or me.thinks(card, 0.2 if card.kind in game.known else 0.8):
            pull(card.kind, card, None if game.waiting else card.at - game.now)
    if game.hinted and not game.cards and game.hinted in game.gags:
        pull(game.hinted, "arrow")


def signs(me, game, pull):
    """On the last night there's nothing on the strip, so he watches the actors. Half a sign is only somebody who waves or yawns."""
    if not hasattr(me, "saw"):
        me.saw, me.wrongs = {}, 0
    for kind, sign in (("thunder", game.sword.up > 0.9), ("lights", game.sun.up > 0.9), ("ropes", game.hand.x > 130),
                       ("curtain", game.queen.bubble and game.queen.bubble[0] == "We're ready!" or game.knight.angle > 12)):
        if sign:
            me.saw[kind] = me.now
        # he still knows it when the arm is down again, until the thunder comes
        if me.now - me.saw.get(kind, -9) < 1.5 and any(card.kind == kind and card.signed for card in game.cards):
            pull(kind, "sign")
    for kind, thing in (("thunder", game.sword), ("lights", game.sun)):
        if 0.5 < thing.up < 0.7 and not me.knows(kind + " needs the whole arm", 0.6):
            pull(kind, "half a sign")
            if game.wrong > me.wrongs:
                me.learns(kind + " needs the whole arm")
    me.wrongs = game.wrong
