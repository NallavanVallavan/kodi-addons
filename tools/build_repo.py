#!/usr/bin/env python3
"""Build the Kodi repository: repo/addons.xml, repo/addons.xml.md5 and repo/zips/<id>/<id>-<version>.zip.

Every top-level folder that contains an addon.xml is packaged. Run from anywhere: python tools/build_repo.py
"""
import hashlib
import os
import re
import shutil
import zipfile
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'repo')
SKIP = {'__pycache__', '.git'}


def addon_dirs():
    for d in sorted(os.listdir(ROOT)):
        if os.path.isfile(os.path.join(ROOT, d, 'addon.xml')):
            yield d


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    parts = []
    for d in addon_dirs():
        src = os.path.join(ROOT, d)
        xml = open(os.path.join(src, 'addon.xml'), encoding='utf-8').read()
        root = ET.fromstring(xml)
        aid, ver = root.get('id'), root.get('version')
        assert aid == d, '%s: folder name must equal addon id (%s)' % (d, aid)
        parts.append(re.sub(r'^<\?xml[^>]*\?>\s*', '', xml).strip())
        zdir = os.path.join(OUT, 'zips', aid)
        os.makedirs(zdir)
        with zipfile.ZipFile(os.path.join(zdir, '%s-%s.zip' % (aid, ver)), 'w', zipfile.ZIP_DEFLATED) as z:
            for base, dirs, files in os.walk(src):
                dirs[:] = [x for x in dirs if x not in SKIP]
                for f in files:
                    p = os.path.join(base, f)
                    z.write(p, os.path.join(aid, os.path.relpath(p, src)).replace(os.sep, '/'))
        for extra in ('icon.png', 'fanart.jpg'):  # let Kodi show art in the repo browser
            for cand in (os.path.join(src, extra), os.path.join(src, 'resources', extra)):
                if os.path.isfile(cand):
                    shutil.copy(cand, os.path.join(zdir, extra))
        print('packaged %s %s' % (aid, ver))
    data = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n%s\n</addons>\n' % '\n'.join(parts)
    with open(os.path.join(OUT, 'addons.xml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(data)
    with open(os.path.join(OUT, 'addons.xml.md5'), 'w') as f:
        f.write(hashlib.md5(data.encode('utf-8')).hexdigest())


if __name__ == '__main__':
    main()
