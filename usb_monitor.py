"""USB block partition notifications for Linux desktop sessions."""
from usb_common import bytes_to_gib as bytes_to_gb, monitor_storage


def main():
    monitor_storage(usb_only=True)


if __name__ == "__main__":
    main()
