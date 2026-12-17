#!/usr/bin/env python3
# Copyright 2020 The Emscripten Authors.  All rights reserved.
# Emscripten is available under two separate licenses, the MIT license and the
# University of Illinois/NCSA Open Source License.  Both these licenses can be
# found in the LICENSE file.

"""Tool for creating/maintaining the python launcher scripts for emscripten tools.

Generate shell, batch, and PowerShell launchers from the Python launcher templates.
The .NET distribution uses only script launchers and does not ship pylauncher.exe.
"""

import argparse
import os
import stat
import sys

__scriptdir__ = os.path.dirname(os.path.abspath(__file__))
__rootdir__ = os.path.dirname(os.path.dirname(__scriptdir__))

compiler_entry_points = '''
emcc
em++
'''.split()

entry_points = '''
emar
embuilder
emcmake
em-config
emconfigure
emmake
emranlib
emsize
emprofile
emdwp
emnm
emstrip
emsymbolizer
emscan-deps
empath-split
tools/file_packager
tools/webidl_binder
'''.split()


# For some tools the entry point doesn't live alongside the python
# script.
entry_remap = {
  'emprofile': 'tools/emprofile',
  'emdwp': 'tools/emdwp',
  'emnm': 'tools/emnm',
  'emsymbolizer': 'tools/emsymbolizer',
  'empath-split': 'tools/empath-split',
}


def make_executable(filename):
  old_mode = stat.S_IMODE(os.stat(filename).st_mode)
  os.chmod(filename, old_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def maybe_remove(filename):
  if os.path.lexists(filename):
    os.remove(filename)


def read_file(filename):
  with open(filename, encoding='utf-8') as f:
    return f.read()


def write_file(filename, content, newline='\n'):
  maybe_remove(filename)
  with open(filename, 'w', encoding='utf-8', newline=newline) as f:
    f.write(content)


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--all', action='store_true', dest='all_platforms',
    help='Generate entry points for both Unix and Windows platforms',
  )
  parser.add_argument('--target-dir', default=__rootdir__,
    help='Directory in which to generate entry points (default: emscripten root)',
  )
  args = parser.parse_args()

  target_dir = os.path.abspath(args.target_dir)
  is_windows = sys.platform.startswith('win')
  is_msys2 = 'MSYSTEM' in os.environ
  do_unix = args.all_platforms or not is_windows or is_msys2
  do_windows = args.all_platforms or is_windows

  def generate_entry_points(cmd, path):
    sh_file = read_file(path + '.sh')
    bat_file = read_file(path + '.bat')
    ps1_file = read_file(path + '.ps1')

    for entry_point in cmd:
      launcher = os.path.join(target_dir, entry_point)
      os.makedirs(os.path.dirname(launcher), exist_ok=True)
      remap = entry_remap.get(entry_point)
      if do_unix:
        sh_data = sh_file
        if remap:
          sh_data = sh_data.replace('"$0.py"', '"$(dirname "$0")/' + remap + '.py"')
        write_file(launcher, sh_data)
        make_executable(launcher)

      if do_windows:
        maybe_remove(launcher + '.exe')
        bat_data = bat_file
        ps1_data = ps1_file
        if remap:
          bat_data = bat_data.replace('%~n0.py', remap.replace('/', '\\') + '.py')
          ps1_data = ps1_data.replace(r"$MyInvocation.MyCommand.Path -replace '\.ps1$', '.py'", fr'"$PSScriptRoot/{remap}.py"')
        write_file(launcher + '.bat', bat_data, newline='\r\n')
        write_file(launcher + '.ps1', ps1_data)

  generate_entry_points(entry_points, os.path.join(__scriptdir__, 'run_python'))
  generate_entry_points(compiler_entry_points, os.path.join(__scriptdir__, 'run_python_compiler'))


if __name__ == '__main__':
  sys.exit(main())
