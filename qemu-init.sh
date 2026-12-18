#!/bin/sh

# `insmod` and `rmmod` print a message when they fail, which `check-log.py` rejects, and the script
# goes on, so that the guest still reboots (and QEMU exits) instead of leaving `/init`, which would
# panic. There is nothing to add to their messages from here: the BusyBox of the container has no
# `echo`, and its `rmmod` exits with 0 even if it fails.
#
# Keep one command per line: the CI deletes the lines of the modules that a job does not have.

busybox insmod rust_print.ko
busybox  rmmod rust_print.ko

busybox insmod rust_out_of_tree.ko
busybox  rmmod rust_out_of_tree.ko

busybox reboot -f
