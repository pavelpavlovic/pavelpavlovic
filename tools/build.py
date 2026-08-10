#!/usr/bin/env python3
"""Package the addons and generate a Kodi repository index under ``docs/``.

Output layout (which is also what GitHub Pages serves):

    docs/addons.xml                  concatenated addon.xml of every addon
    docs/addons.xml.md5              checksum Kodi uses to detect changes
    docs/<addon.id>/<id>-<ver>.zip   the installable packages
    docs/<addon.id>/addon.xml        metadata Kodi reads before downloading
    docs/<addon.id>/icon.png         artwork for the addon browser

Run ``python3 tools/build.py`` from the repository root.
"""

import hashlib
import os
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT = os.path.join(ROOT, 'docs')
ADDONS = ('plugin.video.webshare.cz', 'repository.webshare.cz')

# Never ship editor droppings or compiled bytecode inside an addon zip; Kodi's
# submission checks reject them and they only bloat the download.
EXCLUDE_DIRS = {'__pycache__', '.git', '.github', '.idea', '.pytest_cache'}
EXCLUDE_SUFFIXES = ('.pyc', '.pyo', '.orig', '.rej', '~')
EXCLUDE_NAMES = {'.DS_Store', 'Thumbs.db'}


def _keep(name):
    return name not in EXCLUDE_NAMES and not name.endswith(EXCLUDE_SUFFIXES)


def addon_version(addon_dir):
    tree = ET.parse(os.path.join(addon_dir, 'addon.xml'))
    return tree.getroot().get('version')


def build_zip(addon_id, destination):
    """Zip an addon with the addon-id directory as the single root entry."""
    addon_dir = os.path.join(ROOT, addon_id)
    version = addon_version(addon_dir)
    zip_path = os.path.join(destination, '%s-%s.zip' % (addon_id, version))

    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as archive:
        for current, dirs, files in os.walk(addon_dir):
            dirs[:] = sorted(d for d in dirs if d not in EXCLUDE_DIRS)
            for filename in sorted(files):
                if not _keep(filename):
                    continue
                absolute = os.path.join(current, filename)
                relative = os.path.relpath(absolute, addon_dir)
                archive.write(absolute, os.path.join(addon_id, relative))
    return version, zip_path


def build_index(addon_ids):
    """Concatenate every addon.xml into the repository's addons.xml."""
    root = ET.Element('addons')
    for addon_id in addon_ids:
        tree = ET.parse(os.path.join(ROOT, addon_id, 'addon.xml'))
        root.append(tree.getroot())

    index_path = os.path.join(OUTPUT, 'addons.xml')
    ET.ElementTree(root).write(index_path, encoding='UTF-8',
                               xml_declaration=True)

    with open(index_path, 'rb') as handle:
        digest = hashlib.md5(handle.read()).hexdigest()
    with open(index_path + '.md5', 'w', encoding='utf-8') as handle:
        handle.write(digest)
    return index_path, digest


def main():
    if os.path.isdir(OUTPUT):
        shutil.rmtree(OUTPUT)
    os.makedirs(OUTPUT)

    for addon_id in ADDONS:
        destination = os.path.join(OUTPUT, addon_id)
        os.makedirs(destination)

        version, zip_path = build_zip(addon_id, destination)
        shutil.copy(os.path.join(ROOT, addon_id, 'addon.xml'),
                    os.path.join(destination, 'addon.xml'))
        for asset in ('icon.png', 'fanart.png'):
            source = os.path.join(ROOT, addon_id, 'resources', asset)
            if os.path.exists(source):
                shutil.copy(source, os.path.join(destination, asset))
        print('%-30s %-8s %6.1f kB' % (addon_id, version,
                                       os.path.getsize(zip_path) / 1024.0))

    index_path, digest = build_index(ADDONS)
    print('%-30s %s' % (os.path.relpath(index_path, ROOT), digest))

    # Stops GitHub Pages from running the output through Jekyll, which would
    # otherwise hide any directory whose name starts with an underscore.
    open(os.path.join(OUTPUT, '.nojekyll'), 'w', encoding='utf-8').close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
