"""读取本曲的 AMLL TTML，保留音节时间、拼写与行内翻译。"""
import xml.etree.ElementTree as ET


def millis(value):
    fields = value.split(':')
    seconds = 0
    for item in fields:
        seconds = seconds * 60 + float(item)
    return round(seconds * 1000)


def read_ttml(path):
    lines, translations = [], {}
    role = '{http://www.w3.org/ns/ttml#metadata}role'
    for p in ET.parse(path).iterfind('.//{*}p'):
        syllables = []
        translation = ''
        for span in p.findall('{*}span'):
            text = ''.join(span.itertext()).strip()
            if span.get(role) == 'x-translation':
                translation = text
                continue
            if not text or 'begin' not in span.attrib:
                continue
            start, end = (millis(span.attrib[k]) for k in ('begin', 'end'))
            if end <= start:
                raise ValueError(f'无效的 TTML 音节时间 {start}–{end}')
            if span.tail and span.tail.isspace():
                text += ' '
            if syllables and not any(c.isalnum() for c in text):
                syllables[-1]['text'] += text
            else:
                syllables.append(dict(text=text, start=start, end=end))
        if syllables:
            lines.append(syllables)
            if translation:
                translations[syllables[0]['start']] = translation
    if not lines:
        raise ValueError('TTML 中未找到带时间的歌词')
    return lines, translations
