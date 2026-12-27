"""Recognize explicit requests for a conversation between configured agents."""
import re

from happier_intent import normalize


NAMES = {
    'luna': r'\bluna\b', 'sol': r'\bsol\b',
    'sonnet': r'\bsonnet\b', 'opus': r'\bopus\b',
    'gemma': r'\bgemma\b', 'local': r'\bqwen\b',
}


def named(text, profiles):
    found = []
    text = normalize(text)
    for alias, profile in profiles.items():
        model = normalize(profile['model'])
        pattern = NAMES.get(alias) or r'\b' + re.escape(alias) + r'\b'
        if re.search(pattern, text) or re.search(r'\b' + re.escape(alias) + r'\b', text) or (model and model in text):
            found.append(alias)
    for provider, default in [('codex', 'luna'), ('claude', 'sonnet'), ('ollama', 'gemma')]:
        if re.search(r'\b' + provider + r'\b', text) and not any(
                profiles[a]['provider'] == provider for a in found):
            candidates = [a for a, p in profiles.items() if p['provider'] == provider]
            if candidates:
                found.append(default if default in candidates else candidates[0])
    return found


def plan(message, history, profiles):
    text = normalize(message)
    if re.match(r'^(?:¿\s*)?(?:como|por que|que significa|pueden)\b', text):
        return None
    debate = re.search(r'\b(?:debat\w*|discut\w*|contrasten|contrastar|'
                       r'compar[ea]\w*\s+(?:sus|las)\s+(?:opiniones|analisis))\b', text)
    delegate = re.search(r'\b(?:delega\w*|preguntale|consultale|pidele|pideles|'
                         r'consulta con|pide a|pide que)\b', text)
    if not debate and not delegate:
        return None
    selected = named(text, profiles)
    if not selected and debate:
        for item in reversed(history[-6:]):
            selected = named(item.get('text', ''), profiles)
            if len(selected) >= 2:
                break
            selected = []
    if not selected and debate:
        selected = [a for a in ('luna', 'sonnet', 'gemma') if a in profiles]
    if not selected:
        return None
    return {'mode': 'debate' if debate else 'delegate', 'participants': selected}
