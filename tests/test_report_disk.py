import os
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'deployment'))
from api.verify import on_disk


class ReportStorage(unittest.TestCase):
    @patch.dict(os.environ, ARCHIL_DISK_ID='sample')
    def test_sync_readback_and_mismatch(self):
        sdk = Mock()
        client = sdk.Archil.return_value
        disk = client.disks.get.return_value
        objects = {}
        disk.put_object.side_effect = lambda key, body, **kw: objects.update({key: body})
        disk.get_object.side_effect = objects.__getitem__
        identifier = 'a' * 32
        with patch.dict(sys.modules, archil=sdk):
            report = on_disk(identifier, {'seconds': 45})
            self.assertEqual(report['report_id'], identifier)
            self.assertEqual(on_disk(identifier), report)
            disk.get_object.side_effect = lambda key: b'{}'
            with self.assertRaises(RuntimeError):
                on_disk(identifier, {'seconds': 30})
            self.assertEqual(client.close.call_count, 3)
