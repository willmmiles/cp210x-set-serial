#!/usr/bin/env python3
"""Set a CP210x serial string. Usage: cp210x_set_serial.py /dev/bus/usb/BBB/DDD NEW_SERIAL
Request format follows DiUS/cp210x-cfg: vendor OUT 0xFF/0x3704, data = full USB string descriptor."""
import ctypes, fcntl, os, sys

USBDEVFS_CONTROL = 0xC0185500  # _IOWR('U', 0, struct usbdevfs_ctrltransfer), 64-bit
USBDEVFS_RESET = 0x5514        # _IO('U', 20)

class CtrlTransfer(ctypes.Structure):
    _fields_ = [("bRequestType", ctypes.c_uint8), ("bRequest", ctypes.c_uint8),
                ("wValue", ctypes.c_uint16), ("wIndex", ctypes.c_uint16),
                ("wLength", ctypes.c_uint16), ("timeout", ctypes.c_uint32),
                ("data", ctypes.c_void_p)]

def control(fd, reqtype, req, value, index, data_or_len):
    if isinstance(data_or_len, int):
        buf, n = ctypes.create_string_buffer(data_or_len), data_or_len
    else:
        buf, n = ctypes.create_string_buffer(bytes(data_or_len), len(data_or_len)), len(data_or_len)
    ct = CtrlTransfer(reqtype, req, value, index, n, 1000, ctypes.cast(buf, ctypes.c_void_p))
    got = fcntl.ioctl(fd, USBDEVFS_CONTROL, ct)
    return buf.raw[:got]

def read_serial(fd):
    idx = control(fd, 0x80, 0x06, 0x0100, 0, 18)[16]
    raw = control(fd, 0x80, 0x06, 0x0300 | idx, 0x0409, 255)
    return raw[2:raw[0]].decode("utf-16-le")

node, serial = sys.argv[1], sys.argv[2]
if not serial.isascii() or not serial.isprintable() or "," in serial or not 0 < len(serial) <= 63:
    sys.exit("serial must be 1-63 printable ASCII characters, no comma")

fd = os.open(node, os.O_RDWR)
try:
    if control(fd, 0xC0, 0xFF, 0x370B, 0, 1)[0] not in (1, 2, 3):
        sys.exit("not a CP2101/2102/2103 - refusing")
    print(f"current serial: {read_serial(fd)!r}")
    desc = bytes([len(serial) * 2 + 2, 0x03]) + serial.encode("utf-16-le")
    control(fd, 0x40, 0xFF, 0x3704, 0, desc)
    print(f"wrote {serial!r}; resetting device")
    try:
        fcntl.ioctl(fd, USBDEVFS_RESET, 0)
    except OSError as e:
        if e.errno != 19:  # ENODEV: changed descriptor makes the kernel re-enumerate it as a new device
            raise
finally:
    os.close(fd)
