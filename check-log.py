#!/usr/bin/env python3

import argparse
import re

class Allowed:
    """An allowed string, optionally scoped to a given architecture and/or tree.

    It excuses a word that a pattern found only where the word is part of the string in
    the line, e.g. `/panic.o` excuses the `panic` of `kernel/panic.o`, but not another
    `panic` elsewhere in the same line. Thus the string must contain the word it excuses.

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

    def matches(self, line, start, end, arch, tree):
        """Whether it excuses the word found at `line[start:end]`."""
        if self.arch is not None and self.arch != arch:
            return False
        if self.tree is not None and self.tree not in tree:
            return False
        if self.only_tree is not None and self.only_tree != tree:
            return False
        if isinstance(self.string, re.Pattern):
            spans = [match.span() for match in self.string.finditer(line)]
        else:
            spans = []
            found = line.find(self.string)
            while found != -1:
                spans.append((found, found + len(self.string)))
                found = line.find(self.string, found + 1)
        return any(a <= start and end <= b for a, b in spans)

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
    b"drivers/dma/dw-edma/dw-edma-trace.o",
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
                      b"|".join(map(re.escape, PROGRESS_FILES)) + rb") - due to target missing\r?$")

# `check-log-test.py` (at the top of `quick-gen`, run by `./ci.py check`) has a line that each
# entry is for: add one when adding an entry.
PATTERNS = {
    b"No such file or directory": [],
    rb"\bpanic\b": [
        # In local use cases I used this kernel command line.
        #Allowed(b"oops=panic"),

        Allowed(b"/ledtrig-panic.o"),
        Allowed(b"/panic.o"),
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
    ],
    rb"\btraces\b": [
        # Lockdep (i.e. `+prove-locking`) boot message.
        Allowed(b" memory used for stack traces: "),

        Allowed(b"/error_report-traces.o"),
        Allowed(b"/iommu-traces.o"),
        Allowed(b"/net-traces.o"),
        Allowed(b"/power-traces.o"),
        Allowed(b"/rpm-traces.o"),
    ],
    rb"\bbug\b": [
        Allowed(b'PCI: Using host bridge windows from ACPI; if necessary, use "pci=nocrs" and report a bug'),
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
        Allowed(re.compile(rb"\] rust_print: Error message \(level 3\) with(?:out)? args\r?$")),
        # The entries that end with a number match the end of the line too, so that e.g.
        # `-22` is not accepted for `-2`.
        Allowed(re.compile(rb"Direct firmware load for regulatory\.db failed with error -2\r?$")),
        Allowed(re.compile(rb"\.pcie: probe with driver pci-host-generic failed with error -16\r?$")),
        Allowed(b"rust/kernel/error.rs"),

        # linux-next only (see the note in the `warning` pattern): the restart handler of
        # `syscon-reboot`, https://lore.kernel.org/all/20261125172837.29526-1-ojeda@kernel.org/
        Allowed(re.compile(rb"syscon-reboot reboot: probe with driver syscon-reboot failed with error -16\r?$"), arch="riscv64", only_tree="next"),

        # These come from the KUnit tests that exercises that. The end of the line is
        # matched, so that e.g. `-10000000` is not accepted.
        #
        # TODO: it would be nice to avoid allowing these by checking the context, i.e.
        # the lines around it.
        Allowed(re.compile(rb"\] rust_kernel: attempted to create `Error` with out of range `errno`: 0\r?$")),
        Allowed(re.compile(rb"\] rust_kernel: attempted to create `Error` with out of range `errno`: -1000000\r?$")),

        # The totals of the kselftests, as long as they are all zero but `pass` (a failed test
        # prints `not ok` too).
        Allowed(re.compile(rb" fail:0 xfail:0 xpass:0 skip:0 error:0\r?$")),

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
        Allowed(re.compile(rb"\] rust_print: Warning message \(level 4\) with(?:out)? args\r?$")),

        # linux-next only: issues of other subsystems that are reported and wait for
        # their fix. Remove an entry when its warning is gone.
        #
        # i915, reported to its maintainers. Its line moves as the file changes (350, then 359).
        Allowed(re.compile(rb"drivers/gpu/drm/i915/display/intel_de\.c:\d+:\d+: warning: use of bitwise '\|' with boolean operands \[-Wbitwise-instead-of-logical\]"), only_tree="next"),
        Allowed(re.compile(rb"drivers/gpu/drm/i915/display/intel_de\.c:\d+:\d+: note: cast one or both operands to int to silence this warning"), only_tree="next"),
        # `seq_buf_terminate()`: https://lore.kernel.org/all/20261201090627.699022-1-arnd@kernel.org/
        Allowed(re.compile(rb"WARNING: modpost: vmlinux: section mismatch in reference: seq_buf_terminate\+0x[0-9a-f]+ \(section: \.text\) -> bootup_event_(?:buf|seq) \(section: \.init\.data\)"), only_tree="next"),
        # RISC-V CPPC: https://lore.kernel.org/all/20261201205809.GA1860806@ax162/
        Allowed(re.compile(rb"drivers/acpi/riscv/cppc\.c:\d+:\d+: note: initialize the variable 'ret' to silence this warning"), arch="riscv64", only_tree="next"),
        Allowed(re.compile(rb"drivers/acpi/riscv/cppc\.c:\d+:\d+: warning: variable 'ret' is used uninitialized whenever 'if' condition is false \[-Wsometimes-uninitialized\]"), arch="riscv64", only_tree="next"),
        # `btintel_pcie` with Clang 23: https://lore.kernel.org/all/20261126000439.318058-1-rosenp@gmail.com/
        Allowed(re.compile(rb"drivers/bluetooth/btintel_pcie\.c:\d+:\d+: warning: mutex 'data->mac_access_lock' is not held on every path through here \[-Wthread-safety-analysis\]"), only_tree="next"),
        Allowed(re.compile(rb"drivers/bluetooth/btintel_pcie\.c:\d+:\d+: warning: releasing mutex 'data->mac_access_lock' that was not held \[-Wthread-safety-analysis\]"), only_tree="next"),

        # loongarch64: https://lore.kernel.org/all/20260826122731.33748-1-ojeda@kernel.org/
        Allowed(re.compile(rb"drivers/gpu/drm/amd/amdgpu/amdgpu_vm\.o: warning: objtool: amdgpu_vm_handle_fault\+0x[0-9a-f]+: sibling call from callable instruction with modified stack frame\r?$"), arch="loongarch64"),

        # `um` (i.e. UML) only.
        Allowed(re.compile(rb"ld: warning: (?:\.tmp_vmlinux(?:\.kallsyms)?\d|vmlinux(?:\.unstripped)?) has a LOAD segment with RWX permissions"), arch="um"),

        # Temporarily allowed for stable kernels (pin-init undocumented safety warning).
        Allowed(b"note: this warning originates in the macro `$crate::__init_internal` which comes from the expansion of the macro `pin_init` (in Nightly builds, run with -Z macro-backtrace for more info)", tree="stable"),
        Allowed(b"note: this warning originates in the macro `$crate::__init_internal` which comes from the expansion of the macro `try_init` (in Nightly builds, run with -Z macro-backtrace for more info)", tree="stable"),
        Allowed(b"note: this warning originates in the macro `$crate::__init_internal` which comes from the expansion of the macro `try_pin_init` (in Nightly builds, run with -Z macro-backtrace for more info)", tree="stable"),
        Allowed(b"note: this warning originates in the macro `$crate::__pin_data` which comes from the expansion of the attribute macro `pin_data` (in Nightly builds, run with -Z macro-backtrace for more info)", tree="stable"),
        Allowed(b"warning: unsafe block missing a safety comment", tree="stable"),

        # loongarch64 6.12.y many warnings.
        Allowed(re.compile(rb"\.o: warning: objtool: \S+: sibling call from callable instruction with modified stack frame"), arch="loongarch64", tree="6.12"),

        # Temporarily allowed for stable kernels.
        Allowed(b" warning generated."),
        Allowed(re.compile(rb"warning: stack frame size \(\d+\) exceeds limit \(\d+\) in 'do_sys_poll' \[-Wframe-larger-than\]"), tree="stable"),
        Allowed(re.compile(rb"warning: stack frame size \(\d+\) exceeds limit \(\d+\) in 'mas_wr_spanning_store' \[-Wframe-larger-than\]"), tree="stable"),
        Allowed(re.compile(rb"warning: stack frame size \(\d+\) exceeds limit \(\d+\) in 'mas_wr_store_entry' \[-Wframe-larger-than\]"), tree="stable"),
        # `um` 6.6.y only.
        Allowed(re.compile(rb"warning: stack frame size \(\d+\) exceeds limit \(\d+\) in 'mas_wr_modify' \[-Wframe-larger-than\]"), arch="um", tree="6.6"),
        Allowed(re.compile(rb"^warning: \d+ warnings? emitted\r?$")),
        Allowed(b"warning: manual implementation of `Option::filter`", tree="stable"),
        Allowed(b"warning: this `if` can be collapsed into the outer `match`", tree="stable"),

        # Seen in 6.12.y.
        Allowed(re.compile(rb"mm/slab\.h:\d+:\d+: warning: duplicate 'inline' declaration specifier \[-Wduplicate-decl-specifier\]"), tree="6.12"),

    ],
    rb"\bwarnings\b": [
        Allowed(re.compile(rb"^warning: \d+ warnings? emitted\r?$")),
        Allowed(b" warnings generated."),
    ],

    # For KUnit tests.
    rb"\bnot ok\b": [],
    # BusyBox's `insmod` and `rmmod` in the boot test (`qemu-init.sh`), which print nothing unless they fail.
    rb"\b(?:insmod|rmmod): ": [],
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

    # Kernel reports that have none of the words above, e.g. a lockup or a stall that the
    # kernel recovers from, or a report whose `Call Trace:` the console did not print.
    rb"\bhard LOCKUP\b": [],
    rb"\bdetected (?:expedited )?stalls?\b": [],
    rb"\bblocked for more than \d+ seconds\b": [],
    rb"\bUnable to handle kernel\b": [],
    rb"\bUBSAN:": [],
    rb"\btainting\b": [],
    rb"\bout of memory\b": [],

    # KUnit and KTAP (besides `not ok` and `ASSERTION FAILED` above).
    rb"\bEXPECTATION FAILED\b": [],
    rb"\bBail out!": [],
    rb"\bfail:[1-9]": [],

    # Rust tests (e.g. `make rusttest`).
    rb"\btest result: FAILED\b": [],
    rb"\.\.\. FAILED\b": [],

    # Build tools: a panic of a Rust tool (e.g. `bindgen`), the linker, `modpost`, `kallsyms`
    # and Kconfig.
    rb"\bpanicked\b": [],
    rb"\bundefined reference\b": [],
    rb"\bFATAL\b": [],
    rb"\bInconsistent kallsyms data\b": [],
    rb"\bnot in final \.config\b": [],
    rb"\bPermission denied\b": [],

    # The logs are expected to be plain text, here and in the `grep`s of the steps: e.g. the
    # patterns above look for whole words, and a word right after an escape sequence of a
    # terminal has no word boundary before it, since the sequence ends in a letter (the `m` of a
    # colour, `\x1b[31m`). Thus reject the escape character itself, so that e.g. a tool that
    # starts to use colours is noticed instead of hiding its warnings.
    rb"\x1b": [
        # The firmware (SeaBIOS) clears the screen at the start of the x86_64 boots: before its
        # banner, and before the first line of the kernel or a `.` of its own. After that `.`
        # the line usually ends, but at times only a carriage return comes before the first
        # line of the kernel.
        Allowed(re.compile(rb"\x1bc\x1b\[\?7l\x1b\[2J(?:\x1b\[0mSeaBIOS \(version |\x1b\[0m\.\r?$|(?:\x1b\[0m\.\r)?\[ *\d+\.\d+\])"), arch="x86_64"),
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

def rejected(line, arch, tree):
    """The patterns that find a word in `line` that no entry of theirs excuses."""
    if PROGRESS.match(line):
        return []
    return [pattern for pattern, allowed_list in PATTERNS.items()
            if any(not any(allowed.matches(line, found.start(), found.end(), arch, tree) for allowed in allowed_list)
                   for found in re.finditer(pattern, line, re.IGNORECASE))]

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
            for pattern in rejected(line, args.arch, args.tree):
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
