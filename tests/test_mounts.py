import unittest
from unittest.mock import Mock, patch
from collections import namedtuple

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
        from usb_common import EventLoop
        with patch("psutil.disk_partitions", return_value=[Part("/dev/sdb10", "/media/wrong", "ext4")]), patch("psutil.disk_usage") as usage:
            loop = EventLoop(usb_only=True, notifier=Mock())
            loop.handle_event(Device(ID_BUS="usb"))
            loop.tick()
            usage.assert_not_called()

    def test_general_does_not_report_sdb10_for_sdb1(self):
        from usb_common import EventLoop
        with patch("psutil.disk_partitions", return_value=[Part("/dev/sdb10", "/media/wrong", "ext4")]), patch("psutil.disk_usage") as usage:
            loop = EventLoop(usb_only=False, notifier=Mock())
            loop.handle_event(Device())
            loop.tick()
            usage.assert_not_called()

    def test_missing_device_node_is_ignored(self):
        from usb_common import EventLoop
        d = Device(ID_BUS="usb")
        d.device_node = None
        notifier = Mock()
        loop = EventLoop(notifier=notifier)
        loop.handle_event(d)
        loop.tick()
        notifier.send.assert_not_called()
        self.assertFalse(loop.pending)

    def test_entrypoints_select_correct_scope(self):
        with patch.object(usb_monitor, "monitor_storage") as monitor:
            usb_monitor.main()
            monitor.assert_called_once_with(usb_only=True)
        with patch.object(usbinfo, "monitor_storage") as monitor:
            usbinfo.main()
            monitor.assert_called_once_with(usb_only=False)

    def test_shared_capacity_rechecks_mount_identity(self):
        from usb_common import read_capacity
        part = Part("/dev/sdb1", "/media/a", "ext4")
        with patch("psutil.disk_partitions", return_value=[part]), patch("usb_common.mount_identity", side_effect=[("42",), ("43",)]), patch("psutil.disk_usage", return_value=Usage(100*GIB, 30*GIB, 60*GIB, 33.3)):
            self.assertIsNone(read_capacity("/dev/sdb1"))

    def test_mount_disappears_during_usage(self):
        from usb_common import read_capacity
        part = Part("/dev/sdb1", "/media/a", "ext4")
        with patch("psutil.disk_partitions", return_value=[part]), patch("usb_common.mount_identity", side_effect=[("42",), None]), patch("psutil.disk_usage", return_value=Usage(900*GIB, 30*GIB, 870*GIB, 3.3)):
            self.assertIsNone(read_capacity("/dev/sdb1"))

    def test_mountinfo_decode_and_stacked_mounts(self):
        from unittest.mock import mock_open
        from usb_common import mount_identity
        part = Part("/dev/sdb1", "/media/My USB", "ext4")
        line = r"42 1 8:17 / /media/My\040USB rw - ext4 /dev/sdb1 rw" + "\n"
        with patch("builtins.open", mock_open(read_data=line)):
            self.assertEqual(mount_identity(part)[0], "42")
        with patch("builtins.open", mock_open(read_data=line+line.replace("42 ", "43 ", 1))):
            self.assertIsNone(mount_identity(part))

    def test_inaccessible_mount_does_not_hide_other_exact_mount(self):
        from usb_common import read_capacity
        a=Part("/dev/sdb1","/media/locked","ext4")
        b=Part("/dev/sdb1","/media/readable","ext4")
        usage=Usage(100*GIB,30*GIB,60*GIB,33.3)
        with patch("psutil.disk_partitions",return_value=[a,b]), patch("usb_common.mount_identity",side_effect=lambda part:(part.mountpoint,)), patch("psutil.disk_usage",side_effect=[PermissionError("locked"),usage]):
            self.assertEqual(read_capacity("/dev/sdb1"),(b,usage))

    def test_shared_capacity_preserves_free_value(self):
        from usb_common import read_capacity
        part = Part("/dev/sdb1", "/media/a", "ext4")
        usage = Usage(100*GIB, 30*GIB, 60*GIB, 33.3)
        with patch("psutil.disk_partitions", return_value=[part]), patch("usb_common.mount_identity", return_value=("42",)), patch("psutil.disk_usage", return_value=usage):
            self.assertEqual(read_capacity("/dev/sdb1"), (part, usage))

if __name__ == "__main__":
    unittest.main()
