"""The line at the top of the screen: what there is to do right now, and under it how much he already has."""


class Job:
    said, quiet, had = None, 0, 0

    def job(self, text, sub=None):
        """The games ask for this in every step, so it's always true. When something else stood there, it comes back after it."""
        if self.got() > self.had:
            # the line about a new star stands there first
            self.had, self.quiet = self.got(), self.time + 2.5
        if (text, sub) != self.said and self.time >= self.quiet and not self.over:
            self.said = text, sub
            self.call(text, sub)

    def news(self, text, sub=None, seconds=4):
        """Something that just happened, and then the job is there again."""
        self.call(text, sub, seconds)
        self.said, self.quiet = None, self.time + seconds

    def got(self):
        """How many stars he has."""
        return len([g for g in self.goals if self.score >= g])


def counted(n, one, more=None):
    """How many there are, with the word for it: 1 team, 2 teams."""
    return "%d %s" % (n, one if n == 1 else more or one + "s")
