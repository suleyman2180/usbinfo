"""General block partition notifications for Linux desktop sessions."""
from usb_common import bytes_to_gib as format_bytes, monitor_storage


def main():
    monitor_storage(usb_only=False)


if __name__ == "__main__":
    main()
