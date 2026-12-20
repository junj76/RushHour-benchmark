import unittest

from compare_runs import key_order


class CsvOrderTests(unittest.TestCase):
    def test_sparse_runs_keep_template_columns_before_extra_metrics(self):
        runs = [("zswap", {"new.metric": "1", "config.appCount": "12"})]
        keys = key_order(runs, include_missing=True)
        self.assertEqual(len(keys), 89)
        self.assertEqual(keys[13:21], [
            "config.swapLabel", "config.workload", "config.appCount",
            "config.zramDisksizeMiB", "config.zramDisksizeBytes",
            "config.zramMemLimitMiB", "config.zramMemLimitBytes",
            "config.zramBackingAction",
        ])
        self.assertEqual(keys[-3:], [
            "swap.flashDeviceReadKb", "swap.flashDeviceWriteKb", "new.metric",
        ])
