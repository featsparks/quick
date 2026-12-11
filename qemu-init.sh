#!/bin/sh

# A command that fails prints an error line, which `check-log.py` rejects, and the script goes on,
# so that the guest still reboots (and QEMU exits) instead of leaving `/init`, which would panic
# and hang until the job times out. Keep one command per line: the CI deletes the lines of the
# modules that a job does not have.

busybox insmod rust_print.ko       || echo 'qemu-init: error: insmod rust_print.ko failed'
busybox  rmmod rust_print.ko       || echo 'qemu-init: error: rmmod rust_print.ko failed'

busybox insmod rust_out_of_tree.ko || echo 'qemu-init: error: insmod rust_out_of_tree.ko failed'
busybox  rmmod rust_out_of_tree.ko || echo 'qemu-init: error: rmmod rust_out_of_tree.ko failed'

busybox reboot -f
