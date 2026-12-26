# what the school knows about him: which sentence somebody says about an island he finished.
# get("news") has the islands of this year and last year, the best one of each year first
def best(news, year):
    """The best thing he did that year and the sentence about it, or None. Clarke says this one in the mountain when the year ends."""
    for did in news:
        if did["year"] == year and did["says"]:
            return did, did["says"][0]
    for did in news:
        if did["year"] == year:
            return did, "I heard you finished %s." % did["name"]
    return None


def around_town(news, flags):
    """What the people at the harbor can say, as (sentence, flag). It's one for each island, and never the one Clarke has."""
    out = []
    for did in news:
        flag = "told:%s:y%d" % (did["island"], did["year"])
        if flag in flags:
            continue
        clarke = best(news, did["year"])
        says = [line for line in did["says"] if line != clarke[1]] or ["How was %s?" % did["name"]]
        out.append((says[0], flag))
    return out
