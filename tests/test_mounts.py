import importlib
import sys
import types
import unittest
from unittest.mock import Mock, patch
from collections import namedtuple

# No real monitor or D-Bus initialized by these synthetic tests.
sys.modules.setdefault("pyudev", types.ModuleType("pyudev"))
fake_notify = types.ModuleType("notify2")
fake_notify.init = Mock()
fake_notify.Notification = Mock()
fake_notify.URGENCY_NORMAL = 1
sys.modules.setdefault("notify2", fake_notify)
import usb_monitor
import usbinfo

Part = namedtuple("Part", "device mountpoint fstype")
Usage = namedtuple("Usage", "total used free percent")
GIB = 1024 ** 3

class Device(dict):
    device_node = "/dev/sdb1"
    action = "add"

class MountTests(unittest.TestCase):
    def test_usb_does_not_report_sdb10_for_sdb1(self):
        with patch("time.sleep"), patch("psutil.disk_partitions", return_value=[Part("/dev/sdb10", "/media/wrong", "ext4")]), patch("psutil.disk_usage") as usage, patch.object(usb_monitor, "send_notification"):
            usb_monitor.handle_usb_event(Device(ID_BUS="usb"))
            usage.assert_not_called()

    def test_general_does_not_report_sdb10_for_sdb1(self):
        with patch("time.sleep"), patch("psutil.disk_partitions", return_value=[Part("/dev/sdb10", "/media/wrong", "ext4")]), patch("psutil.disk_usage") as usage:
            usbinfo.handle_mount("/dev/sdb1")
            usage.assert_not_called()

    def test_missing_device_node_is_ignored(self):
        d = Device(ID_BUS="usb")
        d.device_node = None
        with patch("time.sleep"), patch("psutil.disk_partitions", return_value=[Part("/dev/sdb1", "/media/a", "ext4")]), patch.object(usb_monitor, "send_notification") as notify:
            usb_monitor.handle_usb_event(d)
            notify.assert_not_called()

    def test_shared_capacity_rechecks_mount_identity(self):
        from usb_common import read_capacity
        part = Part("/dev/sdb1", "/media/a", "ext4")
        with patch("psutil.disk_partitions", return_value=[part]), patch("usb_common.mount_identity", side_effect=[("42",), ("43",)]), patch("psutil.disk_usage", return_value=Usage(100*GIB, 30*GIB, 60*GIB, 33.3)):
            self.assertIsNone(read_capacity("/dev/sdb1"))

    def test_shared_capacity_preserves_free_value(self):
        from usb_common import read_capacity
        part = Part("/dev/sdb1", "/media/a", "ext4")
        usage = Usage(100*GIB, 30*GIB, 60*GIB, 33.3)
        with patch("psutil.disk_partitions", return_value=[part]), patch("usb_common.mount_identity", return_value=("42",)), patch("psutil.disk_usage", return_value=usage):
            self.assertEqual(read_capacity("/dev/sdb1"), (part, usage))

if __name__ == "__main__":
    unittest.main()
