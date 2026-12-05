"""W8 of the c04-redesign plan: the STOP and CONT scripts of the C04 phase C1 pause run under bash against a real child process.

The scripts are the module constants of consumer_repeat.py, the text that the workflow sends into the subject's container. Linux only: they read /proc.
"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
SPEC = importlib.util.spec_from_file_location('consumer_repeat_pause_scripts', REPO / 'infra/scripts/phase/consumer_repeat.py')
consumer_repeat = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(consumer_repeat)


def state(pid):
    """The process state letter from /proc/<pid>/stat: the field after the parenthesised program name."""
    text = Path(f'/proc/{pid}/stat').read_text()
    return text[text.rindex(')') + 2]


def settle(pid, wanted, seconds=5.0):
    """The state of pid once it differs from, or equals, wanted: signals are delivered asynchronously, so poll briefly."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if wanted(state(pid)):
            break
        time.sleep(0.02)
    return state(pid)


@unittest.skipUnless(sys.platform.startswith('linux'), 'needs /proc')
class C04PauseScriptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.children = []
        self.addCleanup(self.reap)

    def reap(self):
        for child in self.children:
            child.kill()
            child.wait()

    def child(self, program='Parchwell.Enrichment'):
        """A real process whose program basename is `program`: a copy of sleep, run with its path as the first command line field."""
        directory = Path(tempfile.mkdtemp(dir=self.temp.name))
        executable = directory / program
        shutil.copy('/bin/sleep', executable)
        child = subprocess.Popen([str(executable), '120'])
        self.children.append(child)
        self.wait_for_exec(child, program)
        return child

    def dotnet_child(self, library='/app/Parchwell.Enrichment.dll', program='dotnet'):
        """A real process launched the way the published image launches the worker: first field `program`, second field `library`.

        GNU tail given a missing file and -F keeps retrying, so it stays alive with exactly that command line.
        """
        directory = Path(tempfile.mkdtemp(dir=self.temp.name))
        executable = directory / program
        shutil.copy(shutil.which('tail'), executable)
        child = subprocess.Popen([str(executable), library, '-F'], stderr=subprocess.DEVNULL)
        self.children.append(child)
        self.wait_for_exec(child, program)
        fields = Path(f'/proc/{child.pid}/cmdline').read_bytes().split(b'\0')
        self.assertEqual(library, fields[1].decode())
        return child

    def wait_for_exec(self, child, program):
        deadline = time.monotonic() + 5
        while Path(f'/proc/{child.pid}/cmdline').read_bytes().split(b'\0')[0].decode().rsplit('/', 1)[-1] != program:
            self.assertLess(time.monotonic(), deadline)  # the fork has not yet exec'd
            time.sleep(0.01)

    @staticmethod
    def bash(script, *arguments):
        return subprocess.run(['bash', '-c', script, *(['_', *arguments] if arguments else [])], capture_output=True, text=True, timeout=30)

    def test_c04_pause_scripts_against_a_real_process(self):
        child = self.child()
        before = time.time()
        stopped = self.bash(consumer_repeat.STOP_SCRIPT)
        after = time.time()
        self.assertEqual(0, stopped.returncode, stopped.stderr)
        lines = stopped.stdout.split('\n')
        self.assertEqual(str(child.pid), lines[0])
        pod_time = float(lines[1])
        self.assertTrue(before - 5 <= pod_time <= after + 5, (before, pod_time, after))
        self.assertEqual('', lines[2])
        self.assertEqual(3, len(lines))
        self.assertEqual('T', settle(child.pid, lambda letter: letter == 'T'))
        resumed = self.bash(consumer_repeat.CONT_SCRIPT, str(child.pid))
        self.assertEqual(0, resumed.returncode, resumed.stderr)
        self.assertTrue(before - 5 <= float(resumed.stdout.split('\n')[0]) <= time.time() + 5)
        self.assertNotEqual('T', settle(child.pid, lambda letter: letter != 'T'))

    def test_c04_pause_scripts_against_a_process_launched_as_the_image_launches_the_worker(self):
        child = self.dotnet_child()
        stopped = self.bash(consumer_repeat.STOP_SCRIPT)
        self.assertEqual(0, stopped.returncode, stopped.stderr)
        self.assertEqual(str(child.pid), stopped.stdout.split('\n')[0])
        self.assertEqual('T', settle(child.pid, lambda letter: letter == 'T'))
        resumed = self.bash(consumer_repeat.CONT_SCRIPT, str(child.pid))
        self.assertEqual(0, resumed.returncode, resumed.stderr)
        self.assertNotEqual('T', settle(child.pid, lambda letter: letter != 'T'))

    def test_a_dotnet_process_with_another_second_field_does_not_match(self):
        for library in ('/app/Other.dll', '/app/Parchwell.Enrichment.dll.bak', 'Parchwell.Enrichment.dll', '/x/app/Parchwell.Enrichment.dll'):
            with self.subTest(library=library):
                other = self.dotnet_child(library)
                stopped = self.bash(consumer_repeat.STOP_SCRIPT)
                self.assertEqual((3, ''), (stopped.returncode, stopped.stdout))
                self.assertNotEqual('T', state(other.pid))
                resumed = self.bash(consumer_repeat.CONT_SCRIPT, str(other.pid))
                self.assertEqual((3, ''), (resumed.returncode, resumed.stdout))

    def test_another_program_with_the_worker_library_as_second_field_does_not_match(self):
        other = self.dotnet_child(program='notdotnet')
        self.assertEqual(3, self.bash(consumer_repeat.STOP_SCRIPT).returncode)
        self.assertEqual(3, self.bash(consumer_repeat.CONT_SCRIPT, str(other.pid)).returncode)

    def test_stop_with_both_launch_forms_present_exits_3_and_stops_neither(self):
        first, second = self.child(), self.dotnet_child()
        stopped = self.bash(consumer_repeat.STOP_SCRIPT)
        self.assertEqual((3, ''), (stopped.returncode, stopped.stdout))
        time.sleep(0.2)
        self.assertEqual(('S', 'S'), (state(first.pid), state(second.pid)))

    def test_stop_with_no_matching_process_exits_3(self):
        other = self.child('some-other-program')
        stopped = self.bash(consumer_repeat.STOP_SCRIPT)
        self.assertEqual((3, ''), (stopped.returncode, stopped.stdout))
        self.assertNotEqual('T', state(other.pid))

    def test_stop_with_two_matching_processes_exits_3_and_stops_neither(self):
        first, second = self.child(), self.child()
        stopped = self.bash(consumer_repeat.STOP_SCRIPT)
        self.assertEqual(3, stopped.returncode)
        self.assertEqual('', stopped.stdout)
        time.sleep(0.2)  # a stop that wrongly happened would be visible by now
        self.assertEqual(('S', 'S'), (state(first.pid), state(second.pid)))

    def test_cont_with_the_pid_of_another_program_exits_3(self):
        resumed = self.bash(consumer_repeat.CONT_SCRIPT, str(os.getpid()))
        self.assertEqual((3, ''), (resumed.returncode, resumed.stdout))

    def test_cont_with_a_pid_that_does_not_exist_exits_3(self):
        child = self.child()
        pid = child.pid
        child.kill()
        child.wait()
        self.assertEqual(3, self.bash(consumer_repeat.CONT_SCRIPT, str(pid)).returncode)

    def test_cont_any_script_resumes_the_one_matching_process(self):
        child = self.child()
        self.assertEqual(0, self.bash(consumer_repeat.STOP_SCRIPT).returncode)
        self.assertEqual('T', settle(child.pid, lambda letter: letter == 'T'))
        resumed = self.bash(consumer_repeat.CONT_ANY_SCRIPT)
        self.assertEqual(0, resumed.returncode, resumed.stderr)
        self.assertEqual(str(child.pid), resumed.stdout.split('\n')[0])
        self.assertNotEqual('T', settle(child.pid, lambda letter: letter != 'T'))


if __name__ == '__main__':
    unittest.main()
