#!/usr/bin/env python3

import argparse
import re

class Allowed:
    """An allowed string, optionally scoped to a given architecture and/or tree.

    The string may also be a compiled regular expression (`re.compile(rb"...")`), which is
    searched in the line, e.g. for a warning whose line number moves.

    `arch` must match exactly. `tree` matches as a substring, so that e.g. "6.12"
    covers both "stable-rc/linux-6.12.y" and "stable-rc/queue/6.12". `only_tree` must
    match exactly instead, e.g. "next", which is also a substring of "rust-next".
    """
    def __init__(self, string, *, arch=None, tree=None, only_tree=None):
        self.string = string
        self.arch = arch
        self.tree = tree
        self.only_tree = only_tree

    def matches(self, line, arch, tree):
        if self.arch is not None and self.arch != arch:
            return False
        if self.tree is not None and self.tree not in tree:
            return False
        if self.only_tree is not None and self.only_tree != tree:
            return False
        if isinstance(self.string, re.Pattern):
            return self.string.search(line) is not None
        return self.string in line

    def __repr__(self):
        scope = ""
        if self.arch is not None:
            scope += f", arch={self.arch!r}"
        if self.tree is not None:
            scope += f", tree={self.tree!r}"
        if self.only_tree is not None:
            scope += f", only_tree={self.only_tree!r}"
        return f"Allowed({self.string!r}{scope})"

# Files whose progress lines of Kbuild (with `V=2`) are skipped, since their names have a
# word that the patterns below look for, e.g.:
#
#       CC [M]  drivers/fpga/dfl-fme-error.o - due to target missing
#
# The whole line has to match, so that e.g. a warning that another process printed in
# the middle of such a line is still checked. The only thing allowed before it is the
# progress of the generation of the module signing key (dots and plus signs from
# OpenSSL), which is printed at the same time as the first lines of the build.
PROGRESS_FILES = [
    b"arch/arm64/kvm/hyp/nvhe/trace.nvhe.o",
    b"arch/arm64/lib/error-inject.o",
    b"arch/riscv/lib/error-inject.o",
    b"arch/x86/lib/error-inject.o",
    b"block/error-injection.o",
    b"drivers/block/rnbd/rnbd-srv-trace.o",
    b"drivers/firewire/core-trace.o",
    b"drivers/fpga/dfl-afu-error.o",
    b"drivers/fpga/dfl-fme-error.o",
    b"drivers/infiniband/ulp/rtrs/rtrs-clt-trace.o",
    b"drivers/infiniband/ulp/rtrs/rtrs-srv-trace.o",
    b"drivers/media/cec/core/cec-pin-error-inj.o",
    b"drivers/media/test-drivers/visl/visl-trace-points.o",
    b"drivers/pci/controller/pcie-hisi-error.o",
    b"drivers/ufs/core/ufs-fault-injection.o",
    b"drivers/usb/gadget/udc/cdns2/cdns2-trace.o",
    b"lib/error-inject.o",
    b"lib/fault-inject-usercopy.o",
    b"lib/fault-inject.o",
    b"lib/memory-notifier-error-inject.ko",
    b"lib/memory-notifier-error-inject.mod.o",
    b"lib/memory-notifier-error-inject.o",
    b"lib/netdev-notifier-error-inject.ko",
    b"lib/netdev-notifier-error-inject.mod.o",
    b"lib/netdev-notifier-error-inject.o",
    b"lib/notifier-error-inject.ko",
    b"lib/notifier-error-inject.mod.o",
    b"lib/notifier-error-inject.o",
    b"lib/of-reconfig-notifier-error-inject.ko",
    b"lib/of-reconfig-notifier-error-inject.mod.o",
    b"lib/of-reconfig-notifier-error-inject.o",
    b"lib/pm-notifier-error-inject.ko",
    b"lib/pm-notifier-error-inject.mod.o",
    b"lib/pm-notifier-error-inject.o",
    b"samples/ftrace/sample-trace-array.ko",
    b"samples/ftrace/sample-trace-array.mod.o",
    b"samples/ftrace/sample-trace-array.o",
    b"samples/trace_events/trace-events-sample.ko",
    b"samples/trace_events/trace-events-sample.mod.o",
    b"samples/trace_events/trace-events-sample.o",
    b"samples/trace_printk/trace-printk.ko",
    b"samples/trace_printk/trace-printk.mod.o",
    b"samples/trace_printk/trace-printk.o",
    b"sound/soc/sof/amd/acp-trace.o",
    b"sound/soc/sof/intel/hda-trace.o",
    b"usr/include/linux/can/error.h",
]
PROGRESS = re.compile(rb"^[.+*]*  (?:(?:AS|CC|LD) (?:\[M\]|   )  |HDRINST |HDRTEST )(?:" +
                      b"|".join(map(re.escape, PROGRESS_FILES)) + rb") - due to target missing$")

PATTERNS = {
    b"No such file or directory": [],
    rb"\bpanic\b": [
        # In local use cases I used this kernel command line.
        #Allowed(b"oops=panic"),

        Allowed(b"/ledtrig-panic.o"),
        Allowed(b"/panic.o"),

        # `um` 6.12.y: include chains ("In file included from ...") of the
        # `-Wnull-pointer-arithmetic` flood (see the `warning` pattern).
        Allowed(b"kernel/panic.c:", arch="um", tree="6.12"),
    ],
    rb"\bpanics\b": [],
    rb"\boops\b": [
        # In local use cases I used this kernel command line.
        #Allowed(b"oops=panic"),
    ],
    rb"\boopses\b": [],
    rb"\btaint\b": [
        # In local use cases I used a tainted kernel.
        #Allowed(b"For a more detailed explanation of the various taint flags see"),
        #Allowed(b"Raw taint value as int/string: "),
    ],
    rb"\btaints\b": [
        Allowed(b"rust_out_of_tree: loading out-of-tree module taints kernel."),
    ],
    rb"\bfault\b": [
        Allowed(b"/subdev/fault/"),

        Allowed(b"/fault-armv.o"),
        Allowed(b"/fault.o"),
    ],
    rb"\bfaults\b": [],
    rb"\bcorrupted\b": [],
    rb"\btrace\b": [
        Allowed(b"] RCU Tasks Trace:"),
        # `PROVE_RCU` (i.e. `+prove-locking`) boot message.
        Allowed(b"] Running RCU Tasks Trace wait API self tests"),
        Allowed(b"] trace event string verifier disabled"),
        Allowed(b".pcie: probe with driver pci-host-generic failed with error -16"),

        Allowed(b"drivers/gpu/trace/"),
        Allowed(b"kernel/trace/"),

        Allowed(b"/amd-pstate-trace.o"),
        Allowed(b"/cdns3-trace.o"),
        Allowed(b"/cdnsp-trace.o"),
        Allowed(b"/coresight-trace-id.o"),
        Allowed(b"/fsl-edma-trace.o"),
        Allowed(b"/libata-trace.o"),
        Allowed(b"/mei-trace.o"),
        Allowed(b"/trace.o"),
        Allowed(b"/v4l2-trace.o"),
        Allowed(b"/vb2-trace.o"),
        Allowed(b"/xhci-trace.o"),

        # `um` 6.12.y: include chains ("In file included from ...") of the
        # `-Wnull-pointer-arithmetic` flood (see the `warning` pattern). Matched by
        # path, since parallel build output sometimes corrupts the rest of the line.
        Allowed(b"./include/trace/", arch="um", tree="6.12"),
        Allowed(b"fs/iomap/trace.c", arch="um", tree="6.12"),
    ],
    rb"\btraces\b": [
        # Lockdep (i.e. `+prove-locking`) boot message.
        Allowed(b" memory used for stack traces: "),

        Allowed(b"kernel/trace/"),

        Allowed(b"/iommu-traces.o"),
        Allowed(b"/net-traces.o"),
    ],
    rb"\bbug\b": [
        Allowed(b" and report a bug"),
        Allowed(b"*** may not work due to a bug (https://github.com/rust-lang/rust-bindgen/pull/2824),"),
        Allowed(b"MP-BIOS bug: 8254 timer not connected to IO-APIC"),

        Allowed(b"/bug.h"),
        Allowed(b"/bug.o"),
    ],
    rb"\bbugs\b": [
        Allowed(b"/bugs.o"),
        Allowed(b"/proc-v7-bugs.o"),
    ],
    rb"\berror\b": [
        Allowed(b"message (level 3)"),
        Allowed(b"regulatory.db"),
        Allowed(b".pcie: probe with driver pci-host-generic failed with error -16"),
        Allowed(b"rust/kernel/error.rs"),

        # linux-next only (see the note in the `warning` pattern): the restart handler of
        # `syscon-reboot`, https://lore.kernel.org/all/20261125172837.29526-1-ojeda@kernel.org/
        Allowed(b"syscon-reboot reboot: probe with driver syscon-reboot failed with error -16", arch="riscv64", only_tree="next"),

        # These come from the KUnit tests that exercises that.
        #
        # TODO: it would be nice to avoid allowing these by checking the context, i.e.
        # the lines around it.
        #
        # I cannot use `\r\n` at the end to make the numbers limited to these two
        # because in the CI I see just `\n`.
        Allowed(b"rust_kernel: attempted to create `Error` with out of range `errno`: 0"),
        Allowed(b"rust_kernel: attempted to create `Error` with out of range `errno`: -1000000"),

        # The totals of the kselftests, as long as they are all zero but `pass` (a failed test
        # prints `not ok` too).
        Allowed(b"fail:0 xfail:0 xpass:0 skip:0 error:0"),

        Allowed(b"/error.ko"),
        Allowed(b"/error.mod.o"),
        Allowed(b"/error.o"),

        # Temporarily allowed for stable kernels (pin-init undocumented safety warning).
        Allowed(b"inner <- PinInit::<_, error::Error>::pin_chain(Opaque::new(tag_set?), |tag_set| {", tree="stable"),
    ],
    rb"\berrors\b": [
        Allowed(b"/errors.o"),
    ],
    rb"\bwarning\b": [
        Allowed(b"message (level 4)"),

        # linux-next only: issues of other subsystems that are reported and wait for
        # their fix. Remove an entry when its warning is gone.
        #
        # i915, reported to its maintainers. Its line moves as the file changes (350, then 359).
        Allowed(re.compile(rb"drivers/gpu/drm/i915/display/intel_de\.c:\d+:\d+: warning: use of bitwise '\|' with boolean operands \[-Wbitwise-instead-of-logical\]"), only_tree="next"),
        Allowed(re.compile(rb"drivers/gpu/drm/i915/display/intel_de\.c:\d+:\d+: note: cast one or both operands to int to silence this warning"), only_tree="next"),
        # `seq_buf_terminate()`: https://lore.kernel.org/all/20261201090627.699022-1-arnd@kernel.org/
        Allowed(b"(section: .text) -> bootup_event_buf (section: .init.data)", only_tree="next"),
        Allowed(b"(section: .text) -> bootup_event_seq (section: .init.data)", only_tree="next"),
        # RISC-V CPPC: https://lore.kernel.org/all/20261201205809.GA1860806@ax162/
        Allowed(re.compile(rb"drivers/acpi/riscv/cppc\.c:\d+:\d+: note: initialize the variable 'ret' to silence this warning"), arch="riscv64", only_tree="next"),
        Allowed(re.compile(rb"drivers/acpi/riscv/cppc\.c:\d+:\d+: warning: variable 'ret' is used uninitialized whenever 'if' condition is false \[-Wsometimes-uninitialized\]"), arch="riscv64", only_tree="next"),

        # loongarch64
        Allowed(b"drivers/gpu/drm/amd/amdgpu/amdgpu_vm.o: warning: objtool: amdgpu_vm_handle_fault+0x", arch="loongarch64"),

        # `um` (i.e. UML) only.
        Allowed(b"has a LOAD segment with RWX permissions", arch="um"),

        # Temporarily allowed for stable kernels (pin-init undocumented safety warning).
        Allowed(b"note: this warning originates in the macro `$crate::__init_internal` which comes from the expansion of the macro `pin_init` (in Nightly builds, run with -Z macro-backtrace for more info)", tree="stable"),
        Allowed(b"note: this warning originates in the macro `$crate::__init_internal` which comes from the expansion of the macro `try_init` (in Nightly builds, run with -Z macro-backtrace for more info)", tree="stable"),
        Allowed(b"note: this warning originates in the macro `$crate::__init_internal` which comes from the expansion of the macro `try_pin_init` (in Nightly builds, run with -Z macro-backtrace for more info)", tree="stable"),
        Allowed(b"note: this warning originates in the macro `$crate::__pin_data` which comes from the expansion of the attribute macro `pin_data` (in Nightly builds, run with -Z macro-backtrace for more info)", tree="stable"),
        Allowed(b"warning: unsafe block missing a safety comment", tree="stable"),

        # `um` 6.12.y only: many, many `warning: performing pointer arithmetic on a null
        # pointer has undefined behavior [-Wnull-pointer-arithmetic]` on the null `PCI_IOBASE`.
        #
        # 6.12.y is the only affected tree: it enables `-Wextra` by default (6.6.y only
        # does so for `W=1`), and 6.13 removed the accessors in commit 6f043e757445
        # ("asm-generic/io.h: Remove I/O port accessors for HAS_IOPORT=n").
        Allowed(b"performing pointer arithmetic on a null pointer has undefined behavior", arch="um", tree="6.12"),
        # Parallel build output sometimes corrupts the flood mid-line (even mid-token),
        # so also allow pieces that survive the interleaving: the file path, the source
        # context lines (`PCI_IOBASE`, the `__raw_*` accessors) and the ten-tilde caret
        # line underlining `PCI_IOBASE`.
        Allowed(b"./include/asm-generic/io.h", arch="um", tree="6.12"),
        Allowed(b"(PCI_IOBASE +", arch="um", tree="6.12"),
        Allowed(b"__raw_read", arch="um", tree="6.12"),
        Allowed(b"__raw_write", arch="um", tree="6.12"),
        Allowed(b"~~~~~~~~~~ ^", arch="um", tree="6.12"),

        # loongarch64 6.12.y many warnings.
        Allowed(b": sibling call from callable instruction with modified stack frame", arch="loongarch64", tree="6.12"),

        # Temporarily allowed for stable kernels.
        Allowed(b" warning generated."),
        Allowed(b") in 'do_sys_poll' [-Wframe-larger-than]", tree="stable"),
        Allowed(b") in 'mas_wr_spanning_store' [-Wframe-larger-than]", tree="stable"),
        Allowed(b") in 'mas_wr_store_entry' [-Wframe-larger-than]", tree="stable"),
        # `um` 6.6.y only.
        Allowed(b") in 'mas_wr_modify' [-Wframe-larger-than]", arch="um", tree="6.6"),
        Allowed(b"warning emitted"),
        Allowed(b"warning: manual implementation of `Option::filter`", tree="stable"),
        Allowed(b"warning: this `if` can be collapsed into the outer `match`", tree="stable"),
        Allowed(b"warnings emitted"),

        # Seen in 6.12.y.
        Allowed(re.compile(rb"mm/slab\.h:\d+:\d+: warning: duplicate 'inline' declaration specifier \[-Wduplicate-decl-specifier\]"), tree="6.12"),

    ],
    rb"\bwarnings\b": [
        Allowed(b" warnings emitted"),
        Allowed(b" warnings generated."),

        # `um` 6.12.y: corrupted lines of the `-Wnull-pointer-arithmetic` flood
        # (see the `warning` pattern).
        Allowed(b"performing pointer arithmetic on a null pointer has undefined behavior", arch="um", tree="6.12"),
        Allowed(b"./include/asm-generic/io.h", arch="um", tree="6.12"),
        Allowed(b"(PCI_IOBASE +", arch="um", tree="6.12"),
        Allowed(b"__raw_read", arch="um", tree="6.12"),
        Allowed(b"__raw_write", arch="um", tree="6.12"),
        Allowed(b"~~~~~~~~~~ ^", arch="um", tree="6.12"),
    ],

    # For KUnit tests.
    rb"\bnot ok\b": [],
    # BusyBox's `insmod` and `rmmod` in the boot test (`qemu-init.sh`).
    rb"\bcan't insert\b": [],
    rb"\bcan't unload module\b": [],
    rb"\bASSERTION FAILED\b": [],

    # For `kallsyms` (that does not add warning nor error).
    rb"\bKSYM_NAME_LEN\b": [
        # `um` 6.12.y, 6.18.y and 7.3.y `defconfig+debug`: Rust doctest
        # symbols longer than `KSYM_NAME_LEN` (512) get skipped by
        # `scripts/kallsyms` (nonfatal, i.e. they are just missing from
        # `kallsyms`).
        Allowed(b"Please increase KSYM_NAME_LEN both in kernel and kallsyms.c", arch="um", tree="6.12"),
        Allowed(b"Please increase KSYM_NAME_LEN both in kernel and kallsyms.c", arch="um", tree="6.18"),
        Allowed(b"Please increase KSYM_NAME_LEN both in kernel and kallsyms.c", arch="um", tree="7.3"),
    ],

    rb"\bdeprecated\b": [
        # RISC-V kernel log.
        Allowed(b"Falling back to deprecated \"riscv,isa\""),

        # Workqueue doctests: https://lore.kernel.org/rust-for-linux/CANiq72mmBmdKsXDZuRvcm2_MfjHKzGphdv8_n1FvoV20va4dPA@mail.gmail.com/
        #
        # Also in `_RNvXs8_NtCseUEvc4r6T4f_6kernel9workqueueINtNtNtB7_4sync3arc3ArcNtNtNtNtBH_4lock8spinlock5tests4TestEINtB5_15WorkItemPointerKy0_E3runB7_`.
        Allowed(b"_15WorkItemPointerKy0_E3runB17_ enqueued on deprecated workqueue. Use system_{percpu|dfl}_wq instead."),
        Allowed(b'_15WorkItemPointerKy0_E3runB7_ enqueued on deprecated workqueue. Use system_{percpu|dfl}_wq instead.'),
    ],
}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--arch", required=True, help="architecture the log comes from, e.g. `x86_64`")
    parser.add_argument("--tree", required=True, help="tree the log comes from, e.g. `stable-rc/linux-6.12.y`")
    parser.add_argument("log")
    args = parser.parse_args()

    ok = True
    empty = True
    try:
        file = open(args.log, "rb")
    except OSError as error:
        raise SystemExit(f"check-log.py: error: cannot read the log: {error}")
    with file:
        for line in file:
            empty = False
            if PROGRESS.match(line):
                continue
            for pattern in PATTERNS:
                if re.search(pattern, line, re.IGNORECASE):
                    for allowed in PATTERNS[pattern]:
                        if allowed.matches(line, args.arch, args.tree):
                            break
                    else:
                        ok = False
                        print("Bad line found in log:")
                        print(f"    Line:    {line}")
                        print(f"    Pattern: {pattern}")
                        print(f"    Allowed: {PATTERNS[pattern]}")
                        print()

    # An empty log means that the build or the boot printed nothing at all.
    if empty:
        ok = False
        print(f"The log is empty: {args.log}")

    if not ok:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
