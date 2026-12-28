"""Check the actual shell dispatch without allocating a device."""
import os
from pathlib import Path
import subprocess
import unittest


class SchedulerJobTest(unittest.TestCase):
    def config(self, policy, *args):
        path = Path(__file__).parents[1] / "scripts/scheduler-behavior.sbatch"
        script = path.read_text().split('mkdir -p "$project"')[0]
        script += '\nprintf "%s\\n" "$dest" "$max_model_len" "$request_max_tokens" "$fit_args" "$image_limit" "$ordinal_filter"'
        return subprocess.run(["bash", "-c", script, "test", policy, *args], text=True,
                              capture_output=True, env={**os.environ, "SLURM_JOB_ID": "999",
                                                        "SLURM_STEP_ID": "0"})

    def test_recovery_is_isolated_and_keeps_original_config(self):
        proc = self.config("pear-dflash-7", "5")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        dest, context, request_tokens, fit_args, images, ordinal = proc.stdout.splitlines()
        self.assertTrue(dest.endswith("/pear-dflash-7/999"))
        self.assertEqual((context, request_tokens, fit_args, images, ordinal),
                         ("32768", "16000", "--fit-context", "100", "5"))

    def test_reject_unknown_ordinal(self):
        self.assertEqual(self.config("pear-native", "41").returncode, 2)
