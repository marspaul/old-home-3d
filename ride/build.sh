#!/bin/zsh
cd "${0:A:h}"
/Applications/Blender.app/Contents/MacOS/Blender -b home.blend --python-exit-code 1 --python scene.py || exit 1
/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 check_reach.py
