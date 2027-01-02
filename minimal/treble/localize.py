"""Применить русский перевод к распакованной Apktool 2.12.1 TrebleApp из Vanilla."""
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent


def localize(folder, resources):
    data = json.loads((BASE / 'ru.json').read_text(encoding='utf-8'))
    preferences = data['preferences']
    values = folder / 'res/values'
    ru = folder / 'res/values-ru'
    original = ET.parse(values / 'strings.xml')
    localized = ET.parse(ru / 'strings.xml')
    extra = ET.parse(resources)
    missing = {x.get('name') for x in original.getroot()} - {x.get('name') for x in localized.getroot()}
    if len(missing) != 28 or missing != {x.get('name') for x in extra.getroot()}:
        raise ValueError('Изменились русские строки')
    (ru / 'treble.xml').write_bytes(resources.read_bytes())

    ET.register_namespace('android', 'http://schemas.android.com/apk/res/android')
    ET.register_namespace('app', 'http://schemas.android.com/apk/res-auto')
    translated = set()
    counts = {'title': 0, 'summary': 0}
    xml_ru = folder / 'res/xml-ru'
    xml_ru.mkdir()
    for path in sorted((folder / 'res/xml').glob('pref_*.xml')):
        tree = ET.parse(path)
        for tag in tree.iter():
            for attr, text in tag.items():
                key = attr.split('}')[-1]
                if key in counts and not text.startswith('@'):
                    tag.set(attr, preferences[text])
                    translated.add(text)
                    counts[key] += 1
        tree.write(xml_ru / path.name, encoding='utf-8', xml_declaration=True)
    if translated != set(preferences) or len(list(xml_ru.iterdir())) != 17:
        raise ValueError('Изменились настройки')
    print(counts)

    arrays = ET.parse(values / 'arrays.xml')
    items = arrays.getroot()
    labels = data['arrays']
    preserved = {'RSSI', 'RSRP', 'RSSNR', 'Huawei', 'sRGB', 'DCI-P3'}
    for array in list(items):
        if array.get('name').endswith('_values'):
            items.remove(array)
            continue
        for item in array:
            if item.text not in preserved and not item.text.isdigit():
                item.text = labels[item.text]
    print('Массивы', len(items), 'значений', sum(map(len, items)))
    arrays.write(ru / 'arrays.xml', encoding='utf-8', xml_declaration=True)
    layout_ru = folder / 'res/layout-ru'
    layout_ru.mkdir()
    dialog = folder / 'res/layout/custom_dialog.xml'
    text = dialog.read_text(encoding='utf-8')
    if 'android:text=" Ok "' not in text:
        raise ValueError('Изменился диалог')
    (layout_ru / dialog.name).write_text(text.replace('android:text=" Ok "', 'android:text="ОК"'), encoding='utf-8')
    manifest = folder / 'AndroidManifest.xml'
    text = manifest.read_text(encoding='utf-8')
    for title, replacement in data['tiles'].items():
        before = f'android:label="{title}"'
        if text.count(before) != 1:
            raise ValueError(title)
        text = text.replace(before, f'android:label="{replacement}"')
    manifest.write_text(text, encoding='utf-8')

    rows = (f'{name}\t{label}\t{replacement}\n'
            for name, mapping in data['code'].items()
            for label, replacement in mapping.items())
    (folder / 'labels.tsv').write_text(''.join(rows), encoding='utf-8')


if __name__ == '__main__':
    localize(Path(sys.argv[1]), Path(sys.argv[2]))
