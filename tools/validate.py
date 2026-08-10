#!/usr/bin/env python3
"""Static checks that mirror what Kodi's addon submission process enforces.

Catches the failures that are invisible until an actual TV shows an empty menu:
a string id used in code but missing from a translation, artwork at the wrong
resolution, a settings entry pointing at a label that does not exist.

Run ``python3 tools/validate.py``; exits non-zero on the first category of
problem found, printing every issue.
"""

import os
import re
import struct
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = 'plugin.video.webshare.cz'
REPOSITORY = 'repository.webshare.cz'
ADDONS = (PLUGIN, REPOSITORY)

REQUIRED_ASSETS = {'icon.png': (512, 512), 'fanart.png': (1280, 720)}
VERSION_RE = re.compile(r'^\d+\.\d+\.\d+(~\w+)?$')
STRING_ID_RE = re.compile(r'^\s*S_[A-Z0-9_]+\s*=\s*(\d{5})\s*$', re.MULTILINE)
PO_ID_RE = re.compile(r'^msgctxt\s+"#(\d+)"', re.MULTILINE)

problems = []


def fail(message):
    problems.append(message)


def png_size(path):
    with open(path, 'rb') as handle:
        header = handle.read(24)
    if header[:8] != b'\x89PNG\r\n\x1a\n' or header[12:16] != b'IHDR':
        return None
    return struct.unpack('>II', header[16:24])


def check_addon_xml(addon_id):
    path = os.path.join(ROOT, addon_id, 'addon.xml')
    if not os.path.exists(path):
        fail('%s: addon.xml is missing' % addon_id)
        return None
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        fail('%s: addon.xml does not parse (%s)' % (addon_id, exc))
        return None

    if root.get('id') != addon_id:
        fail('%s: addon.xml id is %r but the directory says %r'
             % (addon_id, root.get('id'), addon_id))
    version = root.get('version') or ''
    if not VERSION_RE.match(version):
        fail('%s: version %r is not x.y.z' % (addon_id, version))
    for attribute in ('name', 'provider-name'):
        if not root.get(attribute):
            fail('%s: addon.xml is missing the %s attribute' % (addon_id, attribute))

    metadata = root.find("extension[@point='xbmc.addon.metadata']")
    if metadata is None:
        fail('%s: no xbmc.addon.metadata extension' % addon_id)
    else:
        for tag in ('summary', 'description', 'license'):
            if metadata.find(tag) is None:
                fail('%s: metadata is missing <%s>' % (addon_id, tag))
    return root


def check_assets(addon_id):
    for name, expected in REQUIRED_ASSETS.items():
        path = os.path.join(ROOT, addon_id, 'resources', name)
        if not os.path.exists(path):
            fail('%s: %s is missing' % (addon_id, name))
            continue
        size = png_size(path)
        if size is None:
            fail('%s: %s is not a valid PNG' % (addon_id, name))
        elif size != expected:
            fail('%s: %s is %dx%d, Kodi requires %dx%d'
                 % ((addon_id, name) + size + expected))


def po_ids(path):
    with open(path, encoding='utf-8') as handle:
        return {int(value) for value in PO_ID_RE.findall(handle.read())}


def check_translations():
    language_dir = os.path.join(ROOT, PLUGIN, 'resources', 'language')
    catalogues = {}
    for entry in sorted(os.listdir(language_dir)):
        path = os.path.join(language_dir, entry, 'strings.po')
        if os.path.exists(path):
            catalogues[entry] = po_ids(path)

    if 'resource.language.en_gb' not in catalogues:
        fail('translations: resource.language.en_gb/strings.po is mandatory')
        return set()

    english = catalogues['resource.language.en_gb']
    for name, ids in catalogues.items():
        missing = english - ids
        extra = ids - english
        if missing:
            fail('%s: missing string ids %s' % (name, sorted(missing)))
        if extra:
            fail('%s: string ids not present in en_gb: %s' % (name, sorted(extra)))
    return english


def check_code_strings(defined):
    """Every S_* constant in router.py must resolve to a real string."""
    path = os.path.join(ROOT, PLUGIN, 'resources', 'lib', 'router.py')
    with open(path, encoding='utf-8') as handle:
        source = handle.read()
    used = {int(value) for value in STRING_ID_RE.findall(source)}
    missing = used - defined
    if missing:
        fail('router.py refers to string ids that no catalogue defines: %s'
             % sorted(missing))
    unused = defined - used
    if unused:
        # Settings labels live in settings.xml, so only report ids that
        # neither the code nor the settings file mentions.
        settings_path = os.path.join(ROOT, PLUGIN, 'resources', 'settings.xml')
        with open(settings_path, encoding='utf-8') as handle:
            settings = handle.read()
        orphans = sorted(sid for sid in unused if str(sid) not in settings)
        if orphans:
            fail('string ids defined but never used: %s' % orphans)


def check_settings(defined):
    path = os.path.join(ROOT, PLUGIN, 'resources', 'settings.xml')
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        fail('settings.xml does not parse (%s)' % exc)
        return

    if root.get('version') != '1':
        fail('settings.xml must declare version="1" for Kodi 19+')

    for element in root.iter():
        for attribute in ('label', 'help'):
            value = element.get(attribute)
            if value and value.isdigit() and int(value) not in defined:
                fail('settings.xml %s="%s" has no matching string'
                     % (attribute, value))
    for option in root.iter('option'):
        label = option.get('label')
        if label and label.isdigit() and int(label) not in defined:
            fail('settings.xml option label="%s" has no matching string' % label)


def check_python_compiles():
    for current, dirs, files in os.walk(os.path.join(ROOT, PLUGIN)):
        dirs[:] = [d for d in dirs if d != '__pycache__']
        for filename in files:
            if not filename.endswith('.py'):
                continue
            path = os.path.join(current, filename)
            with open(path, encoding='utf-8') as handle:
                source = handle.read()
            try:
                compile(source, path, 'exec')
            except SyntaxError as exc:
                fail('%s does not compile: %s' % (os.path.relpath(path, ROOT), exc))


def main():
    for addon_id in ADDONS:
        check_addon_xml(addon_id)
        check_assets(addon_id)

    defined = check_translations()
    if defined:
        check_code_strings(defined)
        check_settings(defined)
    check_python_compiles()

    if problems:
        print('%d problem(s) found:' % len(problems))
        for problem in problems:
            print('  - %s' % problem)
        return 1
    print('All checks passed.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
