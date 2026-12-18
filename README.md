# cp210x-set-serial

Two small Python scripts (Linux, standard library only) to read and set the USB serial number
string of Silicon Labs CP2101/CP2102/CP2103 USB-UART bridges.

Many boards ship with the default serial `0001`, so several of them collide on the same
`/dev/serial/by-id/` path. Giving each one a unique serial (for example the MAC of the
ESP32 it is attached to) gives each board a stable, unique `by-id` path.

## Usage

```sh
# list CP210x devices: USB node, serial, and part number
./cp210x_read.py

# set a new serial on one device, then reset it so the new descriptor is read
./cp210x_set_serial.py /dev/bus/usb/001/008 A0A3B3AA147C
```

Find the USB node for a tty with:

```sh
d=$(basename "$(readlink -f /sys/class/tty/ttyUSB0/device/../..)")
echo /dev/bus/usb/$(printf %03d "$(cat /sys/bus/usb/devices/$d/busnum)")/$(printf %03d "$(cat /sys/bus/usb/devices/$d/devnum)")
```

To use an ESP32's MAC as the serial: `esptool --port /dev/ttyUSB0 read_mac`, then strip the colons.

## Notes

- The scripts use `usbdevfs` ioctls directly; no pyusb/libusb needed. You need write access to the
  `/dev/bus/usb/...` node. The `cp210x` kernel driver can stay attached.
- The write is vendor request `0xFF` / `wValue 0x3704` with a full USB string descriptor as data,
  as in [DiUS/cp210x-cfg](https://github.com/DiUS/cp210x-cfg).
- `cp210x_set_serial.py` refuses parts other than CP2101/2/3 (CP2104/2105 have one-time-programmable
  memory). It only accepts 1-63 printable ASCII characters without commas, since Windows ignores
  serials containing commas or non-ASCII characters. Avoid `:` too: Windows Explorer handles it poorly.
- The configuration memory has limited write endurance, so don't rewrite it in a loop.
- Some clone chips may ignore the write; the script prints the old serial, and `cp210x_read.py`
  shows whether the new one took effect.
- Works through WSL2 + usbipd.
