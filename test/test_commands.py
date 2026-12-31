import os
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path

from ccdgen.__main__ import parse_compile_commands


class CompileCommandTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        self.project = Path(tmp.name, 'my project')
        self.project.mkdir()
        os.chdir(self.project)
        self.project = Path.cwd()

    def check_command(self, line, source, expected):
        entry, = parse_compile_commands(line, 'gcc', ['.c'])
        self.assertEqual(entry['directory'], str((self.project / source).parent))
        self.assertEqual(entry['file'], Path(source).name)
        if os.name == 'nt':
            self.assertEqual(entry['command'], subprocess.list2cmdline(expected))
        else:
            self.assertEqual(shlex.split(entry['command']), expected)

    def test_project_path_with_spaces(self):
        self.check_command(
            'gcc -c -Isrc/foo src/test.c -o build/test.o', 'src/test.c',
            ['gcc', '-c', '-I' + str(self.project / 'src/foo'),
             str(self.project / 'src/test.c'), '-o', 'build/test.o'])

    def test_quoted_source_and_include_directories(self):
        self.check_command(
            'gcc -I"inc one" -I "inc two" -c "src/my file.c" -o "build/my file.o"',
            'src/my file.c',
            ['gcc', '-I' + str(self.project / 'inc one'), '-I',
             str(self.project / 'inc two'), '-c', str(self.project / 'src/my file.c'),
             '-o', 'build/my file.o'])

    def test_only_path_arguments_are_replaced(self):
        self.check_command(
            'gcc -DNAME=test.c.bak -c test.c -Iinc', 'test.c',
            ['gcc', '-DNAME=test.c.bak', '-c', str(self.project / 'test.c'),
             '-I' + str(self.project / 'inc')])

    def test_escaped_quotes_in_definitions(self):
        self.check_command(
            r'gcc -DNAME=\"test\" -c test.c', 'test.c',
            ['gcc', '-DNAME="test"', '-c', str(self.project / 'test.c')])

    def test_detect_quoted_compiler_path(self):
        entries = parse_compile_commands(
            '"tool chain/gcc" -c first.c\n"tool chain/gcc" -c second.c',
            None, ['.c'])
        self.assertEqual([entry['file'] for entry in entries], ['first.c', 'second.c'])
