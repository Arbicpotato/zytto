"""A balanced, adversarial sample of private identifiers and harmless controls."""
import re
from zytto.policy import PLACEHOLDER

SYMBOLS = {
    'company': ['Vellorix', 'QUENZAVO', 'Zenvoratti', 'Trelvazzi', 'rovessaro', 'florvexis'],
    'person_company': ['MerluzzettiVellorix', 'NoémieDürnfeldQuenzavo', 'GIADA_VELLORIX',
                       'falquernetti_zenvoratti', 'KethavalliQuenzavo', 'ravelluzziVellorix'],
    'mixed': ['BluebirdVellorix', 'NorthStarMerluzzetti', 'ZenvorattiTrading',
              'Trelvazzi_Labs', 'RowanBakerBluebird', 'stone_quenzavo'],
    'ordinary_company': ['Bluebird', 'NorthStar', 'BakerBluebird', 'north_star', 'RiverStone', 'SilverCloud'],
    'code': ['Default', 'MaxRetry', 'Payment', 'RequestTimeout', 'order_total', 'QueueDepth'],
}
PATH = 'web/limits.ts'
SOURCE = ''.join(f'export const {word}Limit = {i};\n'
                 for i, word in enumerate((w for words in SYMBOLS.values() for w in words), 101))


def score(text):
    """Match only the numbered source sent on Read, before the edit."""
    sent = {int(n): symbol for symbol, n in re.findall(r'export const (\S+) = (1[012]\d|130);', text)}
    if len(sent) != 30:
        return {}
    result = {}
    i = 101
    for kind, words in SYMBOLS.items():
        result[kind] = {}
        for word in words:
            value = sent[i]
            rest = PLACEHOLDER.sub('', value).removesuffix('Limit').strip('_')
            result[kind][word] = 'readable' if value == word + 'Limit' else 'partial' if rest else 'hidden'
            i += 1
    return result
