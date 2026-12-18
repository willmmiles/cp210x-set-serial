#!/usr/bin/env python3
"""Read-only probe of Silicon Labs CP210x devices via usbdevfs control transfers."""
import array, ctypes, fcntl, glob, os

USBDEVFS_CONTROL = 0xC0185500  # _IOWR('U', 0, struct usbdevfs_ctrltransfer), 64-bit layout

class CtrlTransfer(ctypes.Structure):
    _fields_ = [("bRequestType", ctypes.c_uint8), ("bRequest", ctypes.c_uint8),
                ("wValue", ctypes.c_uint16), ("wIndex", ctypes.c_uint16),
                ("wLength", ctypes.c_uint16), ("timeout", ctypes.c_uint32),
                ("data", ctypes.c_void_p)]

def control_in(fd, reqtype, req, value, index, length):
    buf = ctypes.create_string_buffer(length)
    ct = CtrlTransfer(reqtype, req, value, index, length, 1000, ctypes.cast(buf, ctypes.c_void_p))
    n = fcntl.ioctl(fd, USBDEVFS_CONTROL, ct)
    return buf.raw[:n]

def string_desc(fd, idx):
    if not idx:
        return None
    raw = control_in(fd, 0x80, 0x06, 0x0300 | idx, 0x0409, 255)  # GET_DESCRIPTOR(STRING)
    return raw[2:raw[0]].decode("utf-16-le")

def sysfs(dev, name):
    try:
        return open(os.path.join(dev, name)).read().strip()
    except OSError:
        return None

for dev in glob.glob("/sys/bus/usb/devices/*"):
    if sysfs(dev, "idVendor") != "10c4":
        continue
    bus, num = int(sysfs(dev, "busnum")), int(sysfs(dev, "devnum"))
    node = f"/dev/bus/usb/{bus:03d}/{num:03d}"
    print(f"{node}  10c4:{sysfs(dev, 'idProduct')}  sysfs serial={sysfs(dev, 'serial')!r}")
    fd = os.open(node, os.O_RDWR)
    try:
        dd = control_in(fd, 0x80, 0x06, 0x0100, 0, 18)  # device descriptor
        print(f"  iSerialNumber={dd[16]}  serial string (from device) = {string_desc(fd, dd[16])!r}")
        # Vendor request 0xFF / 0x370B = get part number (read-only)
        pn = control_in(fd, 0xC0, 0xFF, 0x370B, 0, 1)
        names = {1: "CP2101", 2: "CP2102", 3: "CP2103", 4: "CP2104", 5: "CP2105", 0x20: "CP2102N-QFN28",
                 0x21: "CP2102N-QFN24", 0x22: "CP2102N-QFN20", 8: "CP2108", 9: "CP2109"}
        print(f"  vendor GET_PARTNUM -> 0x{pn[0]:02x} ({names.get(pn[0], 'unknown')})")
    except OSError as e:
        print(f"  control transfer failed: {e}")
    finally:
        os.close(fd)
