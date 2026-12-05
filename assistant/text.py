"""Words: tokenising, light stemming and the synonym list. Everything here is general English about work; it holds
no numbers or facts from any handbook."""
from __future__ import annotations

import re

STOPWORDS = frozenset("""
a about after all also am an and any anyone are as at be been before being but by can could company did do does
during each either every for from get gets give gives given got had has have he her here him his how i if in into
is it its just know let long many may me might mine more most much must my need needs no not of off often on once
one only or other our out over own per please policy shall she should so some someone such take takes tell than
that the their them then there these they thing this those to under until up us use very want was we were what
when where whether which while who whom whose why will with without would you your allowed allow employee
employees rule rules entitled entitlement able number maximum minimum limit amount total new kind provide offer
offers there's year month week today tomorrow next happens currently current now someone much make going day days time money quickly soon quota heard old different
i'm i've we're getting having want wants going still also again please hi hello company's done don't doesn't can't isn't won't below above under
together balance forgot forget myself fix every there date head spend use used using needed required too available expected everyone
""".split())

# (what an employee might type, words the handbook is likely to use)
SYNONYMS = [
    (r"quit(ting)?|resign\w*|serve\w* notice|keep working|leav(e|ing) the (job|company)|last working",
     "resignation notice period leave company"),
    (r"when (i|you|we) leave|on leaving", "leave company unused paid out settlement"),
    (r"club(bed)?|mix(ed)?|combin\w*", "combined combining"),
    (r"kilomet(re|er)|per km|mileage", "km rate"),
    (r"per head|per plate", "per person"),
    (r"budget|sponsor\w*|company pay", "pays up"),
    (r"outing|offsite|team (party|lunch|dinner)", "team event celebration"),
    (r"transfer|switch (team|role)|change (team|role)|internal (job|role|move)", "internal job moves roles apply"),
    (r"training|learning", "learning training courses"),
    (r"pay (it |them )?back|paying back|refund\w*", "repay"),
    (r"buy(ing)?[ -]?out", "buyout buy out remaining served"),
    (r"grand(mother|father|ma|pa|parent)", "grandparent bereavement"),
    (r"purchas\w*|buy(ing)?", "buy price"),
    (r"reward", "bonus"),
    (r"baby|newborn|child ?birth", "child birth maternity paternity"),
    (r"vacation|annual leave|privilege leave|paid time off", "earned leave"),
    (r"roll(ed|s)? over|carr(y|ied) over", "carry forward unused"),
    (r"encash\w*|cash(ed)? (out|in)", "encash paid out unused"),
    (r"unpaid", "leave without pay"),
    (r"ill|illness|unwell|fever|sick", "sick leave illness"),
    (r"doctor'?s? ?(note|certificate|slip|proof)", "medical certificate doctor"),
    (r"pregnan\w*|expecting|maternity", "maternity"),
    (r"father|new dad|paternity", "paternity male"),
    (r"adopt\w*", "adoption adopting"),
    (r"pass(ed|es)? away|died|dies|death|funeral|bereave\w*|lost (my|a) (dad|mom|mother|father|parent)",
     "bereavement dies death immediate family"),
    (r"marr(y|ied|iage)|wedding", "marriage wedding"),
    (r"days? off|time off|holiday off", "leave"),
    (r"late|tardy|come in", "late arrival grace mark"),
    (r"comp(ensatory)?[ -]?off|weekends?", "weekend compensatory off weekly"),
    (r"timings?|office time|working hours?", "office hours core working week"),
    (r"remote(ly)?|from home|wfh|telecommut\w*", "wfh hybrid home"),
    (r"anchor|must (i )?(be|come) (in|to)( the)? office|in office", "anchor day office"),
    (r"broadband|wi-?fi|internet", "internet home allowance"),
    (r"phone|mobile|cell ?phone", "mobile phone allowance"),
    (r"computer|machine|notebook|laptop", "laptop"),
    (r"ram|memory", "memory gb"),
    (r"stolen|theft|lose|lost|misplace\w*", "lost stolen"),
    (r"broke\w*|damag\w*|crack\w*", "damaged repair carelessness"),
    (r"per ?diem|food allowance|da|daily allowance", "daily allowance"),
    (r"abroad|overseas|foreign|outside india|international", "international outside india"),
    (r"stay|hotel|lodging|accommodation", "hotel limit night"),
    (r"trip|travel\w*|tour", "travel"),
    (r"flight|fly|plane|air ?(fare|ticket)", "flights economy class"),
    (r"train|rail ticket", "trains ac tier"),
    (r"drove|drive|driving|mileage|petrol|fuel", "own vehicle rate km"),
    (r"bike|scooter|motor ?cycle|two[ -]?wheeler", "two wheeler"),
    (r"bills?|reimburs\w*|claim\w*|expense\w*", "claim expense receipt"),
    (r"client (lunch|dinner|meal)|entertain\w*|take a client", "client meal partner person"),
    (r"course\w*|certification\w*|exam fee|upskill\w*", "learning certification course"),
    (r"present|freebie|gift\w*", "gift vendor worth accept"),
    (r"freelanc\w*|side (job|gig|business)|moonlight\w*|second job", "freelancing outside"),
    (r"harass\w*|posh", "harassment internal committee complaint"),
    (r"brib\w*|fraud|whistle\w*|unethical", "report fraud bribery concerns ethics"),
    (r"attire|wear|clothes|jeans|dress", "dress casual clothes"),
    (r"pay ?day|salary (date|credit\w*)|credited|when .* salary", "salary paid last working day"),
    (r"payslip|pay slip|salary slip", "payslips published"),
    (r"pf|provident|gratuity", "provident fund gratuity contributes"),
    (r"tax|form 16|investment proof", "income tax declarations proofs"),
    (r"appraisal|performance|increment cycle|review\w*", "performance reviews rating"),
    (r"refer\w*", "referral bonus refer hired"),
    (r"mediclaim|medical insurance|health insurance|hospital\w*", "group health insurance sum insured"),
    (r"mom|dad|parents?(-in-law)?", "parents"),
    (r"term insurance|life insurance|life cover", "term life insurance"),
    (r"accident\w*", "accident insurance"),
    (r"check[ -]?up|health test", "annual health check-up"),
    (r"counsell?\w*|therap\w*|mental health|stress\w*|eap", "counselling assistance programme sessions"),
    (r"sum insured|cover(age|ed)?", "insurance cover sum insured"),
    (r"id card|identity card|access card|badge", "id access card"),
    (r"password", "passwords changed characters"),
    (r"complain\w*|grievance", "grievance raise ticket"),
    (r"fire|evacuat\w*", "fire safety alarm drills"),
    (r"joining bonus|sign[ -]?on bonus", "joining bonus repay"),
    (r"relocat\w* to (a )?client|deput\w*|client site|onsite", "client site deputation allowance"),
    (r"relieving|experience letter|salary certificate|address proof", "letters issued relieving"),
    (r"contact hr|reach hr|hr email|email hr", "contacting hr ticket portal email"),
]
COMPILED_SYNONYMS = [(re.compile(rf"\b({pattern})s?\b"), words) for pattern, words in SYNONYMS]


def normalise(text: str) -> str:
    """Lower case, no thousands commas, and one spelling for work-from-home."""
    text = re.sub(r"(?<=\d),(?=\d)", "", text.lower().replace("’", "'"))
    return re.sub(r"\bwork(ing|s|ed)?[ -]from[ -]home\b", "wfh", text)


# forms the suffix rules below would not bring together
IRREGULAR = {"paid": "pay", "insurance": "insur", "insured": "insur", "children": "child", "spent": "spend",
             "drove": "drive", "bought": "buy", "taken": "take", "flew": "fly"}


def stem(word: str) -> str:
    """A very small stemmer: 'replaced', 'replaces' and 'replace' all become 'replac'."""
    if word in IRREGULAR:
        return IRREGULAR[word]
    if len(word) <= 3 or word[0].isdigit():
        return word
    if word.endswith(("ies", "ied")):
        return word[:-3] + "y"
    for suffix in ("ing", "ed"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    else:
        if word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
    return word[:-1] if word.endswith("e") and len(word) > 3 else word


def words(text: str) -> list[str]:
    return [w.removesuffix("'s") for w in re.findall(r"[a-z0-9]+(?:'[a-z]+)?(?:&[a-z])?", normalise(text))]


def tokens(text: str) -> list[str]:
    """Stemmed words of `text` without the filler words."""
    return [stem(w) for w in words(text) if w not in STOPWORDS]


def expand_abbreviations(question: str, abbreviations: dict[str, str]) -> str:
    """'How many EL?' -> 'How many earned leave?' (the list comes from the handbook)."""
    def swap(match: re.Match) -> str:
        return abbreviations.get(match.group(0).lower(), match.group(0))

    return re.sub(r"[A-Za-z]+(?:&[A-Za-z])?", swap, question)


def concepts(question: str, use_synonyms: bool = True) -> list[frozenset[str]]:
    """The ideas a question asks about. Each is a set of interchangeable stems: the word the employee typed plus
    the handbook words that mean the same."""
    text, found, used = normalise(question), [], set()
    if use_synonyms:
        for pattern, extra in COMPILED_SYNONYMS:
            for match in pattern.finditer(text):
                typed = set(tokens(match.group(0)))
                if typed and typed <= used:
                    continue
                found.append(frozenset(typed | set(tokens(extra))))
                used |= typed
    found += [frozenset([t]) for t in dict.fromkeys(tokens(question)) if t not in used]
    return found
