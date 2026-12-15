"""Skill labels and draft parsing shared by the chat and wallet workspace."""
import re
import unicodedata
from urllib.parse import urlencode

GROUPS = {
    'Landing page': ['website', 'web development', 'website development', 'website design', 'web design', 'landing pages', 'वेबसाइट'],
    'Launch video': ['video', 'video editing', 'video editor', 'वीडियो एडिटिंग'],
    'Logo design': ['logo', 'logo designer', 'लोगो'],
    'SEO': ['search engine optimization', 'search engine optimisation'],
    'Social media marketing': ['smm', 'social media management', 'social marketing'],
    'Copywriting': ['copy writing', 'copywriter'],
    'Photography': ['photographer', 'photoshoot'],
    'Podcast editing': ['podcast edit', 'podcast editor'],
    'UI/UX design': ['ux design', 'ui design', 'ui ux design', 'ui/ux'],
    'Python development': ['python', 'python programming'],
    'Hindi translation': ['hindi translator', 'हिंदी अनुवाद'],
    'English lessons': ['english classes', 'english speaking classes'],
    'Music production': ['music producer'],
    'Illustration': ['illustrator'],
    'Graphic design': ['graphic designer','graphics design','ग्राफिक डिजाइन'],
    'Digital marketing': ['digital marketer','डिजिटल मार्केटिंग'],
    'Data analysis': ['data analyst','data analytics'],
    'Audio editing': ['audio editor'],
    'Mobile app development': ['app developer','app development','mobile apps'],
    'Content writing': ['content writer','blog writing'],
    'Animation': ['animator','motion graphics'],
    'Bookkeeping': ['bookkeeper'],
    'Product photography': ['product photographer'],
}
ALIASES = {v.casefold(): k for k, values in GROUPS.items() for v in [k, *values]}


def clean(value):
    if not isinstance(value, str):
        raise ValueError('Enter a skill.')
    value = ' '.join(unicodedata.normalize('NFKC', value).split())
    if not 1 <= len(value) <= 56 or not any(c.isalnum() for c in value) or any(
            c in '<>{}' or unicodedata.category(c) in ('Cf','Cc') for c in value):
        raise ValueError('Describe each skill in 1 to 56 characters.')
    return ALIASES.get(value.casefold(), value)


def parse(text):
    text = text.strip().rstrip('.!?।')
    hours = re.search(r'\b(\d+)\s*(?:hours?|hrs?|h)\b', text, re.I)
    duration = re.search(r'\b(\d+)\s*[- ]?s(?:ec(?:ond)?s?)?\b', text, re.I)
    text = re.sub(r'\b(?:(?:in|for)\s+)?\d+\s*(?:hours?|hrs?|h|[- ]?s(?:ec(?:ond)?s?)?)\b', '', text, flags=re.I)
    patterns = [
        (r'(?:i )?(?:offer|can offer|provide|can do|can build|can make|trade) (.+?)\s*(?:,?\s+(?:and |but )?(?:i )?(?:need|want|for|am looking for)|→|->)\s*(.+)', False),
        (r'(?:i )?(?:need|want) (.+?)\s*(?:,?\s+(?:and |but )?(?:i )?(?:offer|can offer|can do|in exchange for))\s+(.+)', True),
        (r'(?:main |mai )?(.+?) (?:kar|de|bana) sakt[ai] (?:hoon|hu|hun)[,. ]+(?:mujhe |muje )?(.+?) chahiye', False),
        (r'(?:मैं )?(.+?) (?:कर|दे|बना) सकत[ाी] (?:हूँ|हूं)[।,. ]+(?:मुझे )?(.+?) चाहिए[।]?', False),
        (r'(?:ofrezco|ofereço) (.+?) (?:y necesito|y busco|e preciso de) (.+)',False),
        (r'(?:je propose) (.+?) (?:et je cherche|contre) (.+)',False),
        (r'(.+?)\s*(?:→|->)\s*(.+)',False)]
    for pattern, reverse in patterns:
        m = re.fullmatch(pattern, text, re.I)
        if not m:
            continue
        def label(v):
            return clean(re.sub(r'^(?:an?|the)\s+', '', v.strip(' ,.'), flags=re.I))
        a,b = map(label,m.groups())
        if reverse:
            a,b = b,a
        h = int(hours[1]) if hours else 5
        sec = int(duration[1]) if duration else 60
        if a.casefold() == b.casefold() or not 1<=h<=168 or not 1<=sec<=60:
            return None
        return dict(offer=a, need=b, hours=h, seconds=sec)


def draft_link(data):
    return 'https://loopact-skill-exchange.vercel.app/workspace.html#draft?' + urlencode(data)
