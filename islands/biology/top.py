"""What stands on top of the screen in all four games: what there is to do right now, and for a moment what just happened."""
from minigame import Game


class Top(Game):
    on_top, news_till = (None, None), 0

    def job(self, text=None, sub=None):
        """What there is to do right now. It stays there while it's true, and comes back after everything else up there."""
        if (text, sub) != self.on_top:
            self.on_top = text, sub
            if self.time >= self.news_till:
                self.call(text, sub)

    def news(self, text, seconds=3, sub=None):
        """Something that just happened, and then the job is there again."""
        self.call(text, sub, seconds)
        self.news_till = self.time + seconds
        self.after(seconds + 0.05, self.job_again)

    def job_again(self):
        if self.time >= self.news_till and not self.over:
            self.call(*self.on_top)
