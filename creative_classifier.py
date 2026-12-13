import math
import re
from collections import Counter

# Original fictional examples; not company data.
EXAMPLES = {
 "Social Media Design": ["instagram campaign poster", "facebook festive creative", "social media carousel", "social post launch artwork", "instagram story graphic", "promotional social banner"],
 "Artwork": ["rating label layout", "user manual typography", "instruction label artwork", "technical document layout", "product specification sheet", "safety label print"],
 "Packaging Design": ["gift box artwork", "master carton design", "shipping box packaging", "retail carton mockup", "packaging dieline", "product box print layout"],
 "Photography": ["product photoshoot", "studio product photography", "gallery photo shoot", "lifestyle product photos", "camera still images", "catalog photography"],
 "Video Editing": ["promotional reel editing", "motion graphics animation", "video footage edit", "brand introduction film", "animated explainer video", "video montage subtitles"],
 "Website Design": ["homepage website banner", "website navigation icons", "web landing page design", "website category graphics", "online storefront layout", "ecommerce web header"],
}
ROLES = {
 "Social Media Design":"Graphic designer",
 "Artwork":"Artwork designer",
 "Packaging Design":"Packaging designer",
 "Photography":"Photographer",
 "Video Editing":"Video editor / motion designer",
 "Website Design":"Web designer",
 "Other":"Manual review",
}
def tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())

def suggest(text):
    if not isinstance(text, str) or not text.strip() or len(text)>1000:
        raise ValueError("Enter a description of 1–1000 characters.")
    counts = {k: Counter(tokens(" ".join(v))) for k,v in EXAMPLES.items()}
    vocab = set().union(*(set(c) for c in counts.values()))
    words = [w for w in tokens(text) if w in vocab]
    if not words:
        category = "Other"
        matched = []
    else:
        scores = {k: sum(math.log((c[w]+1)/(sum(c.values())+len(vocab))) for w in words) for k,c in counts.items()}
        ranked = sorted(scores,key=scores.get,reverse=True)
        category = ranked[0] if scores[ranked[0]]-scores[ranked[1]] >= 0.7 else "Other"
        matched = sorted(set(words)&set(counts.get(category,{})))
    return {"category":category,"role":ROLES[category],"priority":"Medium","matched_terms":matched}
