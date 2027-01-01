import unittest
from unittest.mock import Mock, patch
from test_mounts import Device, Part, Usage, GIB
import usb_common

class Event(Device):
    def __init__(self, node, action="add", bus="usb", seq=1, path=None, **attrs):
        super().__init__(**attrs)
        self.device_node = node
        self.action = action
        self.sys_path = path or "/sys/test/" + str(node)
        self.sequence_number = seq
        if bus is not None:
            self["ID_BUS"] = bus

PART = Part("/dev/sdb1", "/media/a", "ext4")
USAGE = Usage(100*GIB, 30*GIB, 60*GIB, 33.3)

class Events(unittest.TestCase):
    def setup_loop(self, usb_only=True):
        self.now = 0
        self.notifier = Mock()
        self.read = Mock(return_value=None)
        return usb_common.EventLoop(usb_only=usb_only, notifier=self.notifier, clock=lambda: self.now, reader=self.read)

    def tick(self, loop, now):
        self.now = now
        loop.tick()

    def test_idle_before_first_add_does_not_stop_monitor(self):
        import usb_monitor
        monitor = Mock()
        event = Event("/dev/sdb1")
        monitor.poll.side_effect = [None, event, None, KeyboardInterrupt]
        loop = Mock()
        usb_common.run_monitor(monitor, loop)
        loop.handle_event.assert_called_once_with(event)
        self.assertGreaterEqual(loop.tick.call_count, 2)
        loop.close.assert_called_once()

    def test_event_backlog_still_maintains_notification_children(self):
        monitor=Mock()
        monitor.poll.side_effect=[Event("/dev/sdb1",seq=i) for i in range(1,67)]+[KeyboardInterrupt]
        loop=Mock()
        usb_common.run_monitor(monitor,loop)
        self.assertGreaterEqual(loop.notifier.tick.call_count,1)
        loop.close.assert_called_once()

    def test_two_devices_mount_out_of_order(self):
        loop = self.setup_loop()
        a, b = Event("/dev/sdb1", seq=10), Event("/dev/sdc1", seq=11)
        loop.handle_event(a)
        loop.handle_event(b)
        self.read.side_effect = lambda node: (Part(node, "/media/b", "ext4"), USAGE) if node == b.device_node else None
        self.tick(loop, 0)
        self.assertEqual(self.notifier.send.call_count, 1)
        self.assertIn("/dev/sdb1", loop.pending)
        self.read.return_value = (PART, USAGE)
        self.read.side_effect = None
        self.tick(loop, 1)
        self.assertEqual(self.notifier.send.call_count, 2)

    def test_late_mount_and_free_space_label(self):
        loop = self.setup_loop()
        loop.handle_event(Event("/dev/sdb1"))
        self.tick(loop, 0)
        self.tick(loop, 2)
        self.notifier.send.assert_not_called()
        self.read.return_value = (PART, USAGE)
        self.tick(loop, 3)
        args = self.notifier.send.call_args.args
        self.assertIn("60.0 GiB", args[2])
        self.assertIn("İsimsiz", args[1])
        self.assertEqual(self.notifier.send.call_count, 1)
        self.tick(loop, 4)
        self.assertEqual(self.notifier.send.call_count, 1)

    def test_remove_missing_bus_and_node_cancels_pending(self):
        loop = self.setup_loop()
        loop.handle_event(Event("/dev/sdb1", path="/sys/device", seq=10))
        self.tick(loop, 0)
        loop.handle_event(Event(None, "remove", bus=None, path="/sys/device", seq=11))
        self.read.return_value = (PART, USAGE)
        self.tick(loop, 3)
        self.notifier.send.assert_not_called()
        self.assertFalse(loop.pending)

    def test_old_remove_does_not_cancel_reused_node(self):
        loop = self.setup_loop()
        loop.handle_event(Event("/dev/sdb1", seq=10, ID_FS_LABEL="old"))
        loop.handle_event(Event("/dev/sdb1", seq=11, ID_FS_LABEL="new"))
        loop.handle_event(Event("/dev/sdb1", "remove", bus=None, seq=9))
        self.read.return_value = (PART, USAGE)
        self.tick(loop, 1)
        self.assertEqual(self.notifier.send.call_count, 1)
        self.assertIn("new", self.notifier.send.call_args.args[1])

    def test_remove_with_wrong_sys_path_does_not_cancel_reused_node(self):
        loop=self.setup_loop()
        loop.handle_event(Event("/dev/sdb1",path="/sys/current",seq=0))
        loop.handle_event(Event("/dev/sdb1","remove",path="/sys/previous",seq=0))
        self.read.return_value=(PART,USAGE)
        self.tick(loop,1)
        self.notifier.send.assert_called_once()

    def test_duplicate_without_sequence_does_not_notify_again(self):
        loop=self.setup_loop()
        event=Event("/dev/sdb1",path="/sys/current",seq=0)
        loop.handle_event(event)
        self.read.return_value=(PART,USAGE)
        self.tick(loop,0)
        loop.handle_event(event)
        self.tick(loop,1)
        self.assertEqual(self.notifier.send.call_count,1)

    def test_remove_queued_during_read_suppresses_stale_notification(self):
        loop = self.setup_loop()
        loop.handle_event(Event("/dev/sdb1", seq=10))
        self.read.return_value = (PART, USAGE)
        def refresh():
            loop.handle_event(Event("/dev/sdb1", "remove", bus=None, seq=11))
            return True
        loop.tick(refresh=refresh)
        self.notifier.send.assert_not_called()
        self.assertFalse(loop.pending)

    def test_readd_during_read_does_not_report_old_label(self):
        loop = self.setup_loop()
        loop.handle_event(Event("/dev/sdb1", seq=10, ID_FS_LABEL="old"))
        self.read.return_value = (PART, USAGE)
        def refresh():
            loop.handle_event(Event("/dev/sdb1", seq=11, ID_FS_LABEL="new"))
            return True
        loop.tick(refresh=refresh)
        self.notifier.send.assert_not_called()
        loop.tick()
        self.assertIn("new", self.notifier.send.call_args.args[1])

    def test_timeout_reports_unavailable_without_fake_capacity(self):
        loop = self.setup_loop()
        loop.handle_event(Event("/dev/sdb1"))
        self.tick(loop, 0)
        self.tick(loop, 6)
        self.assertEqual(self.notifier.send.call_count, 1)
        body = self.notifier.send.call_args.args[2]
        self.assertIn("doğrulanamadı", body)
        self.assertNotIn("GiB", body)
        self.tick(loop, 9)
        self.assertEqual(self.notifier.send.call_count, 1)

    def test_usb_filter_and_general_entry(self):
        event = Event("/dev/mmcblk0p1", bus="mmc")
        loop = self.setup_loop(True)
        loop.handle_event(event)
        self.assertFalse(loop.pending)
        loop = self.setup_loop(False)
        loop.handle_event(event)
        self.assertIn(event.device_node, loop.pending)

    def test_usb_partition_inherits_bus_from_ancestor_if_direct_property_missing(self):
        loop=self.setup_loop(True)
        event=Event("/dev/sdb1",bus=None)
        parent=Event("/dev/sdb",bus="usb")
        event.ancestors=[parent]
        loop.handle_event(event)
        self.assertIn(event.device_node,loop.pending)

    def test_missing_bus_without_usb_ancestor_does_not_guess(self):
        loop=self.setup_loop(True)
        event=Event("/dev/mmcblk0p1",bus=None)
        event.ancestors=[Event("/dev/mmcblk0",bus="mmc")]
        loop.handle_event(event)
        self.assertFalse(loop.pending)

    def test_notifier_fail_does_not_stop_events(self):
        loop = self.setup_loop()
        loop.handle_event(Event("/dev/sdb1"))
        self.read.return_value = (PART, USAGE)
        self.notifier.send.side_effect = [OSError("no D-Bus"), None]
        self.tick(loop, 0)
        loop.handle_event(Event("/dev/sdc1"))
        self.read.return_value = (Part("/dev/sdc1", "/media/b", "ext4"), USAGE)
        self.tick(loop, 1)
        self.assertEqual(self.notifier.send.call_count, 2)

class NotificationTests(unittest.TestCase):
    def test_hung_helper_does_not_block_next_notification(self):
        now = [0]
        hung, next_proc = Mock(), Mock()
        hung.poll.return_value = None
        next_proc.poll.return_value = 0
        with patch("usb_common.subprocess.Popen", side_effect=[hung, next_proc]) as popen, patch("usb_common.print"):
            sender = usb_common.Notifications(clock=lambda: now[0])
            sender.send("a", "first", "body")
            sender.send("b", "second", "body")
            self.assertEqual(popen.call_count, 2)
            now[0] = 4
            sender.tick()
            hung.kill.assert_called_once()
            sender.close()

    def test_failed_or_missing_notify_send_warns(self):
        failed = Mock()
        failed.poll.return_value = 1
        with patch("usb_common.subprocess.Popen", side_effect=[FileNotFoundError("notify-send"), failed]), patch("usb_common.print") as log:
            sender = usb_common.Notifications()
            sender.send("a", "first", "body")
            sender.send("b", "second", "body")
            sender.tick()
            self.assertGreaterEqual(log.call_count, 2)

if __name__ == "__main__":
    unittest.main()
