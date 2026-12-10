#!/usr/bin/env python3
"""SH4 pipeline model and instruction scheduler for the generated cores (tools/gen_m68k_core.py, gen_z80_core.py).

The model (simulate()) is sh4-sim's stage by stage pipeline simulation (https://skmp.gitlab.io/sh4-sim/, the
project's reference) written again in Python so the generators can run it offline. It gives the same EX cycle for
every instruction as sh4-sim does on 170 handlers of the two cores (perf_runs/frgen_sched: corpus.py, cmp.py; checked
in the built-in browser). Like sh4-sim it doesn't follow branches (a run is straight), doesn't make a branch wait for
T, and fetches two instructions a cycle. TAKEN below is the manual's extra cycles for a taken branch, for estimates.
The FPU (which sh4-sim leaves out) is the manual's section 8 beside it: table 8.1's groups (FE pairs with MT, EX, BR,
LS), table 8.3's latencies and locks, and its exceptions, as a scoreboard at issue (FPDef below); a run with no FP
instruction goes exactly as before.
    python3 tools/sh4_sched.py --selftest                       (the FPU's hand-worked sequences)
    python3 tools/sh4_sched.py --loop FILE.s LABEL [ITERATIONS] (a loop's steady state, as tools/sh4_fpsched.py's)

The scheduler (schedule_handler()) works on a handler's lines (the generator's text, before .align / labels are
indented) and changes only the order of instructions (and which free scratch registers hold values), never what the
handler computes:
  - blocks: straight runs between labels and branches; each is list scheduled on the model's dependency graph;
  - renaming: a value whose whole life is inside a block moves to a scratch register no path needs there, which breaks
    false dependencies (the r0 funnel of and / tst #imm), when that gives a shorter schedule;
  - hoisting: an instruction moves above a conditional branch into the block before (a superblock along the path
    that doesn't branch) when what it writes is dead where the branch goes and it can't fault (no stores; loads only
    through r8, r13, r15 or literals);
  - delay slots: a bt / bf whose following instruction is needed on both sides (or dead where it branches) becomes
    bt/s / bf/s with that instruction in its slot, only when the model says the fall through gets no slower.
Liveness comes from the handler's control flow; what leaves the handler (jmp, a call) is taken to read every register
the core's conventions say it may (LIVE_OUT).
"""
import os
import re
import sys

SCHED_VERSION = "7" + ("p" if os.environ.get("GEN_SCHED_PREF", "0") == "1" else "")

_REG = re.compile(r"\b([rv](?:1[0-5]|[0-9])|v\d+)\b")
REGS = ["r%d" % i for i in range(16)]

MT = {"mov", "cmp/eq", "cmp/hs", "cmp/ge", "cmp/hi", "cmp/gt", "cmp/pz", "cmp/pl", "cmp/str", "tst", "nop", "clrt",
      "sett"}
EX = {"add", "addc", "addv", "sub", "subc", "subv", "and", "or", "xor", "not", "neg", "negc", "extu.b", "extu.w",
      "exts.b", "exts.w", "shll", "shlr", "shll2", "shlr2", "shll8", "shlr8", "shll16", "shlr16", "shal", "shar",
      "rotl", "rotr", "rotcl", "rotcr", "swap.b", "swap.w", "xtrct", "movt", "dt", "shad", "shld", "div0s", "div0u",
      "div1", "mova"}
BR = {"bt", "bf", "bt/s", "bf/s", "bra", "bsr"}
CO = {"jmp", "jsr", "rts", "rte", "braf", "bsrf", "ldc", "stc", "lds", "sts", "lds.l", "sts.l", "ldc.l", "stc.l",
      "mul.l", "muls.w", "mulu.w", "dmuls.l", "dmulu.l", "mac.l", "mac.w", "clrmac", "trapa", "sleep", "tas.b",
      "and.b", "or.b", "xor.b", "tst.b", "clrs", "sets"}
DELAYED = {"bt/s", "bf/s", "bra", "bsr", "braf", "bsrf", "jmp", "jsr", "rts", "rte"}
COND = {"bt", "bf", "bt/s", "bf/s"}
WRITES_T = {"cmp/eq", "cmp/hs", "cmp/ge", "cmp/hi", "cmp/gt", "cmp/pz", "cmp/pl", "cmp/str", "tst", "clrt", "sett",
            "addc", "addv", "subc", "subv", "negc", "shll", "shlr", "shal", "shar", "rotl", "rotr", "rotcl", "rotcr",
            "dt", "div0s", "div0u", "div1", "tst.b", "tas.b"}
READS_T = {"addc", "subc", "negc", "rotcl", "rotcr", "movt", "bt", "bf", "bt/s", "bf/s", "div1"}
# (two operand instructions whose destination is also a source; one operand shifts read their register)
MULS = {"mul.l", "muls.w", "mulu.w", "dmuls.l", "dmulu.l", "mac.l", "mac.w"}
RMW = {"add", "addc", "addv", "sub", "subc", "subv", "and", "or", "xor", "shll", "shlr", "shll2", "shlr2", "shll8",
       "shlr8", "shll16", "shlr16", "shal", "shar", "rotl", "rotr", "rotcl", "rotcr", "dt", "shad", "shld", "div1",
       "xtrct", "div0s"}
# (extra cycles a taken branch costs, the SH7750 manual's issue rates)
TAKEN = {"bt": 2, "bf": 2, "bt/s": 1, "bf/s": 1, "bra": 1}

# The FPU (the SH-4 software manual, Rev. 5.0, Hitachi ADE-602-156 / Renesas REJ09B0318, section 8: table 8.1's
# groups, figure 8.2's patterns, table 8.3's issue rates, latencies, locks and exceptions; the SH7750 hardware manual's
# section 8 says the same). FP state goes by these names in Ins.reads / writes: fr0-fr15, xf0-xf15 (dr / xd / fv /
# xmtrx expanded to them), fpul, and fpscr, which stands for the mode (FPSCR.FR / SZ / PR): every FP instruction but
# the FPUL moves reads it, fschg / frchg / lds to FPSCR write it (and sts from FPSCR writes it too, so that nothing
# moves across a read of the flags). FP registers are never renamed (_REG matches only r / v registers).
FE_OPS = {"fadd", "fsub", "fmul", "fmac", "fdiv", "fsqrt", "fcmp/eq", "fcmp/gt", "float", "ftrc", "fipr", "ftrv",
          "fcnvds", "fcnvsd", "fsrra", "fsca", "fschg", "frchg"}
FLS_OPS = {"fmov", "fmov.s", "fldi0", "fldi1", "flds", "fsts", "fabs", "fneg"}
_FPREG = re.compile(r"\b(fr|dr|xd|xf|fv)(1[0-5]|[0-9])\b|\b(xmtrx|fpul|fpscr)\b")


def fp_regs(a):
    """the FP state an operand names, as single registers (fv / dr / xd / xmtrx expanded)"""
    out = []
    for m in _FPREG.finditer(a.lower()):
        if m.group(3):
            out += ["xf%d" % i for i in range(16)] if m.group(3) == "xmtrx" else [m.group(3)]
            continue
        k, n = m.group(1), int(m.group(2))
        if k == "fv":
            out += ["fr%d" % (n + i) for i in range(4)]
        elif k == "dr":
            out += ["fr%d" % n, "fr%d" % (n + 1)]
        elif k == "xd":
            out += ["xf%d" % n, "xf%d" % (n + 1)]
        else:
            out.append("%s%d" % (k, n))
    return out


def is_fp(op, args):
    """an FPU instruction (or an FPUL / FPSCR move): Ins and sim_def take these apart on their own"""
    return op.startswith("f") or (op in ("lds", "lds.l", "sts", "sts.l") and
                                   any(a.strip().lower() in ("fpul", "fpscr") for a in args))


def split_args(rest):
    """operands split at the commas outside parentheses"""
    out, depth, cur = [], 0, ""
    for ch in rest:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def regs_in(a):
    return set(_REG.findall(a))


class Ins:
    """one instruction: its registers (T, pr, mac as names too), memory use, group and latency"""

    def __init__(self, text):
        self.text = text
        s = text.split("!")[0].strip()
        self.op, _, rest = s.partition(" ")
        self.op = self.op.lower()
        self.args = split_args(rest)
        op, args = self.op, self.args
        self.reads, self.writes = set(), set()
        self.load = self.store = self.literal = False
        self.base = set()         # (the address's registers)
        self.postinc = None       # (a register @rn+ / @-rn changes)
        self.label = None         # (a branch's target)
        self.fp = is_fp(op, args)
        if self.fp:
            self._fp_init()
            return
        for i, a in enumerate(args):
            regs = regs_in(a)
            last = i == len(args) - 1
            if a.startswith("@"):
                self.reads |= regs
                self.base |= regs
                if a.startswith("@-") or a.endswith("+"):
                    self.writes |= regs
                    self.postinc = next(iter(regs))
                if op in ("jmp", "jsr"):
                    pass
                elif last and (op.startswith("mov") or op.startswith("sts") or op.startswith("stc")):
                    self.store = True
                else:
                    self.load = True
            elif a.startswith("#"):
                pass
            elif not regs:
                if op.startswith("mov") and not last:
                    self.load = self.literal = True      # (a PC relative literal)
                elif op in BR or op in ("jmp", "jsr"):
                    self.label = a
            elif last:
                if op in RMW:
                    self.reads |= regs
                if op.startswith("cmp") or op in ("tst", "div0s") or op in MULS:
                    self.reads |= regs
                else:
                    self.writes |= regs
            else:
                self.reads |= regs
        if op == "mova":
            self.writes, self.load, self.literal = {"r0"}, False, False
        if args and args[0].startswith("#") and op in ("and", "or", "xor", "tst", "cmp/eq") and args[-1] == "r0":
            self.reads.add("r0")
        if op in ("cmp/pz", "cmp/pl", "dt", "movt") or (op in RMW and len(args) == 1):
            pass
        if op in READS_T:
            self.reads.add("T")
        if op in WRITES_T:
            self.writes.add("T")
        if op in ("mul.l", "muls.w", "mulu.w", "dmuls.l", "dmulu.l", "mac.l", "mac.w", "clrmac"):
            self.writes.add("mac")
            if op.startswith("mac"):
                self.reads.add("mac")
        if op in ("sts", "sts.l") and args and args[0].lower() in ("macl", "mach"):
            self.reads.add("mac")
        if op in ("sts", "sts.l") and args and args[0].lower() == "pr":
            self.reads.add("pr")
        if op in ("lds", "lds.l") and args and args[-1].lower() == "pr":
            self.writes.add("pr")
        if op in ("jsr", "bsr", "bsrf"):
            self.writes.add("pr")
        if op == "rts":
            self.reads.add("pr")
        if op in ("lds", "lds.l", "ldc", "ldc.l", "sts", "sts.l", "stc", "stc.l") and args:
            # (a system register: only pr and mac are tracked)
            pass
        if op == "pref":
            # (a prefetch: no load the order of memory cares about; it writes PF, which the load it serves waits on)
            self.load = self.store = False
            self.writes = {"PF"}
        if "! pf" in text:
            self.reads.add("PF")
        if self.load or self.store or op in ("pref", "ocbi", "ocbp", "ocbwb", "movca.l") or \
                (op.startswith("mov.") and not op == "mov"):
            self.group = "LS"
        elif op == "mov" and args and args[0].startswith("#"):
            self.group = "EX"
        elif op in MT:
            self.group = "MT"
        elif op in EX:
            self.group = "EX"
        elif op in BR:
            self.group = "BR"
        else:
            self.group = "CO"
        if op in ("sts", "sts.l", "lds", "lds.l") and self.group == "LS":
            self.group = "CO"
        self.zero = (op == "mov" and self.group == "MT") or op == "nop"
        if self.load:
            self.lat = 2
        elif self.zero:
            self.lat = 0
        elif op in ("sts",) and args and args[0].lower() in ("macl", "mach"):
            self.lat = 3
        else:
            self.lat = 1
        # (issue cycles the next instruction waits: jmp, rts, braf two; the multiply's mac result later)
        self.issue = 2 if op in ("jmp", "rts", "braf", "rte", "mul.l", "muls.w", "mulu.w", "dmuls.l", "dmulu.l",
                                 "sts.l", "lds.l") else 1
        self.mac_lat = 6 if "mac" in self.writes and op != "clrmac" else 0

    def _fp_init(self):
        """an FPU instruction's registers, memory use and group (table 8.1); fpr / fpw: its FP state read and
        written (part of reads / writes), dbl: a double-precision computation (DRn operands on an FE instruction)"""
        op, args = self.op, self.args
        low = [a.strip().lower() for a in args]
        fps = [fp_regs(a) if not a.startswith("@") else [] for a in low]
        fpr, fpw = [], []
        ir, iw = set(), set()
        for i, a in enumerate(low):
            if a.startswith("@"):
                regs = regs_in(a)
                ir |= regs
                self.base |= regs
                if a.startswith("@-") or a.endswith("+"):
                    iw |= regs
                    self.postinc = next(iter(regs))
                if i == len(low) - 1:
                    self.store = True
                else:
                    self.load = True
            elif not fps[i]:
                # (an integer register: lds's source, sts's destination)
                (iw if i == len(low) - 1 and op.startswith("sts") else ir).update(regs_in(a))
        src = fps[0] if fps else []
        dst = fps[-1] if fps else []
        if op in ("fmov", "fmov.s", "flds", "fsts", "lds", "lds.l", "sts", "sts.l"):
            fpr, fpw = src, dst
        elif op in ("fldi0", "fldi1"):
            fpw = dst
        elif op in ("fabs", "fneg", "fsqrt", "fsrra"):
            fpr = fpw = dst
        elif op in ("fadd", "fsub", "fmul", "fdiv"):
            fpr, fpw = src + dst, dst
        elif op == "fmac":
            fpr, fpw = fps[0] + fps[1] + fps[2], fps[2]
        elif op.startswith("fcmp"):
            fpr = src + dst
            iw.add("T")
        elif op in ("float", "ftrc", "fcnvds", "fcnvsd", "fsca"):
            fpr, fpw = src, dst
        elif op == "fipr":
            fpr, fpw = src + dst, [dst[3]]
        elif op == "ftrv":
            fpr, fpw = src + dst, dst
        if op in ("fschg", "frchg", "lds", "lds.l", "sts", "sts.l") and "fpscr" in low:
            fpr, fpw = [x for x in fpr if x != "fpscr"], [x for x in fpw if x != "fpscr"]
            fpw.append("fpscr")
        if op in ("fschg", "frchg"):
            fpw = ["fpscr"]
        # (the mode: everything but the FPUL moves to and from the integer side reads it)
        if not (op in ("lds", "lds.l", "sts", "sts.l") and "fpscr" not in low):
            fpr = fpr + ["fpscr"]
        self.fpr, self.fpw = list(dict.fromkeys(fpr)), list(dict.fromkeys(fpw))
        self.reads = ir | set(self.fpr)
        self.writes = iw | set(self.fpw)
        self.dbl = op in FE_OPS and op != "fsca" and any(re.match(r"^dr\d", a) for a in low)
        if op in FLS_OPS or (op in ("lds", "sts") and "fpul" in low):
            self.group = "LS"
        elif op in FE_OPS and not (self.dbl and op.startswith("fcmp")):
            self.group = "FE"
        else:
            self.group = "CO"
        self.zero = False
        self.lat = 2 if self.load else 1
        self.issue = 2 if self.dbl and op.startswith("fcmp") else 1
        self.mac_lat = 0

    def __repr__(self):
        return self.text.strip()


# ---------------------------------------------------------------------------------------------------------------------
# the pipeline model: sh4-sim's stage by stage simulation (skmp, https://gitlab.com/skmp/sh4-sim), written again here
# so the generators can run it: each instruction is one or more sequences of stages; every cycle each sequence in
# flight, oldest first, moves to its next stage unless that stage holds two already, is locked (jmp / rts hold D for
# a second sequence, kicked off when the first enters EX), holds an older instruction of a group it can't pair with,
# a register it reads (or writes) is still to be produced by an older one (checked before EX; a register move,
# latency 0, checks before D), or an older one stalled this cycle. Two instructions enter I a cycle. A result is
# there once its producer enters the stage at 1 + its latency (D for a move, EX for most, MA for a load).
# ---------------------------------------------------------------------------------------------------------------------
I_, D_, EX_, SX_, NA_, MA_, S_ = 0, 1, 3, 4, 9, 10, 11
F_L, F_LP, F_R = 16, 32, 64


def _p1(lat):
    p = [I_, D_, EX_, NA_, S_]
    p[1 + lat] |= F_R
    return [p]


def _p2(lat):
    p = [I_, D_, EX_, MA_, S_]
    p[1 + lat] |= F_R
    return [p]


P_JMP = [[0, 17, 131, 9, 75], [17, 3, 9, 11]]
P_JSR = [[0, 1, 131, 9, 75], [33, 36, 36]]
P_BSR = [[0, 1, 3, 137, 75], [36, 36]]
P_MUL = [[0, 1, 131, 9, 11], [273, 387, 521, 651], [13], [13], [13], [13, 7, 76]]
P_STSPR = [[0, 17, 132, 9, 11], [17, 4, 9, 75]]
P_STSLPR = [[0, 17, 132, 9, 11], [17, 4, 10, 75]]
P_LDSLPR = [[0, 17, 131, 10, 75], [33, 36, 36]]
P_LDSPR = [[0, 1, 131, 9, 75], [33, 36, 36]]
P_STSMAC = [[0, 1, 3, 9, 75]]
P_TAS = [[0, 17, 131, 10, 75], [17, 259, 9, 11], [17, 387, 9, 11], [17, 515, 9, 11], [17, 3, 10, 11]]
P_RTE = [[0, 1, 131, 9, 11], [1, 131, 9, 11], [1, 259, 9, 11], [1, 387, 9, 11], [1, 3, 9, 11]]


PREF_LAT = int(os.environ.get("GEN_SCHED_PREF_LAT", "8"))
PREF = os.environ.get("GEN_SCHED_PREF", "0") == "1"


def _R(r):
    return r.upper()


def sim_def(ins):
    """(group, patterns, result sequence, reads, writes, latency) for an instruction, as sh4-sim's table has it
    (which has its own ideas: add / and #imm read nothing, bt reads nothing, div1 doesn't read Rn)"""
    op, args = ins.op, ins.args
    if ins.fp:
        return fp_def(ins)
    regs = [sorted(regs_in(a)) for a in args]
    def reg(i):
        return _R(regs[i][0]) if regs[i] else None
    g = ins.group
    if op == "nop":
        return "MT", _p1(0), 0, [], [], 0
    if op in BR:
        if op == "bsr":
            return "BR", P_BSR, 0, [], ["PR"], 2
        return "BR", _p1(2), 0, [], [], 2
    if op in ("jmp", "braf", "rts"):
        return "CO", P_JMP, 0, ([] if op == "rts" else [reg(0)]), [], 3
    if op in ("jsr", "bsrf"):
        return "CO", P_JSR, 0, [reg(0)], ["PR"], 3
    if op in ("mul.l", "muls.w", "mulu.w"):
        return "CO", P_MUL, 5, [reg(0), reg(1)], ["MACL"], 4
    if op in ("dmuls.l", "dmulu.l"):
        return "CO", P_MUL, 5, [reg(0), reg(1)], ["MACH", "MACL"], 4
    if op == "sts" and args[0].lower() in ("macl", "mach"):
        return "CO", P_STSMAC, 0, [args[0].upper()], [reg(1)], 3
    if op == "sts" and args[0].lower() == "pr":
        return "CO", P_STSPR, 1, ["PR"], [reg(1)], 2
    if op == "sts.l" and args[0].lower() == "pr":
        return "CO", P_STSLPR, 1, ["PR"], [reg(1)], 2
    if op == "lds.l" and args[-1].lower() == "pr":
        return "CO", P_LDSLPR, 0, [reg(0)], [reg(0), "PR"], 3
    if op == "lds" and args[-1].lower() == "pr":
        return "CO", P_LDSPR, 0, [reg(0)], ["PR"], 3
    if op == "tas.b":
        return "CO", P_TAS, 0, [reg(0)], ["SR"], 5
    if op == "rte":
        return "CO", P_RTE, -1, [], [], -1
    if op == "mova":
        return "EX", _p1(1), 0, [], ["R0"], 1
    if op == "pref":
        # (the line on its way: the load it serves (! pf) is modelled as waiting PREF_LAT cycles for it, so the
        # scheduler puts work between them; F2 stages hold it, which no integer instruction uses)
        lat = PREF_LAT
        p = [I_, D_, EX_, MA_] + [7] * (lat - 2) + [S_]
        p[1 + lat] |= F_R
        return "LS", [p], 0, [reg(0)], ["PF"], lat
    if g == "LS":
        if ins.literal:
            return "LS", _p2(2), 0, [], [reg(1)], 2
        if ins.load:
            src, dst = args[0], reg(-1)
            r = [_R(x) for x in sorted(regs_in(src))]
            if "(r0" in src.replace(" ", "").lower():
                r = ["R0"] + [x for x in r if x != "R0"]
            w = [dst]
            if src.endswith("+"):
                w = [r[0], dst] if r[0] != dst else [dst]
            return "LS", _p2(2), 0, r, w, 2
        if ins.store:
            dst = args[-1]
            r = [_R(x) for x in sorted(regs_in(args[0]))] + [_R(x) for x in sorted(regs_in(dst))]
            w = [reg(-1)] if dst.startswith("@-") else []
            return "LS", _p2(1), 0, r, w, 1
        return "LS", _p2(1), 0, [x.upper() for x in sorted(ins.reads) if x[0] in "rv"], [], 1
    # (EX / MT one step instructions, the table's reads and writes)
    rd = [_R(x) for x in ins.reads if x[0] in "rv"]
    wr = [_R(x) for x in ins.writes if x[0] in "rv"]
    imm = bool(args) and args[0].startswith("#")
    if op == "mov":
        if imm:
            return "EX", _p1(1), 0, [], wr, 1
        return "MT", _p1(0), 0, [reg(0)], [reg(1)], 0
    if op in ("add", "and") and imm:
        rd = []
    if op == "div1":
        return "EX", _p1(1), 0, [reg(0)], [reg(1), "SR"], 1
    if op in ("addc", "addv"):
        return "EX", _p1(1), 0, [reg(0), reg(1), "SR"], [reg(1)], 1
    if op == "subc":
        return "EX", _p1(1), 0, [reg(0), reg(1), "SR"], [reg(1), "SR"], 1
    if op == "subv":
        return "EX", _p1(1), 0, [reg(0), reg(1)], [reg(1), "SR"], 1
    if op == "negc":
        return "EX", _p1(1), 0, [reg(0), "SR"], [reg(1), "SR"], 1
    if op in ("rotl", "rotr", "rotcl", "rotcr"):
        return "EX", _p1(1), 0, [reg(0), "SR"], [reg(0), "SR"], 1
    if op == "movt":
        return "EX", _p1(1), 0, ["SR"], [reg(0)], 1
    if "T" in ins.writes:
        wr = wr + ["SR"]
    if "T" in ins.reads and op not in COND:
        rd = rd + ["SR"]
    if g in ("MT", "EX"):
        return g, _p1(1), 0, rd, wr, 1
    # (anything else: one CO step)
    return "CO", _p1(1), 0, rd, wr, 1


# ---------------------------------------------------------------------------------------------------------------------
# the FPU. sh4-sim's stages stay for the integer pipeline (an FP load / store / move is an LS instruction like any
# other, through EX and MA); FP state is a scoreboard beside them, the manual's own terms:
#   - issue: an FP instruction (and anything issuing with one) issues when it leaves D. Then: its FP sources ready (each
#     register ready at its writer's issue + table 8.3's latency for it, the exceptions below applied), the function
#     blocks it uses free (its pattern's F0 / F1 / F2 / F3 / FS cycles, figure 8.2 and table 8.3's locks, reserved at
#     issue: FDIV / FSQRT hold F3 for their run and F1 again at its end, so a later FDIV / FSQRT waits and other FE
#     instructions go on but for that one F1 cycle; FTRV holds F0 four cycles and F1 four after; a double FADD /
#     FSUB / FMUL holds F1 six), its pair allowed by table 8.2 (FE pairs with MT, EX, BR, LS; never FE or CO) and the
#     issue rate of the one before (2 for a double FCMP);
#   - after issue an FE instruction's stages run without stalls (the reservation made sure of them);
#   - output dependency (section 8.3): an LS instruction writing a register an FE instruction before it writes waits
#     for that one's longest latency less 2 (less 1 after FDIV / FSQRT); anti-flow dependency: an FMOV / FLDI / FABS /
#     FNEG / FSTS writing a register a double FADD / FSUB / FMUL reads issues 2 cycles after it, after an FTRV 5;
#   - the exceptions (table 8.3's list): 1. an FP computation followed by an FMOV store or STS / STS.L FPUL: its
#     latency 1 less; 3. an LS instruction of latency under 3 followed by a double, FIPR or FTRV: its latency 3
#     (section 8.3's own text says "under 2 ... 2", but the table, the hardware manual and figure 8.3 (e)'s FLDI1 /
#     FIPR, FMOV @R1,XD14 / FTRV examples, 3 stall cycles each, say 3); 8. FSCHG / FRCHG followed by an LS
#     instruction on an FP register: not in parallel (the mode they write is ready a cycle on, and every FP
#     instruction reads it); 9. a single FTRC followed by STS FPUL,Rn: its latency 1.
#   - FPSCR: an FE instruction's flags are ready at the table's last latency, for STS / STS.L from FPSCR; no output
#     dependency on FPSCR (section 8.3).
# FSRRA and FSCA aren't in the SH7750's manuals (the SH-4A's instructions, which the Dreamcast's SH7091 runs): taken as
# single-precision computations (pattern 36) of latency 3, FSCA's pair both at 3 (tools/sh4_fpsched.py's assumption).
# ---------------------------------------------------------------------------------------------------------------------
F0_, F1_, F2_, F3_, FS_ = 5, 6, 7, 8, 12


class FPDef:
    """an FP instruction's scoreboard terms (names upper case: FR0-FR15, XF0-XF15, FPUL, FPSCR (the flags), FPMODE)"""
    __slots__ = ("op", "rd", "wr", "store", "res", "rate", "fe", "comp", "ls", "needs3", "ftrc_s", "sts_fpul", "war",
                 "war_regs", "maxlat", "divsq", "lsw")

    def __init__(self, op):
        self.op = op
        self.rd, self.wr, self.store, self.res = [], {}, set(), []
        self.rate, self.fe, self.comp, self.ls, self.needs3 = 1, False, False, False, False
        self.ftrc_s = self.sts_fpul = self.divsq = self.lsw = False
        self.war, self.war_regs, self.maxlat = 0, [], 0


def _span(stage, a, b):
    return [(stage, k) for k in range(a, b + 1)]


# (figure 8.2's patterns as blocks used, by cycle from issue (the F1 / F0 / EX cycle); table 8.3's locks)
_R36 = [("F1", 0), ("F2", 1), ("FS", 2)]
_R38 = _span("F1", 0, 1) + _span("F2", 1, 2) + _span("FS", 2, 3)
_R39 = _span("F1", 0, 5) + _span("F2", 1, 6) + _span("FS", 2, 7)
_R42 = [("F0", 0), ("F1", 1), ("F2", 2), ("FS", 3)]
_R43 = _span("F0", 0, 3) + _span("F1", 1, 4) + _span("F2", 2, 5) + _span("FS", 3, 6)


def _fe_pat(lat_sr=None, f0=False):
    p = [I_, D_, F0_, F1_, F2_, FS_] if f0 else [I_, D_, F1_, F2_, FS_]
    if lat_sr is not None:
        p[1 + lat_sr] |= F_R
    return [p]


def fp_def(ins):
    """sim_def's terms for an FP instruction, with its FPDef seventh"""
    op = ins.op
    low = [a.strip().lower() for a in ins.args]
    d = FPDef(op)
    d.rd = ["FPSCR" if (x == "fpscr" and op.startswith("sts")) else ("FPMODE" if x == "fpscr" else x.upper())
            for x in ins.fpr]
    fpw = [x.upper() for x in ins.fpw if x != "fpscr"]
    ir = [_R(x) for x in sorted(x for x in ins.reads if x[0] in "rv")]
    iw = [_R(x) for x in sorted(x for x in ins.writes if x[0] in "rv")]
    g = ins.group
    if g in ("LS", "CO") and op not in FE_OPS and not (op.startswith("fcmp")):
        d.ls = g == "LS"
        d.lsw = g == "LS" and bool(fpw)
        if ins.store:
            d.store = set(x for x in d.rd if x not in ("FPMODE", "FPSCR"))
            if op.startswith("sts") and "fpul" in low:
                d.store = {"FPUL"}
        if op == "sts" and "fpul" in low:
            d.sts_fpul, d.store = True, {"FPUL"}
            return g, _p1(3), 0, [], iw, 3, d
        if op in ("lds", "lds.l") and "fpscr" in low:
            d.wr = {"FPMODE": 4, "FPSCR": 4}
            d.res = _span("F1", 1, 3)
            return g, (_p2(1) if ins.load else _p1(1)), 0, ir, iw, 1, d
        if op == "sts" and "fpscr" in low:
            return g, _p1(3), 0, [], iw, 3, d
        if op == "lds" and "fpul" in low:
            d.wr = {"FPUL": 1}
            return g, _p1(1), 0, ir, [], 1, d
        if op == "lds.l":
            d.wr = {"FPUL": 2}
            return g, _p2(1), 0, ir, iw, 1, d
        if ins.load:
            d.wr = {r: 2 for r in fpw}
            return g, _p2(1), 0, ir, iw, 1, d
        if ins.store:
            return g, _p2(1), 0, ir, iw, 1, d
        # (register to register: fmov, fldi0 / 1, flds, fsts, fabs, fneg)
        d.wr = {r: 0 for r in fpw}
        return g, _p1(1), 0, [], [], 1, d
    # (FE, and the double FCMP (CO))
    d.fe = True
    d.comp = op not in ("fschg", "frchg")
    d.needs3 = ins.dbl or op in ("fipr", "ftrv")
    sr = None
    pat = _fe_pat()
    if op in ("fschg", "frchg"):
        d.wr, d.res = {"FPMODE": 1, "FPSCR": 4}, _R36
    elif op == "fipr":
        d.wr, d.res, pat = {fpw[0]: 4, "FPSCR": 5}, _R42, _fe_pat(f0=True)
    elif op == "ftrv":
        d.wr = {fpw[0]: 5, fpw[1]: 5, fpw[2]: 6, fpw[3]: 7, "FPSCR": 8}
        d.res, pat = _R43, _fe_pat(f0=True)
        d.war = 5
    elif op.startswith("fcmp"):
        if ins.dbl:
            d.wr, d.res, d.rate, sr = {"FPSCR": 5}, _R38, 2, 3
        else:
            d.wr, d.res, sr = {"FPSCR": 4}, _R36, 2
        pat = _fe_pat(sr)
    elif not ins.dbl:
        if op == "fdiv":
            d.wr = {fpw[0]: 12, "FPSCR": 13}
            d.res = _R36 + _span("F3", 0, 9) + [("F1", 9), ("F2", 10), ("FS", 11)]
            d.divsq = True
        elif op == "fsqrt":
            d.wr = {fpw[0]: 11, "FPSCR": 12}
            d.res = _R36 + _span("F3", 0, 8) + [("F1", 8), ("F2", 9), ("FS", 10)]
            d.divsq = True
        else:
            # (fadd fsub fmul fmac float ftrc; fsrra fsca: see above)
            d.wr = dict((r, 3) for r in fpw)
            d.wr["FPSCR"] = 4
            d.res = _R36
            d.ftrc_s = op == "ftrc"
    else:
        # (double precision: FR n+1 is the lower word, ready first)
        hi_lo = lambda a, b: {fpw[0]: b, fpw[1]: a} if len(fpw) == 2 else {fpw[0]: b}
        if op in ("fadd", "fsub", "fmul"):
            d.wr, d.res, d.war = hi_lo(7, 8), _R39, 2
            d.wr["FPSCR"] = 9
        elif op == "fdiv":
            d.wr = hi_lo(24, 25)
            d.wr["FPSCR"] = 26
            d.res = _R38 + _span("F3", 0, 22) + _span("F1", 20, 22) + _span("F2", 21, 23) + _span("FS", 22, 24)
            d.divsq = True
        elif op == "fsqrt":
            d.wr = hi_lo(23, 24)
            d.wr["FPSCR"] = 25
            d.res = _R38 + _span("F3", 0, 21) + _span("F1", 19, 21) + _span("F2", 20, 22) + _span("FS", 21, 23)
            d.divsq = True
        elif op in ("fcnvds", "ftrc"):
            d.wr, d.res = {"FPUL": 4, "FPSCR": 5}, _R38
        else:
            # (fcnvsd, float FPUL,DRn)
            d.wr, d.res = hi_lo(3, 4), _R38
            d.wr["FPSCR"] = 5
    if d.war:
        d.war_regs = [r for r in d.rd if r not in ("FPMODE", "FPSCR")]
    d.maxlat = max([v for k, v in d.wr.items() if k not in ("FPSCR", "FPMODE")] or [0])
    return ("CO" if g == "CO" else "FE"), pat, 0, [], ["SR"] if sr is not None else [], (sr or 1), d


class _Seq:
    __slots__ = ("pattern", "step", "po", "insn", "reads", "writes", "lat", "group", "stall", "idx", "fp")

    def stage(self):
        return self.pattern[self.step] & 15

    def lock(self):
        return self.pattern[self.step] & (F_L | F_LP)

    def result(self):
        return self.pattern[self.step] & F_R

    def kick(self):
        return self.pattern[self.step] >> 7

    def next_stage(self):
        if self.step + 1 >= len(self.pattern):
            return None
        v = self.pattern[self.step + 1]
        return (v & 15) if v else None


_DEF_CACHE = {}


def _sim_def_cached(ins):
    k = ins.text
    d = _DEF_CACHE.get(k)
    if d is None:
        d = _DEF_CACHE[k] = sim_def(ins)
    return d


def is_parallel(g1, g2):
    if g1 == "MT" and g2 == "MT":
        return True
    if g1 == "CO" or g2 == "CO":
        return False
    return g1 != g2


def _fp_issue_ok(sq, c, issued_now, issue_block, fready, fwar, resv):
    """may sq (an instruction leaving D in cycle c, in a run with FP instructions) issue: table 8.2's pairs, the issue
    rate before, and for an FP instruction its sources, output / anti-flow dependencies and blocks (see FPDef)"""
    if c < issue_block:
        return False
    d = sq.fp
    if issued_now:
        p = issued_now[-1]
        if (d is not None or p.fp is not None) and (len(issued_now) >= 2 or not is_parallel(p.group, sq.group)):
            return False
    if d is None:
        return True
    for r in d.rd:
        e = fready.get(r)
        if e is None:
            continue
        t0, lat, pd = e
        rt = t0 + lat
        if pd.comp and r in d.store:
            rt -= 1                     # (exception 1)
        if pd.ftrc_s and d.sts_fpul:
            rt = t0 + 1                 # (exception 9)
        if pd.ls and lat < 3 and d.needs3:
            rt = t0 + 3                 # (exception 3)
        if c < rt:
            return False
    if d.ls:
        for r in d.wr:
            e = fready.get(r)
            if e is not None and e[2].fe and c < e[0] + e[2].maxlat - (1 if e[2].divsq else 2):
                return False            # (output dependency)
            if d.lsw and fwar.get(r, -1) > c:
                return False            # (anti-flow dependency)
    for b, off in d.res:
        if (b, c + off) in resv:
            return False
    return True


def simulate(seq, limit=1000, taken=None):
    """each instruction's EX cycle (sh4-sim's numbering: the first pair's EX is cycle 2; an FP instruction's: its F0 /
    F1 / EX cycle) and the cycles until the last leaves the pipeline. taken: indices of branches taken (loops: their
    target's fetch, the instruction after them and their delay slot, 2 cycles after their D, table 8.3's branch
    latency; sh4-sim itself doesn't follow branches)"""
    defs = [_sim_def_cached(i) for i in seq]
    n = len(seq)
    ex = [-1] * n
    seqs = [None] * n
    in_flight = []
    provides = {}
    stage_lock = {}
    pc = po = cycle = 0
    # (the FPU's scoreboard, only when the run has FP instructions: integer runs go exactly as sh4-sim's)
    has_fp = any(len(d) > 6 for d in defs)
    fready, fwar, resv, issued_now = {}, {}, set(), []
    issue_block = 0
    block_at, dcyc = {}, None
    if taken:
        dcyc = [-1] * n
        for b in taken:
            nxt_i = b + 1 + (seq[b].op in DELAYED)
            if nxt_i < n:
                block_at[nxt_i] = b
    while True:
        if (not in_flight and pc == n) or cycle > limit:
            break
        toremove, toresult = [], []
        prevstall = None
        if has_fp:
            issued_now = []
        k = 0
        while k < len(in_flight):
            sq = in_flight[k]
            cur, nxt = sq.stage(), sq.next_stage()
            stalled = False
            # (an FE instruction after its issue goes on: its blocks were reserved then)
            fe_on = has_fp and sq.fp is not None and sq.fp.fe and cur != I_ and cur != D_
            nn = () if fe_on else [x for x in in_flight if x is not sq and x.stage() == nxt and x.po < sq.po]
            if fe_on:
                pass
            elif len(nn) == 2:
                sq.stall = stalled = True
            elif stage_lock.get(nxt) is not None and stage_lock.get(nxt) is not sq:
                stalled = True
            elif nxt != D_ and not all(is_parallel(x.group, sq.group) for x in nn):
                sq.stall = stalled = True
            elif (cur != I_ or sq.lat == 0) and any(x.idx != sq.idx and x.po < sq.po
                                                    for r in sq.reads for x in provides.get(r, ())):
                sq.stall = stalled = True
            elif cur != I_ and any(x.idx != sq.idx and x.po < sq.po for r in sq.writes for x in provides.get(r, ())):
                sq.stall = stalled = True
            elif prevstall is not None:
                sq.stall = stalled = True
            issuing = has_fp and cur == D_ and nxt is not None and sq is seqs[sq.idx][0]
            if issuing and not stalled and not _fp_issue_ok(sq, cycle, issued_now, issue_block, fready, fwar, resv):
                sq.stall = stalled = True
            if not stalled:
                sq.stall = False
                if issuing:
                    issued_now.append(sq)
                    d = sq.fp
                    if d is not None:
                        for r, lat_r in d.wr.items():
                            fready[r] = (cycle, lat_r, d)
                        for r in d.war_regs:
                            fwar[r] = cycle + d.war
                        for b, off in d.res:
                            resv.add((b, cycle + off))
                        if d.rate > 1:
                            issue_block = cycle + d.rate
                        ex[sq.idx] = cycle
                if dcyc is not None and cur == I_ and sq is seqs[sq.idx][0]:
                    dcyc[sq.idx] = cycle
                if sq.lock():
                    stage_lock[sq.stage()] = None
                sq.step += 1
                if sq.result():
                    toresult.append(sq)
                if sq.lock():
                    stage_lock[sq.stage()] = sq
                if sq.next_stage() is None:
                    toremove.append(sq)
                if sq.stage() in (EX_, SX_) and sq is seqs[sq.idx][0] and ex[sq.idx] < 0:
                    ex[sq.idx] = cycle
                cur_k = sq
                while cur_k.kick():
                    kq = seqs[cur_k.idx][cur_k.kick()]
                    if kq.lock():
                        stage_lock[kq.stage()] = kq
                    if kq.next_stage() is None:
                        toremove.append(kq)
                    in_flight.insert(in_flight.index(cur_k) + 1, kq)
                    k += 1
                    cur_k = kq
            if prevstall is None and sq.stall:
                prevstall = sq
            k += 1
        for sq in toresult:
            for r in sq.writes:
                lst = provides.get(r)
                if lst and sq in lst:
                    lst.remove(sq)
        for sq in toremove:
            if sq in in_flight:
                in_flight.remove(sq)
            if sq.lock():
                stage_lock[sq.stage()] = None
        in_i = sum(1 for x in in_flight if x.stage() == I_)
        for _ in range(2 - in_i):
            if pc == n:
                break
            if block_at and pc in block_at and (dcyc[block_at[pc]] < 0 or cycle < dcyc[block_at[pc]] + 2):
                break
            dd = defs[pc]
            g, pats, rs, rd, wr, lat = dd[:6]
            fpd = dd[6] if len(dd) > 6 else None
            lst = []
            for num, pat in enumerate(pats):
                q = _Seq()
                q.pattern, q.step, q.po, q.insn, q.idx = pat, 0, po + num, seq[pc], pc
                q.reads, q.writes, q.lat, q.group, q.stall = rd, wr, lat, g, False
                q.fp = fpd
                lst.append(q)
            seqs[pc] = lst
            po += len(pats)
            in_flight.append(lst[0])
            if rs != -1:
                for r in lst[rs].writes:
                    provides.setdefault(r, []).append(lst[rs])
            pc += 1
        cycle += 1
    return ex, cycle


def timing(seq):
    """EX cycles of a straight run, counted from 0 for the first's"""
    ex, _ = simulate(seq)
    return [e - 2 for e in ex]


def cycles(seq):
    """the handoff's measure: the first EX to the last, inclusive"""
    if not seq:
        return 0
    ex, _ = simulate(seq)
    return ex[-1] - ex[0] + 1


# ---------------------------------------------------------------------------------------------------------------------
# sh4-sim text: the forms its assembler takes
# ---------------------------------------------------------------------------------------------------------------------
def sim_text(lines, equs=None):
    out = []
    equs = equs or {}
    for line in lines:
        s = line.split("!")[0].strip()
        if not s or s.startswith("."):
            continue
        if s.endswith(":"):
            out.append(re.sub(r"[^A-Za-z0-9_]", "_", s[:-1]) + ":")
            continue
        ins = Ins(s)
        op, args = ins.op, list(ins.args)
        if ins.literal:
            args[0] = "@(4,PC)"
        for i, a in enumerate(args):
            for k, v in equs.items():
                a = re.sub(r"\b%s\b" % re.escape(k), str(v), a)
            if a.startswith("@") and not a.startswith("@(") and not a.startswith("@-") and not a.endswith("+") and \
                    i == len(args) - 1 and op.startswith("mov"):
                a = "@(0,%s)" % a[1:]
            if ins.label and a == ins.label:
                a = re.sub(r"[^A-Za-z0-9_]", "_", a)
            args[i] = a.replace(" ", "")
        if op in BR and ins.label is None and args:
            pass
        out.append(op + (" " + ",".join(args) if args else ""))
    return "\n".join(out)


# ---------------------------------------------------------------------------------------------------------------------
# the scheduler
# ---------------------------------------------------------------------------------------------------------------------
SCRATCH = ["r%d" % i for i in range(8)]


class Core:
    """what the scheduler knows of a core's conventions: registers that are always live, and what the places a
    handler leaves for read (anything not named reads every scratch register: safe)"""

    def __init__(self, pinned, dispatch, sym_live=None, call_live=None, ro_bases=(), frame_base="r15",
                 regs_bases=(), code_bases=(), equs=None, window_frame=()):
        self.pinned = set(pinned)
        self.dispatch = set(dispatch) | self.pinned          # (a jmp through a register not from a literal)
        self.sym_live = {k: set(v) | self.pinned for k, v in (sym_live or {}).items()}
        self.call_live = {k: set(v) | self.pinned for k, v in (call_live or {}).items()}
        self.all = set(SCRATCH) | self.pinned | {"T", "pr", "mac"}
        self.ro_bases = set(ro_bases)
        self.frame_base = frame_base
        self.regs_bases = set(regs_bases)
        self.code_bases = set(code_bases)
        self.equs = equs or {}
        # (frame slots holding a pointer to memory that's always mapped, a load through it with a masked index can't
        # fault: the 68000's window, the Z80's RAM; such loads may move above side exits)
        self.window_frame = set(window_frame)

    def jump_live(self, sym):
        if sym is None:
            return self.dispatch
        return self.sym_live.get(sym, self.all)

    def call_uses(self, sym):
        return self.call_live.get(sym, self.all - {"T"})


def _is_label(s):
    return s.endswith(":") and " " not in s


def _strip(line):
    return line.split("!")[0].strip()


class Item:
    """a line of a handler: a label, a directive / literal, or an instruction"""
    __slots__ = ("text", "kind", "ins", "name", "seg")

    def __init__(self, text, seg):
        self.text, self.seg = text, seg
        s = _strip(text)
        self.ins = None
        self.name = None
        if not s:
            self.kind = "blank"
        elif _is_label(s):
            self.kind, self.name = "label", s[:-1]
        elif s.startswith("."):
            self.kind = "dir"
        else:
            self.kind = "ins"
            self.ins = Ins(text.strip())


def _mem_class(ins, core):
    """('ro' | 'frame' | 'regs' | 'code' | 'heap', displacement or None) of an access, None for no access"""
    if ins.literal:
        return ("ro", None)
    if not (ins.load or ins.store):
        return None
    arg = ins.args[-1] if ins.store else ins.args[0]
    a = arg.replace(" ", "")
    m = re.match(r"^@\((\w+),(r\d+)\)$", a)
    base, disp = None, None
    if m and m.group(1) != "r0":
        disp, base = m.group(1), m.group(2)
        disp = str(core.equs.get(disp, disp))
    elif m:
        base = m.group(2)
    else:
        m = re.match(r"^@-?(r\d+)\+?$", a)
        if m:
            base, disp = m.group(1), ("0" if not a.startswith("@-") and not a.endswith("+") else None)
    # (the frame before the read-only bases: a core may list its frame pointer as read-only for loads, but a handler
    # that stores a slot must keep its loads of that slot in order: TCD / PLD's FR_D in the 65C816 core)
    if base == core.frame_base:
        return ("frame", disp)
    if base in core.ro_bases:
        return ("ro", None)
    if base in core.regs_bases:
        return ("regs", disp)
    if base in core.code_bases:
        return ("code", None)
    return ("heap", None)


def _mem_conflict(a, b):
    if a is None or b is None or a[0] == "ro" or b[0] == "ro":
        return False
    ca, cb = a[0], b[0]
    if ca == cb:
        if ca in ("frame", "regs") and a[1] is not None and b[1] is not None and a[1] != b[1]:
            try:
                return abs(int(a[1], 0) - int(b[1], 0)) < 4
            except ValueError:
                return True
        return True
    return {ca, cb} == {"code", "heap"}


def _split_labels(lines):
    """a label sharing its line with a literal or an instruction ("61: .long limit") on a line of its own"""
    out = []
    for l in lines:
        m = re.match(r"^\s*([A-Za-z0-9_.$]+):\s+(\S.*)$", l)
        if m and not _strip(l).startswith("!"):
            out.append(m.group(1) + ":")
            out.append("    " + m.group(2))
        else:
            out.append(l)
    return out


def _resolve_numeric(items):
    """numeric local labels (1: / 1f / 1b) renamed to unique ones"""
    defs = {}
    for i, it in enumerate(items):
        if it.kind == "label" and it.name.isdigit():
            defs.setdefault(it.name, []).append(i)
    if not defs:
        return
    names = {}
    owner = next((it.name for it in items if it.kind == "label" and not it.name.isdigit()), "x")
    for n, idxs in defs.items():
        for k, i in enumerate(idxs):
            names[i] = ".L%s_num%s_%d" % (owner.lstrip("."), n, k)
    for i, it in enumerate(items):
        if it.kind != "ins":
            continue
        # (a branch's target, or a literal load's / mova's label: "mov.l 61f, r0")
        ref = it.ins.label
        if not ref and (it.ins.literal or it.ins.op == "mova") and it.ins.args:
            ref = it.ins.args[0]
        if ref and re.match(r"^\d+[fb]$", ref):
            n, d = ref[:-1], ref[-1]
            cands = defs.get(n, [])
            tgt = [j for j in cands if (j > i if d == "f" else j < i)]
            if not tgt:
                continue
            j = min(tgt) if d == "f" else max(tgt)
            new = re.sub(r"(?<![\w.])%s(?![\w])" % re.escape(ref), names[j], it.text, count=1)
            items[i] = Item(new, it.seg)
    for i in names:
        items[i] = Item(names[i] + ":", items[i].seg)


class Block:
    __slots__ = ("idx", "items", "labels", "term", "slot", "succ", "target", "kind", "uses", "defs", "live_in",
                 "live_out", "exit_live", "seg")

    def __init__(self, idx):
        self.idx = idx
        self.items = []         # (instructions, in order, not the terminator)
        self.labels = []
        self.term = None        # (the control transfer, or None for a fall through)
        self.slot = None        # (its delay slot)
        self.succ = []          # (successor block indices)
        self.target = None      # (a branch's target label)
        self.kind = "fall"      # fall | cond | condslot | bra | exit | call | end
        self.exit_live = set()  # (what an exit reads)


def build_blocks(items, core, pool=()):
    """the handler's instructions in basic blocks (labels start one, branches and calls end one)"""
    lits = {}
    cur_lab = None
    for it in list(items) + list(pool):
        if it.kind == "label":
            cur_lab = it.name
        elif it.kind == "dir" and cur_lab and _strip(it.text).startswith(".long"):
            lits[cur_lab] = _strip(it.text).split(None, 1)[1].strip()
            cur_lab = None
        elif it.kind == "ins":
            cur_lab = None
    blocks = []
    b = Block(0)
    blocks.append(b)
    i = 0
    n = len(items)
    pending_labels = []
    while i < n:
        it = items[i]
        if it.kind == "label":
            if b.items or b.term or b.labels and False:
                nb = Block(len(blocks))
                blocks.append(nb)
                b = nb
            b.labels.append(it.name)
            i += 1
            continue
        if it.kind != "ins":
            i += 1
            continue
        ins = it.ins
        op = ins.op
        if op in DELAYED:
            slot = None
            j = i + 1
            while j < n and items[j].kind != "ins":
                j += 1
            slot = items[j].ins if j < n else Ins("nop")
            b.term, b.slot = ins, slot
            if op in ("bt/s", "bf/s"):
                b.kind, b.target = "condslot", ins.label
            elif op == "bra":
                b.kind, b.target = "bra", ins.label
            elif op in ("jsr", "bsr", "bsrf"):
                b.kind = "call"
            else:
                b.kind = "exit"
            i = j + 1
            nb = Block(len(blocks))
            blocks.append(nb)
            b = nb
            continue
        if op in ("bt", "bf"):
            b.term, b.kind, b.target = ins, "cond", ins.label
            nb = Block(len(blocks))
            blocks.append(nb)
            b = nb
            i += 1
            continue
        b.items.append(ins)
        i += 1
    lab = {}
    for b in blocks:
        for l in b.labels:
            lab[l] = b.idx
    for b in blocks:
        nxt = b.idx + 1 if b.idx + 1 < len(blocks) else None
        if b.kind in ("fall", "call"):
            b.succ = [nxt] if nxt is not None else []
        elif b.kind in ("cond", "condslot"):
            b.succ = ([nxt] if nxt is not None else []) + ([lab[b.target]] if b.target in lab else [])
        elif b.kind == "bra":
            b.succ = [lab[b.target]] if b.target in lab else []
        else:
            b.succ = []
        # (what leaves the handler reads)
        if b.kind == "exit":
            reg = sorted(regs_in(b.term.args[0]))[0] if b.term.args else None
            sym = None
            if b.term.op == "rts":
                b.exit_live = {"r0", "pr"} | core.pinned
            else:
                # (the register's last load in the block from a literal: the symbol it jumps to)
                for ins in reversed(b.items):
                    if reg in ins.writes:
                        if ins.literal:
                            sym = lits.get(ins.args[0], "?")
                        else:
                            sym = None if ins.load else "?"
                        break
                else:
                    sym = "?"
                b.exit_live = core.jump_live(sym) | ({reg} if reg else set())
        elif b.kind in ("cond", "condslot", "bra") and b.target not in lab:
            b.exit_live = core.jump_live(b.target)
        elif b.kind == "call" and b.term.op == "bsr":
            # (a call to a label: FrNES's rd_abs / wr_abs)
            b.exit_live = core.call_uses(b.term.label)
        elif b.kind == "call":
            reg = sorted(regs_in(b.term.args[0]))[0] if b.term.args else None
            sym = None
            for ins in reversed(b.items):
                if reg in ins.writes:
                    sym = lits.get(ins.args[0], "?") if ins.literal else "?"
                    break
            b.exit_live = core.call_uses(sym) | ({reg} if reg else set())
    return blocks, lab


def _ins_rw(ins):
    return ins.reads, ins.writes


def liveness(blocks):
    """live_in / live_out of each block (a call: its uses read, r0 / T / pr written, the rest live through)"""
    for b in blocks:
        uses, defs = set(), set()
        seq = list(b.items)
        if b.term is not None and b.kind != "call":
            seq.append(b.term)
        if b.slot is not None and b.kind != "call":
            seq.append(b.slot)
        if b.kind == "call":
            seq.append(b.slot)
        for ins in seq:
            uses |= ins.reads - defs
            defs |= ins.writes
        if b.kind == "call":
            uses |= b.exit_live - defs
            defs |= {"r0", "T", "pr"}
        b.uses, b.defs = uses, defs
        b.live_in, b.live_out = set(), set()
    changed = True
    while changed:
        changed = False
        for b in reversed(blocks):
            out = set(b.exit_live) if b.kind in ("exit",) else set()
            if b.kind in ("cond", "condslot", "bra") and b.exit_live:
                out |= b.exit_live
            for s in b.succ:
                out |= blocks[s].live_in
            inn = b.uses | (out - b.defs)
            if out != b.live_out or inn != b.live_in:
                b.live_out, b.live_in = out, inn
                changed = True


def live_before(block, k):
    """the registers live before the block's k-th instruction (k = len(items): before the terminator)"""
    live = set(block.live_out)
    seq = list(block.items)
    tail = []
    if block.kind == "call":
        live = (live - {"r0", "T", "pr"}) | block.exit_live
        tail = [block.term, block.slot]
    else:
        if block.slot is not None:
            tail.append(block.slot)
        if block.term is not None:
            tail.insert(0, block.term)
    for ins in reversed(tail):
        live = (live - ins.writes) | ins.reads
    for ins in reversed(seq[k:]):
        live = (live - ins.writes) | ins.reads
    return live


COLD_EXIT = re.compile(r"_(out|restart\d+|exc\d+|fault\d+|jump)$")


class Node:
    __slots__ = ("ins", "kind", "slot", "live", "orig", "reads", "writes", "mem", "store", "safe", "weight", "text",
                 "fpw")

    def __init__(self, ins, kind, orig, core, slot=None, live=None, weight=0.0):
        self.ins, self.kind, self.orig, self.slot, self.live, self.weight = ins, kind, orig, slot, live, weight
        self.reads = set(ins.reads) | (slot.reads if slot is not None else set())
        self.writes = set(ins.writes) | (slot.writes if slot is not None else set())
        ms = [m for m in (_mem_class(ins, core), _mem_class(slot, core) if slot is not None else None) if m]
        self.mem = ms
        self.store = ins.store or (slot is not None and slot.store)
        self.safe = (all(m[0] != "heap" for m in ms) or "! win" in ins.text) and not self.store
        self.text = [ins.text] + ([slot.text] if slot is not None else [])
        # (writes FP state: no exit's liveness says what it reads of it, so it never crosses a side exit)
        self.fpw = any(i.fp and i.fpw for i in (ins, slot) if i is not None)


def superblocks(blocks, lab):
    """chains of blocks along fall throughs out of conditional branches into blocks no other branch enters"""
    refs = {}
    for b in blocks:
        for s in b.succ:
            refs[s] = refs.get(s, 0) + 1
    chains, seen = [], set()
    for b in blocks:
        if b.idx in seen:
            continue
        chain = [b]
        seen.add(b.idx)
        cur = b
        while cur.kind in ("cond", "condslot", "fall") and cur.idx + 1 < len(blocks):
            nxt = blocks[cur.idx + 1]
            # (entered only by this fall through: no label another branch goes to)
            entered = any(cur.idx + 1 in o.succ and o is not cur for o in blocks)
            if entered or nxt.idx in seen:
                break
            chain.append(nxt)
            seen.add(nxt.idx)
            cur = nxt
        chains.append(chain)
    return chains


def mark_window_loads(chain, core):
    """loads through a register loaded from a window_frame slot (@(r0, rW) or @rW) tagged ! win: they can't fault"""
    if not core.window_frame:
        return
    win = set()
    for b in chain:
        for k, ins in enumerate(b.items):
            if ins.load and not ins.literal and ins.base and ins.base <= (win | {"r0"}) and ins.base & win and \
                    "! win" not in ins.text:
                b.items[k] = ins = Ins(ins.text.rstrip() + "    ! win")
            m = re.match(r"^@\((\w+),\s*r15\)$", ins.args[0].replace(" ", "")) if ins.op == "mov.l" and ins.args else None
            if m and str(core.equs.get(m.group(1), m.group(1))) in {str(x) for x in core.window_frame}:
                win.add(ins.args[1])
                continue
            win -= ins.writes
        if b.term is not None:
            win -= b.term.writes
        if b.kind == "call":
            win = set()


def chain_nodes(chain, blocks, core, exit_weight):
    """a chain's instructions as nodes: ops, side exits (a branch with what its target reads) and the end"""
    mark_window_loads(chain, core)
    nodes = []
    k = 0
    for bi, b in enumerate(chain):
        for ins in b.items:
            nodes.append(Node(ins, "op", k, core))
            k += 1
        if b.kind in ("cond", "condslot"):
            if bi + 1 < len(chain):
                tl = blocks[[s for s in b.succ if s != b.idx + 1][0]].live_in if b.target and \
                    any(s != b.idx + 1 for s in b.succ) else b.exit_live
                w = exit_weight(b.target)
                nodes.append(Node(b.term, "branch", k, core, slot=b.slot if b.kind == "condslot" else None,
                                  live=set(tl), weight=w))
            else:
                # (the chain ends at a conditional branch: it stays last)
                nodes.append(Node(b.term, "end", k, core, slot=b.slot if b.kind == "condslot" else None))
            k += 1
        elif b.kind in ("exit", "bra", "call"):
            nodes.append(Node(b.term, "end", k, core, slot=b.slot))
            k += 1
    return nodes


def deps(nodes):
    """for each node, the earlier nodes it must follow"""
    n = len(nodes)
    pred = [set() for _ in range(n)]
    for j in range(n):
        y = nodes[j]
        for i in range(j):
            x = nodes[i]
            need = False
            if (x.writes & y.reads) or (x.reads & y.writes) or (x.writes & y.writes):
                need = True
            elif (x.store or y.store) and any(_mem_conflict(a, b) for a in x.mem for b in y.mem):
                need = True
            elif x.kind == "end" or y.kind == "end":
                need = True
            elif x.kind == "branch" and y.kind == "branch":
                need = True
            elif x.kind == "branch":
                # (y hoisted above the side exit: it must not write what the exit's target reads, nor store, nor
                # load what could fault)
                if not y.safe or (y.writes & x.live) or y.kind != "op" or y.fpw:
                    need = True
            elif y.kind == "branch":
                # (x sunk below the side exit: only when the target doesn't read what it writes and it doesn't store)
                if x.store or (x.writes & y.live) or x.fpw:
                    need = True
            if need:
                pred[j].add(i)
    return pred


def _flat(nodes, order):
    out = []
    for i in order:
        nd = nodes[i]
        out.append(nd.ins)
        if nd.slot is not None:
            out.append(nd.slot)
    return out


def cost(nodes, order):
    """the model's cycles to the chain's end, plus each side exit's cycle by its weight"""
    seq = _flat(nodes, order)
    ex, _ = simulate(seq)
    pos, c = 0, 0.0
    end = None
    for i in order:
        nd = nodes[i]
        e = ex[pos]
        if nd.kind == "branch":
            c += nd.weight * e
        elif nd.kind == "end":
            end = e
        pos += 1 + (nd.slot is not None)
    if end is None:
        end = ex[-1] if ex else 0
    return end + c


def _prio(nodes, pred):
    n = len(nodes)
    succ = [[] for _ in range(n)]
    for j in range(n):
        for i in pred[j]:
            succ[i].append(j)
    prio = [0] * n
    for i in range(n - 1, -1, -1):
        lat = 2 if nodes[i].ins.load else 1
        prio[i] = lat + max([prio[j] for j in succ[i]] + [0])
    return prio


def list_schedule(nodes, pred, prio, mode, rnd=None):
    n = len(nodes)
    done, order = set(), []
    while len(order) < n:
        cand = [i for i in range(n) if i not in done and pred[i] <= done]
        if mode == "orig":
            pick = min(cand)
        else:
            scored = []
            for c in cand:
                seq = _flat(nodes, order + [c])
                ex, _ = simulate(seq)
                e = ex[-1 - (nodes[c].slot is not None)]
                r = rnd.random() if rnd else 0
                if mode == "ex":
                    key = (e, -prio[c], r, c)
                elif mode == "prio":
                    key = (-prio[c], e, r, c)
                else:   # (weighted mix)
                    key = (e - 0.5 * prio[c], r, c)
                # (side exits as early as their weight asks)
                if nodes[c].kind == "branch":
                    key = (key[0] - nodes[c].weight * 4,) + key[1:]
                scored.append((key, c))
            pick = min(scored)[1]
        done.add(pick)
        order.append(pick)
    return order


def local_search(nodes, pred, order, c, passes):
    """moves of one node to another place its dependencies allow, kept while the cost falls"""
    n = len(nodes)
    succ = [set() for _ in range(n)]
    for j in range(n):
        for i in pred[j]:
            succ[i].add(j)
    for _ in range(passes):
        improved = False
        for v in range(n):
            pos = order.index(v)
            rest = order[:pos] + order[pos + 1:]
            # (where v may go: after its last predecessor, before its first successor)
            lo = max([rest.index(p) + 1 for p in pred[v]] + [0])
            hi = min([rest.index(q) for q in succ[v]] + [len(rest)])
            bestp, bestc = None, c
            for p in range(lo, hi + 1):
                if p == pos:
                    continue
                cand = rest[:p] + [v] + rest[p:]
                cc = cost(nodes, cand)
                if cc < bestc - 1e-9:
                    bestp, bestc = p, cc
            if bestp is not None:
                order = rest[:bestp] + [v] + rest[bestp:]
                c = bestc
                improved = True
        if not improved:
            break
    return order, c


def schedule_chain(nodes, tries=4, seed=1, improve=0):
    import random
    n = len(nodes)
    base = list(range(n))
    if n < 3:
        return base, cost(nodes, base), cost(nodes, base)
    pred = deps(nodes)
    prio = _prio(nodes, pred)
    best, bc = base, cost(nodes, base)
    c0 = bc
    rnd = random.Random(seed)
    for mode in ["ex", "prio", "mix"] + ["ex"] * max(0, tries - 3):
        o = list_schedule(nodes, pred, prio, mode, rnd if mode == "ex" and tries > 3 else None)
        c = cost(nodes, o)
        if c < bc - 1e-9:
            best, bc = o, c
    if improve:
        best, bc = local_search(nodes, pred, best, bc, improve)
    # (a check: every dependency kept)
    pos = {v: k for k, v in enumerate(best)}
    for j in range(n):
        for i in pred[j]:
            assert pos[i] < pos[j], "dependency broken"
    return best, c0, bc



CONFIGS = ((), ("virt",), ("imm", "virt"), ("imm", "table", "virt"), ("imm", "fetch", "virt", "keepv"),
           ("imm", "fetch", "table", "virt", "keepv"), ("imm", "imm2", "virt"), ("imm", "imm2", "fetch", "virt", "keepv"),
           ("imm", "imm2", "fetch", "table", "virt", "keepv"), ("imm", "imm2", "virt", "keepv"))
CONFIGS_COLD = ((), ("virt",))
if os.environ.get("GEN_SCHED_PREF", "0") == "1":
    CONFIGS = CONFIGS + (("imm", "table", "pref", "virt"), ("imm", "table", "pref", "fetch", "virt", "keepv"),
                         ("imm", "imm2", "table", "pref", "fetch", "virt", "keepv"), ("imm", "imm2", "table", "pref", "virt"))


CHECK = {}


def hot_path(lines):
    """(instructions, the model's cycles) along the handler's usual path: from its entry through branches not taken
    (and bra), to its first way out"""
    seq, i, seen = [], 0, set()
    while i < len(lines):
        s = _strip(lines[i])
        i += 1
        if not s or s.endswith(":") or s.startswith("."):
            continue
        ins = Ins(s)
        seq.append(ins)
        if ins.op in DELAYED and ins.op not in ("bt/s", "bf/s"):
            while i < len(lines):
                s = _strip(lines[i])
                i += 1
                if s and not s.endswith(":") and not s.startswith("."):
                    seq.append(Ins(s))
                    break
            if ins.op == "bra" and ins.label not in seen:
                seen.add(ins.label)
                j = [k for k, l in enumerate(lines) if _strip(l) == ins.label + ":"]
                if j:
                    i = j[0] + 1
                    continue
            break
    ex, _ = simulate(seq)
    return len(seq), (ex[-1] - ex[0] + 1) if ex else 0


def schedule_handler(lines, core, exit_weight=None, tries=4, stats=None, configs=CONFIGS, improve=0,
                     check_stats=CHECK, prof=None, tail=False):
    """tail: copy the code after slow paths' joins into them ('auto': with and without, the faster usual path)"""
    if tail == "auto":
        a_stats, b_stats = [], []
        a = _schedule_handler(lines, core, exit_weight, tries, a_stats, configs, improve, check_stats, prof, False)
        b = _schedule_handler(lines, core, exit_weight, tries, b_stats, configs, improve, check_stats, prof, True)
        pick_b = hot_path(b)[1] < hot_path(a)[1]
        if stats is not None:
            stats.extend(b_stats if pick_b else a_stats)
        return b if pick_b else a
    return _schedule_handler(lines, core, exit_weight, tries, stats, configs, improve, check_stats, prof, tail)


def _schedule_handler(lines, core, exit_weight=None, tries=4, stats=None, configs=CONFIGS, improve=0,
                      check_stats=CHECK, prof=None, tail=False):
    """a handler's lines (its body and cold part as the generator writes them) with each chain scheduled"""
    if exit_weight is None:
        def exit_weight(label):
            if label is None or COLD_EXIT.search(label) or not label.startswith(".L"):
                return 0.0
            return 0.25
    # (the head: blank lines, .align and the handler's own label stay first; the literal pool stays last)
    items = [Item(l, 0) for l in _split_labels(lines)]
    _resolve_numeric(items)
    pool_at = len(items)
    for i in range(len(items) - 1, -1, -1):
        it = items[i]
        if it.kind == "ins":
            break
        if it.kind == "dir" and _strip(it.text).startswith(".align"):
            pool_at = i
    code, pool = items[:pool_at], items[pool_at:]
    head = []
    while code and code[0].kind in ("blank", "dir"):
        head.append(code.pop(0))
    name = next((it.name for it in code if it.kind == "label"), "x")
    _branch_ids(code)
    code = _tagged(code)
    if prof is not None:
        code = layout(code, core, prof, name.lstrip("."))
    if tail:
        code = tail_duplicate(code, core, name)
    _branch_ids(code)
    blocks, lab = build_blocks(code, core, pool)
    liveness(blocks)
    chains = superblocks(blocks, lab)
    pcnt = None
    if prof:
        pcnt, ptaken, pruns = block_counts(blocks, lab, prof)
    out = [it.text for it in head]
    refs = set()
    for b in blocks:
        if b.target:
            refs.add(b.target)
    # (labels the code refers to some other way: literals, mova)
    for it in code + pool:
        if it.kind in ("ins", "dir"):
            for w in re.findall(r"\.L\w+", _strip(it.text)):
                refs.add(w)
    first_label = True
    total0 = total1 = 0.0
    for chain in chains:
        for li, l in enumerate(chain[0].labels):
            if l in refs or (first_label and not out[len(head):]):
                out.append(l + ":")
        first_label = False
        if not any(b.items or b.term for b in chain):
            continue
        ew = exit_weight
        if pcnt is not None and pcnt[chain[0].idx] > 0:
            # (a side exit weighs what share of the chain's runs leave by it)
            start = pcnt[chain[0].idx]
            bw = {}
            for b in chain:
                if b.kind in ("cond", "condslot") and b.idx in pruns and pruns[b.idx]:
                    bw[b.target] = bw.get(b.target, 0.0) + ptaken[b.idx] / start
            ew = (lambda bw: lambda label: bw.get(label, 0.0))(bw)
        nodes = chain_nodes(chain, blocks, core, ew)
        c_orig = cost(nodes, list(range(len(nodes))))
        last = chain[-1]
        after = set(last.live_out)
        if last.kind in ("exit", "call"):
            after |= last.exit_live
        _CORE_FOR_RENAME[0] = core
        best = None
        best_pref = None
        for cfg in configs:
            cand = list(nodes)
            skip = False
            for rw in [x for x in ("imm", "imm2", "table", "pref", "fetch") if x in cfg]:
                if rw == "imm":
                    cand, _ = rw_imm_copy(cand, after, core)
                elif rw == "table":
                    cand, _ = rw_table(cand, after, core)
                elif rw == "pref":
                    cand, npf = rw_pref(cand, after, core)
                    if not npf:
                        skip = True
                elif rw == "fetch":
                    cand, _ = rw_fetch(cand, after, core, ["v999"])
                elif rw == "imm2":
                    cand, _ = rw_imm_any(cand, after, core, ["v%d" % (900 + i) for i in range(16)])
            if skip:
                continue
            virt = "virt" in cfg
            if virt:
                cand, _ = virtualize(cand, after, core)
                cand = coalesce(cand, after, core, phys="keepv" not in cfg)
                cand = clean(cand, after, core)
            order, _, c1 = schedule_chain(cand, tries=tries, improve=improve)
            if virt or any(r in cfg for r in ("fetch", "imm2")):
                alloc = allocate(cand, order, after, core)
                if alloc is None:
                    continue
                cand = alloc
                c1 = cost(cand, order)
            if best is None or c1 < best[2] - 1e-9:
                best = (cand, order, c1)
            if "pref" in cfg and (best_pref is None or c1 < best_pref[2] - 1e-9):
                best_pref = (cand, order, c1)
        if best_pref is not None and PREF:
            # (the prefetch's gain is a cache miss hidden, which the model doesn't see: taken when it applies)
            best = best_pref
        if best is None:
            order = list(range(len(nodes)))
            best = (nodes, order, cost(nodes, order))
        ok = verify(nodes, best[0], best[1], after, core.equs)
        if ok is False:
            # (the check failed: the chain stays as it was, and says so)
            sys.stderr.write("sh4_sched: chain at %s failed the check, left as it was\n" % (chain[0].labels or ["?"])[0])
            order = list(range(len(nodes)))
            best = (nodes, order, cost(nodes, order))
            if check_stats is not None:
                check_stats["failed"] = check_stats.get("failed", 0) + 1
        elif ok is None and check_stats is not None:
            check_stats["unchecked"] = check_stats.get("unchecked", 0) + 1
        elif check_stats is not None:
            check_stats["checked"] = check_stats.get("checked", 0) + 1
        nodes, order, c1 = best
        c0 = c_orig
        if not (chain[0].labels and COLD_EXIT.search(chain[0].labels[0])):
            total0 += c0
            total1 += c1
        for i in order:
            for t in nodes[i].text:
                out.append("    " + t.strip())
        # (a chain ending without a transfer falls into the next chain's first block)
    out += [it.text for it in pool]
    if stats is not None:
        stats.append((total0, total1))
    return out



# ---------------------------------------------------------------------------------------------------------------------
# renaming: values whose whole life is inside a chain move to scratch registers nothing else in the chain uses and no
# exit reads, so their reuse of a register (r0 above all) no longer orders the chain
# ---------------------------------------------------------------------------------------------------------------------
def _fixed_regs(ins):
    """registers an instruction names by its form (they can't be renamed): r0 of #imm logic, @(r0, rn), the r0
    forms of mov.b / mov.w @(disp, rn), mova"""
    op, args = ins.op, ins.args
    f = set()
    if args and args[0].startswith("#") and op in ("and", "or", "xor", "tst", "cmp/eq"):
        f.add("r0")
    for a in args:
        if re.match(r"^@\(\s*r0\s*,", a):
            f.add("r0")
    if op in ("mov.b", "mov.w") and any(re.match(r"^@\(\s*[^r(][^,]*,", a) for a in args):
        f.add("r0")
    if op == "mova":
        f.add("r0")
    return f


def _rename_text(text, mapping):
    """the instruction's text with its registers renamed (mapping: old -> new)"""
    if not mapping:
        return text
    pre = re.match(r"^(\s*\S+\s*)(.*)$", text)
    head, rest = pre.group(1), pre.group(2)
    return head + _REG.sub(lambda m: mapping.get(m.group(1), m.group(1)), rest)


def rename_chain(nodes, live_after, free_pool=None):
    """nodes renamed in place (new Ins): returns how many values moved"""
    scratch = set(SCRATCH)
    # (webs: a write starts a value, a read-and-write instruction joins its read value and its written one)
    parent = {}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    cur = {}
    occ = []          # (node, reg, web) for every reference
    fixed_web = set()
    counter = [0]

    def new_web(r):
        counter[0] += 1
        w = (r, counter[0])
        parent[w] = w
        return w

    for r in scratch:
        cur[r] = ("in", r)
        parent[cur[r]] = cur[r]
        fixed_web.add(cur[r])
    referenced = set()
    for k, nd in enumerate(nodes):
        ins_list = [nd.ins] + ([nd.slot] if nd.slot is not None else [])
        regs_r = set()
        regs_w = set()
        fixed = set()
        for ins in ins_list:
            regs_r |= {r for r in ins.reads if r in scratch}
            regs_w |= {r for r in ins.writes if r in scratch}
            fixed |= _fixed_regs(ins)
        referenced |= regs_r | regs_w
        webs_here = {}
        for r in regs_r:
            webs_here[r] = cur[r]
            occ.append((k, r, cur[r]))
        for r in regs_w:
            if r in regs_r:
                w = cur[r]
            else:
                w = new_web(r)
            cur[r] = w
            occ.append((k, r, w))
            if r in webs_here:
                union(webs_here[r], w)
        if nd.kind != "op" or nd.slot is not None:
            for r in regs_r | regs_w:
                fixed_web.add(cur[r])
                if r in webs_here:
                    fixed_web.add(webs_here[r])
        for r in fixed:
            if r in regs_r:
                fixed_web.add(webs_here[r])
            if r in regs_w:
                fixed_web.add(cur[r])
        # (a side exit: what its target reads stays where it is)
        if nd.kind == "branch":
            for r in nd.live:
                if r in scratch:
                    fixed_web.add(cur[r])
    for r in live_after:
        if r in scratch:
            fixed_web.add(cur[r])
    fixed_roots = {find(w) for w in fixed_web}
    # (registers free in the whole chain: never referenced, read by no exit)
    exits_live = set(live_after)
    for nd in nodes:
        if nd.kind == "branch":
            exits_live |= nd.live
    free = [r for r in (free_pool or SCRATCH) if r not in referenced and r not in exits_live]
    if not free:
        return 0
    webs = {}
    use_count = {}
    seen_roots = set()
    for k, r, w in occ:
        root = find(w)
        if root not in seen_roots:
            seen_roots.add(root)
            use_count[r] = use_count.get(r, 0) + 1
        if root in fixed_roots:
            continue
        webs.setdefault(root, set()).add(k)
    # (the webs of the most used registers first: r0 above all)
    order = sorted(webs, key=lambda w: (-(w[0] == "r0"), -use_count.get(w[0], 0), w[1]))
    moved = 0
    mapping_by_node = {}
    for root in order:
        if not free:
            break
        if use_count.get(root[0], 0) < 2:
            # (a register with one value in the chain has no false dependencies to break)
            continue
        f = free.pop(0)
        use_count[root[0]] -= 1
        for k, r, w in occ:
            if find(w) == root:
                mapping_by_node.setdefault(k, {})[r] = f
        moved += 1
    for k, mp in mapping_by_node.items():
        nd = nodes[k]
        new_ins = Ins(_rename_text(nd.ins.text, mp))
        nodes[k] = Node(new_ins, nd.kind, nd.orig, _CORE_FOR_RENAME[0], slot=nd.slot, live=nd.live,
                        weight=nd.weight)
    return moved


_CORE_FOR_RENAME = [None]



# ---------------------------------------------------------------------------------------------------------------------
# rewrites that free r0 or let the next opcode's fetch move up (each tried, kept when the model says so)
# ---------------------------------------------------------------------------------------------------------------------
def _refs(nd, r):
    rd = any(r in i.reads for i in ([nd.ins] + ([nd.slot] if nd.slot else [])))
    wr = any(r in i.writes for i in ([nd.ins] + ([nd.slot] if nd.slot else [])))
    return rd, wr


def _dead_after(nodes, k, r, live_after):
    """r's value after node k is read by nothing (nodes after k, exits, what follows the chain)"""
    for nd in nodes[k + 1:]:
        if nd.kind == "branch" and r in nd.live:
            return False
        rd, wr = _refs(nd, r)
        if rd:
            return False
        if wr:
            return True
    return r not in live_after


def _mk(text, like, core):
    return Node(Ins(text), "op", like.orig, core)


def rw_imm_copy(nodes, live_after, core):
    """mov rA, r0; and / or / xor / tst #imm, r0 (the copy read by nothing else) -> mov #imm, r0; op rA, r0 (r0 no
    longer named by the form: renaming can move it)"""
    out = list(nodes)
    n = 0
    k = 0
    while k < len(out) - 1:
        a = out[k]
        if a.kind == "op" and a.ins.op == "mov" and len(a.ins.args) == 2 and a.ins.args[1] == "r0" and \
                re.match(r"^r\d+$", a.ins.args[0]) and a.ins.args[0] != "r0":
            src = a.ins.args[0]
            # (the next node naming r0 or src)
            j = k + 1
            while j < len(out) and not any(_refs(out[j], "r0")) and not _refs(out[j], src)[1] and \
                    out[j].kind == "op":
                j += 1
            if j < len(out) and out[j].kind == "op":
                b = out[j]
                op, args = b.ins.op, b.ins.args
                if op in ("and", "or", "xor", "tst") and len(args) == 2 and args[0].startswith("#") and \
                        args[1] == "r0":
                    imm = int(args[0][1:], 0)
                    ok_imm = 0 <= imm <= 127
                    if op == "tst" and not _dead_after(out, j, "r0", live_after):
                        ok_imm = False
                    if op == "and" and imm == 0xff:
                        out[k] = _mk("extu.b  %s, r0" % src, a, core)
                        del out[j]
                        n += 1
                        continue
                    if ok_imm:
                        out[k] = _mk("mov     #%d, r0" % imm, a, core)
                        out[j] = _mk("%-7s %s, r0" % (op, src), b, core)
                        n += 1
        k += 1
    return out, n


def rw_table(nodes, live_after, core):
    """the dispatch's mov.l @(r0, r13), rN -> add r13, r0; mov.l @r0, rN (one more instruction, r0 renamable)"""
    out = list(nodes)
    n = 0
    for k, nd in enumerate(out):
        if nd.kind == "op" and nd.ins.op == "mov.l" and re.match(r"^@\(r0,\s*r13\)$", nd.ins.args[0]) and \
                _dead_after(out, k, "r0", live_after):
            dst = nd.ins.args[1]
            out[k:k + 1] = [_mk("add     r13, r0", nd, core), _mk("mov.l   @r0, %s" % dst, nd, core)]
            n += 1
            break
    return out, n


def rw_pref(nodes, live_after, core):
    """after rw_table: pref @rX on the table entry as soon as its address is known, the load after it marked ! pf"""
    out = list(nodes)
    for k, nd in enumerate(out):
        if nd.kind == "op" and nd.ins.op == "add" and nd.ins.args[0] == "r13" and k + 1 < len(out):
            nx = out[k + 1]
            rx = nd.ins.args[1]
            if nx.kind == "op" and nx.ins.op == "mov.l" and nx.ins.args[0].replace(" ", "") == "@" + rx:
                out[k + 1] = Node(Ins(nx.ins.text.rstrip() + "    ! pf"), "op", nx.orig, core)
                out.insert(k + 1, _mk("pref    @%s" % rx, nd, core))
                return out, 1
    return nodes, 0


def rw_fetch(nodes, live_after, core, free):
    """the next opcode's fetch, the chain's last mov.x @r11+, R -> mov.x @r11, vF; add #size, r11, R's value (and what
    its read-and-write instructions make of it) on vF, and mov vF, R before the end when what follows reads R: the
    fetch can then move above the side exits and the current opcode's last use"""
    if not free or not nodes or nodes[-1].kind != "end":
        return nodes, 0
    out = list(nodes)
    k = None
    for i in range(len(out) - 2, -1, -1):
        nd = out[i]
        if nd.kind == "op" and nd.ins.op in ("mov.b", "mov.w", "mov.l") and \
                nd.ins.args[0].replace(" ", "") == "@r11+" and re.match(r"^r[0-7]$", nd.ins.args[1]):
            k = i
            break
    if k is None:
        return nodes, 0
    R = out[k].ins.args[1]
    size = {"mov.b": 1, "mov.w": 2, "mov.l": 4}[out[k].ins.op]
    f = free[0]
    new = [_mk("%-7s @r11, %s" % (out[k].ins.op, f), out[k], core), _mk("add     #%d, r11" % size, out[k], core)]
    rest = []
    live = True          # (R still holds the fetched value, on f)
    for nd in out[k + 1:-1]:
        rd, wr = _refs(nd, R)
        if live and (rd or wr):
            if nd.kind != "op" or (wr and not rd) or _fixed_regs(nd.ins) & {R}:
                if rd:
                    return nodes, 0
                live = False
            else:
                nd = Node(Ins(_rename_text(nd.ins.text, {R: f})), nd.kind, nd.orig, core)
        elif live and nd.kind == "branch" and R in nd.live:
            return nodes, 0
        rest.append(nd)
    endnd = out[-1]
    tail = []
    if live and (any(_refs(endnd, R)) and _refs(endnd, R)[0] or R in live_after):
        tail = [_mk("mov     %s, %s" % (f, R), endnd, core)]
    out = out[:k] + new + rest + tail + [endnd]
    return out, 1


def _chain_free(nodes, live_after):
    referenced = set()
    exits_live = set(live_after)
    for nd in nodes:
        for i in [nd.ins] + ([nd.slot] if nd.slot else []):
            referenced |= i.reads | i.writes
        if nd.kind == "branch":
            exits_live |= nd.live
    return [r for r in SCRATCH if r not in referenced and r not in exits_live]



def rw_imm_any(nodes, live_after, core, free):
    """and / or / xor #imm, r0 -> mov #imm, rT; op rT, r0 and tst #imm, r0 -> mov #imm, rT; tst r0, rT (one more
    instruction each, r0 no longer named by the form) with a free rT, while free registers last"""
    out = list(nodes)
    n = 0
    free = list(free)
    for k in range(len(out)):
        nd = out[k]
        if not free:
            break
        if nd.kind != "op":
            continue
        op, args = nd.ins.op, nd.ins.args
        if op in ("and", "or", "xor", "tst") and len(args) == 2 and args[0].startswith("#") and args[1] == "r0":
            imm = int(args[0][1:], 0)
            if not 0 <= imm <= 127:
                continue
            t = free.pop(0)
            if op == "tst":
                out[k] = [_mk("mov     #%d, %s" % (imm, t), nd, core), _mk("tst     r0, %s" % t, nd, core)]
            else:
                out[k] = [_mk("mov     #%d, %s" % (imm, t), nd, core), _mk("%-7s %s, r0" % (op, t), nd, core)]
            n += 1
    flat = []
    for x in out:
        flat.extend(x if isinstance(x, list) else [x])
    return flat, n


def clean(nodes, live_after, core):
    """copies whose destination already holds the value dropped, then instructions whose results nothing reads"""
    val = {}
    nxt = [0]

    def fresh():
        nxt[0] += 1
        return nxt[0]
    out = []
    for nd in nodes:
        if nd.kind == "op" and nd.ins.op == "mov" and len(nd.ins.args) == 2 and \
                re.match(r"^[rv]\d+$", nd.ins.args[0]) and re.match(r"^[rv]\d+$", nd.ins.args[1]):
            a, b = nd.ins.args
            va = val.setdefault(a, ("in", a))
            if val.get(b, ("in", b)) == va:
                continue
            val[b] = va
            out.append(nd)
            continue
        for i in [nd.ins] + ([nd.slot] if nd.slot else []):
            for r in i.writes:
                val[r] = fresh()
        out.append(nd)
    # (dead instructions: backwards from what follows the chain, each side exit adding what its target reads)
    live = set(live_after)
    keep = []
    for nd in reversed(out):
        if nd.kind == "op" and not nd.store and nd.ins.writes and not (nd.ins.writes & live) and \
                not nd.ins.op.startswith("jsr") and not nd.fpw:
            # (FP state is never dead here: no exit's liveness says what it reads of it)
            continue
        ins_list = [nd.ins] + ([nd.slot] if nd.slot else [])
        if nd.kind == "branch":
            live |= nd.live
        for i in reversed(ins_list):
            live = (live - i.writes) | i.reads
        keep.append(nd)
    keep.reverse()
    return keep



# ---------------------------------------------------------------------------------------------------------------------
# virtual registers: every value whose register its instructions' forms don't fix, and that no exit reads, gets a
# name of its own (v1, v2 ...) for the scheduling; the scheduled chain's values are then given scratch registers
# again by their lives in the new order (allocate()). A chain whose values don't fit stays as it was.
# ---------------------------------------------------------------------------------------------------------------------
def _webs(nodes, live_after):
    """(occurrences [(node, reg, web root)], fixed roots) over the chain in its order"""
    scratch = set(SCRATCH)
    parent = {}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    cur, occ, fixed = {}, [], set()
    count = [0]

    def new(r):
        count[0] += 1
        w = (r, count[0])
        parent[w] = w
        return w
    for r in scratch:
        cur[r] = ("in", r)
        parent[cur[r]] = cur[r]
        fixed.add(cur[r])
    for k, nd in enumerate(nodes):
        lst = [nd.ins] + ([nd.slot] if nd.slot is not None else [])
        rr, ww, fx = set(), set(), set()
        for i in lst:
            rr |= {r for r in i.reads if r in scratch}
            ww |= {r for r in i.writes if r in scratch}
            fx |= _fixed_regs(i)
        here = {}
        for r in rr:
            here[r] = cur[r]
            occ.append((k, r, cur[r], "r"))
        for r in ww:
            w = cur[r] if r in rr else new(r)
            cur[r] = w
            occ.append((k, r, w, "w"))
        if nd.kind != "op" or nd.slot is not None:
            for r in rr | ww:
                fixed.add(cur[r])
                if r in here:
                    fixed.add(here[r])
        for r in fx:
            if r in here:
                fixed.add(here[r])
            if r in ww:
                fixed.add(cur[r])
        if nd.kind == "branch":
            for r in nd.live:
                if r in scratch:
                    fixed.add(cur[r])
    for r in live_after:
        if r in scratch:
            fixed.add(cur[r])
    roots = {find(w) for w in fixed}
    occ = [(k, r, find(w), m) for k, r, w, m in occ]
    return occ, roots


def virtualize(nodes, live_after, core):
    occ, fixed = _webs(nodes, live_after)
    names = {}
    for k, r, w, m in occ:
        if w not in fixed and w not in names:
            names[w] = "v%d" % (len(names) + 1)
    per_node = {}
    for k, r, w, m in occ:
        if w in names:
            per_node.setdefault(k, {})[r] = names[w]
    out = list(nodes)
    for k, mp in per_node.items():
        nd = out[k]
        out[k] = Node(Ins(_rename_text(nd.ins.text, mp)), nd.kind, nd.orig, core, slot=nd.slot, live=nd.live,
                      weight=nd.weight)
    return out, len(names)


def _is_virtual(r):
    return r.startswith("v")


def coalesce(nodes, live_after, core, phys=True):
    """mov a, vB with a's value read by nothing after the copy (but through vB): vB's instructions use a, the copy
    goes; mov vA, b likewise when vA dies there and b is free to hold it (vA becomes b)"""
    changed = True
    nodes = list(nodes)
    while changed:
        changed = False
        for k, nd in enumerate(nodes):
            if nd.kind != "op" or nd.ins.op != "mov" or len(nd.ins.args) != 2:
                continue
            a, b = nd.ins.args
            if not (re.match(r"^[rv]\d+$", a) and re.match(r"^[rv]\d+$", b)) or a == b:
                continue
            if _is_virtual(b):
                old, new = b, a
            elif _is_virtual(a) and phys:
                old, new = a, b
            else:
                continue
            # (old's value: none of its instructions before the copy for 'b' virtual; after the copy, new must not be
            # read (but through old) nor written while old lives, nor be read by an exit or what follows)
            ok = True
            if _is_virtual(b):
                # (a dies at the copy: no reads of a after it, no exit reading it)
                if not _dead_after(nodes, k, a, live_after) or any(
                        b in (i.reads | i.writes) for nd2 in nodes[:k] for i in [nd2.ins]):
                    ok = False
                # (and a isn't written again while b lives)
                last_b = max([j for j, nd2 in enumerate(nodes) if b in (nd2.ins.reads | nd2.ins.writes)] + [k])
                for nd2 in nodes[k + 1:last_b + 1]:
                    if a in nd2.ins.writes and b not in nd2.ins.reads:
                        ok = False
                    if nd2.kind == "branch" and a in nd2.live:
                        ok = False
            else:
                # (vA becomes b: b neither read nor written from vA's first write to the copy, and not read by an
                # exit there; vA read by nothing after the copy)
                first = min(j for j, nd2 in enumerate(nodes) if a in nd2.ins.writes)
                if any(a in (nd2.ins.reads | nd2.ins.writes) for nd2 in nodes[k + 1:]):
                    ok = False
                for nd2 in nodes[first:k]:
                    if b in (nd2.ins.reads | nd2.ins.writes) or (nd2.kind == "branch" and b in nd2.live):
                        ok = False
                if any(_fixed_regs(nd2.ins) for nd2 in nodes[first:k] if a in (nd2.ins.reads | nd2.ins.writes)):
                    pass
            if not ok:
                continue
            new_nodes = []
            for j, nd2 in enumerate(nodes):
                if j == k:
                    continue
                if old in (nd2.ins.reads | nd2.ins.writes):
                    nd2 = Node(Ins(_rename_text(nd2.ins.text, {old: new})), nd2.kind, nd2.orig, core, slot=nd2.slot,
                               live=nd2.live, weight=nd2.weight)
                new_nodes.append(nd2)
            nodes = new_nodes
            changed = True
            break
    return nodes


def allocate(nodes, order, live_after, core):
    """scratch registers for the virtual ones by their lives in the scheduled order: (nodes renamed) or None"""
    seq = [nodes[i] for i in order]
    n = len(seq)
    scratch = set(SCRATCH)
    # (lives: [first, last] positions; physical registers' lives too, with what exits and the chain's end read)
    lives = {}
    phys_busy = {r: [] for r in SCRATCH}
    cur_start = {}
    for r in SCRATCH:
        cur_start[r] = -1          # (a value from before the chain)
    last_use = {r: None for r in SCRATCH}

    def close(r, end):
        if cur_start.get(r) is not None and last_use.get(r) is not None:
            phys_busy[r].append((cur_start[r], last_use[r]))
    for p, nd in enumerate(seq):
        lst = [nd.ins] + ([nd.slot] if nd.slot is not None else [])
        rd = set().union(*[i.reads for i in lst])
        wr = set().union(*[i.writes for i in lst])
        for r in rd:
            if _is_virtual(r):
                a, b = lives.get(r, (p, p))
                lives[r] = (min(a, p), max(b, p))
            elif r in scratch:
                last_use[r] = p
        if nd.kind == "branch":
            for r in nd.live:
                if r in scratch:
                    last_use[r] = p
        for r in wr:
            if _is_virtual(r):
                a, b = lives.get(r, (p, p))
                lives[r] = (min(a, p), max(b, p))
            elif r in scratch:
                if r not in rd:
                    close(r, p)
                    cur_start[r] = p
                    last_use[r] = p
                else:
                    last_use[r] = p
    for r in SCRATCH:
        if r in live_after:
            last_use[r] = n
        close(r, n)
    # (interval colouring by start: a register is free for a life when none of its lives overlap; a life ending
    # where another starts can share)
    assign = {}
    busy = {r: list(v) for r, v in phys_busy.items()}
    for v, (a, b) in sorted(lives.items(), key=lambda x: (x[1][0], x[1][1])):
        for r in SCRATCH[::-1]:
            if all(b2 < a or (b2 == a and False) or a2 > b for a2, b2 in busy[r]):
                # (sharing a boundary: the read at a position happens before the write, but in a pair they issue
                # together: keep lives strictly apart)
                assign[v] = r
                busy[r].append((a, b))
                break
        else:
            return None
    out = list(nodes)
    for i, nd in enumerate(out):
        regs = nd.ins.reads | nd.ins.writes
        mp = {v: assign[v] for v in regs if _is_virtual(v)}
        if mp:
            out[i] = Node(Ins(_rename_text(nd.ins.text, mp)), nd.kind, nd.orig, core, slot=nd.slot, live=nd.live,
                          weight=nd.weight)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# a check of every scheduled chain: the chain as written and as scheduled run on an interpreter of the SH4's integer
# instructions from random registers and memory, each side exit taken where T says; the same exit must be taken with
# the same values in what it reads (registers, T, memory). A chain that fails stays as it was.
# ---------------------------------------------------------------------------------------------------------------------
M32 = 0xffffffff


def _sx(v, bits):
    v &= (1 << bits) - 1
    return v - (1 << bits) if v >> (bits - 1) else v


class _Machine:
    def __init__(self, rnd, equs):
        self.r = {("r%d" % i): rnd.getrandbits(32) for i in range(16)}
        self.T = rnd.getrandbits(1)
        self.mac = [rnd.getrandbits(32), rnd.getrandbits(32)]
        self.pr = rnd.getrandbits(32)
        self.mem = {}
        self.seed = rnd.getrandbits(32)
        self.equs = equs
        self.f = {}         # (FP state: fingerprints, by fr0 / xf0 / fpul / fpscr)

    def freg(self, n):
        if n not in self.f:
            self.f[n] = hash((self.seed, "f", n)) & M32
        return self.f[n]

    def run_fp(self, ins):
        """an FP instruction: loads, stores and moves move the bits; a computation's results are a fingerprint of
        its inputs (the mode, fpscr, among them)"""
        op, args = ins.op, [a.replace(" ", "") for a in ins.args]
        data = [r for r in ins.fpr if r != "fpscr" or op.startswith("sts")]
        if ins.load:
            dst = [r for r in ins.fpw]
            addr = self.ea(args[0], 4 * len(dst), False)
            for i, r in enumerate(dst):
                self.f[r] = self.rd(addr + 4 * i, 4)
            return
        if ins.store:
            vals = [self.freg(r) for r in data]
            addr = self.ea(args[-1], 4 * len(vals), True)
            for i, v in enumerate(vals):
                self.wr(addr + 4 * i, 4, v)
            return
        if op in ("lds", "sts"):
            if op == "lds":
                self.f[ins.fpw[0]] = self.reg(args[0])
            else:
                self.r[args[-1]] = self.freg(data[0]) & M32
            return
        if op in ("fmov", "flds", "fsts"):
            vals = [self.freg(r) for r in data]
            for r, v in zip(ins.fpw, vals):
                self.f[r] = v
            return
        vals = tuple(self.freg(r) for r in ins.fpr)
        if op.startswith("fcmp"):
            self.T = hash((op, vals)) & 1
            return
        for i, r in enumerate(ins.fpw):
            self.f[r] = hash((op, i, vals)) & M32

    def reg(self, n):
        if n not in self.r:
            self.r[n] = (hash((self.seed, n)) & M32)
        return self.r[n]

    def rd(self, addr, size):
        addr &= M32
        v = 0
        for i in range(size):
            a = addr + i
            b = self.mem.get(a)
            if b is None:
                b = hash((self.seed, "m", a)) & 0xff
            v |= b << (8 * i)
        return v

    def wr(self, addr, size, v):
        for i in range(size):
            self.mem[(addr + i) & M32] = (v >> (8 * i)) & 0xff

    def imm(self, a):
        t = a[1:]
        t = str(self.equs.get(t, t))
        return int(t, 0)

    def disp(self, d):
        d = str(self.equs.get(d, d))
        return int(d, 0)

    def ea(self, a, size, write):
        """an operand's address (and the register changes of @-rn / @rn+)"""
        a = a.replace(" ", "")
        m = re.match(r"^@\((r0|[rv]\d+),([rv]\d+)\)$", a)
        if m and m.group(1) == "r0":
            return (self.reg("r0") + self.reg(m.group(2))) & M32
        m = re.match(r"^@\(([^,]+),([rv]\d+)\)$", a)
        if m:
            return (self.disp(m.group(1)) + self.reg(m.group(2))) & M32
        m = re.match(r"^@-([rv]\d+)$", a)
        if m:
            self.r[m.group(1)] = (self.reg(m.group(1)) - size) & M32
            return self.r[m.group(1)]
        m = re.match(r"^@([rv]\d+)\+$", a)
        if m:
            v = self.reg(m.group(1))
            self.r[m.group(1)] = (v + size) & M32
            return v
        m = re.match(r"^@([rv]\d+)$", a)
        if m:
            return self.reg(m.group(1))
        raise ValueError(a)

    def run(self, ins):
        if ins.fp:
            return self.run_fp(ins)
        op, args = ins.op, [a.replace(" ", "") for a in ins.args]
        R = self.reg
        def setr(n, v):
            self.r[n] = v & M32
        size = {"b": 1, "w": 2, "l": 4}.get(op[-1], 4) if op.startswith("mov.") else 4
        if op in ("nop", "pref"):
            return
        if op.startswith("mov.") and op != "mov":
            src, dst = args
            if ins.literal:
                v = hash((self.seed, "lit", src)) & M32
                setr(dst, _sx(v, size * 8))
                return
            if src.startswith("@"):
                addr = self.ea(src, size, False)
                setr(dst, _sx(self.rd(addr, size), size * 8))
            else:
                v = R(src)
                addr = self.ea(dst, size, True)
                self.wr(addr, size, v)
            return
        if op == "mov":
            if args[0].startswith("#"):
                setr(args[1], _sx(self.imm(args[0]), 8))
            else:
                setr(args[1], R(args[0]))
            return
        if op == "mova":
            setr("r0", hash((self.seed, "mova", args[0])) & M32)
            return
        if op in ("sts",) and args[0] in ("macl", "mach"):
            setr(args[1], self.mac[0 if args[0] == "macl" else 1])
            return
        a0 = args[0] if args else None
        def src():
            return self.imm(a0) if a0.startswith("#") else R(a0)
        n = args[-1] if args else None
        if op in ("add", "sub", "and", "or", "xor"):
            s, d = src(), R(n)
            if a0.startswith("#") and op == "add":
                s = _sx(s, 8) & M32
            v = {"add": d + s, "sub": d - s, "and": d & s, "or": d | s, "xor": d ^ s}[op]
            setr(n, v)
        elif op == "addc":
            v = R(n) + R(a0) + self.T
            self.T = v >> 32
            setr(n, v)
        elif op == "subc":
            v = R(n) - R(a0) - self.T
            self.T = 1 if v < 0 else 0
            setr(n, v)
        elif op == "addv":
            a, b = _sx(R(n), 32), _sx(R(a0), 32)
            v = a + b
            self.T = int(v > 0x7fffffff or v < -0x80000000)
            setr(n, v)
        elif op == "subv":
            a, b = _sx(R(n), 32), _sx(R(a0), 32)
            v = a - b
            self.T = int(v > 0x7fffffff or v < -0x80000000)
            setr(n, v)
        elif op == "negc":
            v = -R(a0) - self.T
            self.T = 1 if v < 0 else 0
            setr(n, v)
        elif op == "neg":
            setr(n, -R(a0))
        elif op == "not":
            setr(n, ~R(a0))
        elif op in ("extu.b", "extu.w", "exts.b", "exts.w"):
            bits = 8 if op[-1] == "b" else 16
            v = R(a0) & ((1 << bits) - 1)
            setr(n, _sx(v, bits) if op.startswith("exts") else v)
        elif op == "swap.w":
            v = R(a0)
            setr(n, ((v >> 16) | (v << 16)))
        elif op == "swap.b":
            v = R(a0)
            setr(n, (v & 0xffff0000) | ((v & 0xff) << 8) | ((v >> 8) & 0xff))
        elif op == "xtrct":
            setr(n, ((R(a0) << 16) | (R(n) >> 16)))
        elif op in ("shll", "shal"):
            v = R(n)
            self.T = v >> 31
            setr(n, v << 1)
        elif op == "shlr":
            v = R(n)
            self.T = v & 1
            setr(n, v >> 1)
        elif op == "shar":
            v = R(n)
            self.T = v & 1
            setr(n, _sx(v, 32) >> 1)
        elif op in ("shll2", "shll8", "shll16", "shlr2", "shlr8", "shlr16"):
            k = int(op[4:])
            setr(n, R(n) << k if op.startswith("shll") else R(n) >> k)
        elif op in ("rotl", "rotr", "rotcl", "rotcr"):
            v = R(n)
            if op == "rotl":
                self.T = v >> 31
                setr(n, (v << 1) | self.T)
            elif op == "rotr":
                self.T = v & 1
                setr(n, (v >> 1) | (self.T << 31))
            elif op == "rotcl":
                t = v >> 31
                setr(n, (v << 1) | self.T)
                self.T = t
            else:
                t = v & 1
                setr(n, (v >> 1) | (self.T << 31))
                self.T = t
        elif op in ("shad", "shld"):
            s, v = _sx(R(a0), 32), R(n)
            if s >= 0:
                setr(n, v << (s & 31))
            else:
                k = (-s) & 31
                if op == "shad":
                    setr(n, (_sx(v, 32) >> 31) if k == 0 else (_sx(v, 32) >> k))
                else:
                    setr(n, 0 if k == 0 else v >> k)
        elif op == "movt":
            setr(n, self.T)
        elif op == "clrt":
            self.T = 0
        elif op == "sett":
            self.T = 1
        elif op == "dt":
            setr(n, R(n) - 1)
            self.T = int(R(n) == 0)
        elif op == "tst":
            self.T = int((src() & R(n)) == 0)
        elif op.startswith("cmp/"):
            c = op[4:]
            b = R(n)
            if c in ("pz", "pl"):
                v = _sx(b, 32)
                self.T = int(v >= 0 if c == "pz" else v > 0)
            else:
                a = src() if not a0.startswith("#") else _sx(self.imm(a0), 8) & M32
                if c == "eq":
                    self.T = int(a == b)
                elif c == "hs":
                    self.T = int(b >= a)
                elif c == "hi":
                    self.T = int(b > a)
                elif c == "ge":
                    self.T = int(_sx(b, 32) >= _sx(a, 32))
                elif c == "gt":
                    self.T = int(_sx(b, 32) > _sx(a, 32))
                elif c == "str":
                    x = a ^ b
                    self.T = int(any(((x >> (8 * i)) & 0xff) == 0 for i in range(4)))
        elif op in ("mulu.w", "muls.w", "mul.l", "dmulu.l", "dmuls.l"):
            a, b = R(a0), R(n)
            if op == "mulu.w":
                self.mac[0] = ((a & 0xffff) * (b & 0xffff)) & M32
            elif op == "muls.w":
                self.mac[0] = (_sx(a, 16) * _sx(b, 16)) & M32
            elif op == "mul.l":
                self.mac[0] = (a * b) & M32
            else:
                p = (_sx(a, 32) * _sx(b, 32)) if op == "dmuls.l" else a * b
                self.mac = [p & M32, (p >> 32) & M32]
        elif op in ("div0u", "div0s", "div1"):
            # (the division step's own state isn't modelled: a fingerprint of its inputs, T and Rn changed together)
            if op == "div0u":
                self.T = 0
                self.r["_Q"] = 0
                self.r["_M"] = 0
            elif op == "div0s":
                q, m = R(n) >> 31, R(a0) >> 31
                self.r["_Q"], self.r["_M"] = q, m
                self.T = q ^ m
            else:
                h = hash((R(a0), R(n), self.T, self.r.get("_Q"), self.r.get("_M"))) & M32
                setr(n, h)
                self.T = h & 1
                self.r["_Q"] = (h >> 1) & 1
        else:
            raise ValueError("no model for " + ins.text)


def _run_chain(nodes, order, seed, equs):
    import random
    m = _Machine(random.Random(seed), equs)
    for i in order:
        nd = nodes[i]
        if nd.kind == "op":
            m.run(nd.ins)
            continue
        op = nd.ins.op
        if nd.kind == "branch":
            taken = (m.T == 1) == (op in ("bt", "bt/s"))
            if nd.slot is not None:
                m.run(nd.slot)
            if taken:
                return m, nd.orig
            continue
        # (the end: its delay slot runs, the transfer reads what follows)
        if op in COND:
            if nd.slot is not None:
                m.run(nd.slot)
            return m, ("end", (m.T == 1) == (op in ("bt", "bt/s")))
        if nd.slot is not None:
            m.run(nd.slot)
        return m, ("end", None)
    return m, ("end", None)


def verify(orig, new, order, live_after, equs, trials=64):
    """True when the scheduled chain does what the original does on every trial"""
    base = list(range(len(orig)))
    exits = {nd.orig: nd for nd in orig if nd.kind == "branch"}
    for t in range(trials):
        try:
            ma, ea = _run_chain(orig, base, t, equs)
            mb, eb = _run_chain(new, order, t, equs)
        except ValueError:
            return None
        if ea != eb:
            return False
        live = exits[ea].live if ea in exits else live_after
        for r in live:
            if r == "T":
                if ma.T != mb.T:
                    return False
            elif r == "mac":
                if ma.mac != mb.mac:
                    return False
            elif r in ma.r or r in mb.r:
                if ma.reg(r) != mb.reg(r):
                    return False
        if ma.mem != mb.mem:
            return False
        if any(ma.freg(r) != mb.freg(r) for r in set(ma.f) | set(mb.f)):
            return False
    return True


# ---------------------------------------------------------------------------------------------------------------------
# block layout by profile: each conditional branch's runs and takes (from the simulator's per address counts,
# perf_runs/frgen_sched/prof.py) decide which successor follows a block; a branch whose target is the hot side is
# turned round (bt <-> bf) so the usual path falls through, and blocks fall into the hot one after them where they can
# (a bra where they can't). Branches carry their id (! bN, their order in the generator's text) so a profile keeps
# fitting the handler after it moves things.
# ---------------------------------------------------------------------------------------------------------------------
INVERT = {"bt": "bf", "bf": "bt", "bt/s": "bf/s", "bf/s": "bt/s"}


def _branch_ids(items):
    """each conditional branch's id: its ! bN tag, else its order"""
    k = 0
    for it in items:
        if it.kind == "ins" and it.ins.op in COND:
            m = re.search(r"!\s*b(\d+)", it.text)
            it.ins.bid = int(m.group(1)) if m else k
            k += 1


def block_counts(blocks, lab, prof):
    """(each block's count, each conditional branch block's takes and runs) from a handler's profile"""
    n = len(blocks)
    taken, runs = {}, {}
    for b in blocks:
        if b.kind in ("cond", "condslot"):
            p = prof.get(str(getattr(b.term, "bid", -1)))
            if p:
                runs[b.idx], taken[b.idx] = p
    cnt = [0.0] * n
    cnt[0] = float(prof.get("entries", 0)) or 1.0
    for _ in range(6):
        new = [0.0] * n
        new[0] = cnt[0]
        for b in blocks:
            c = cnt[b.idx]
            if b.kind in ("cond", "condslot"):
                t = (taken[b.idx] / runs[b.idx]) if runs.get(b.idx) else 0.0
                if b.idx + 1 < n:
                    new[b.idx + 1] += c * (1 - t)
                tgt = lab.get(b.target)
                if tgt is not None:
                    new[tgt] += c * t
            elif b.kind in ("fall", "call"):
                if b.idx + 1 < n:
                    new[b.idx + 1] += c
            elif b.kind == "bra":
                tgt = lab.get(b.target)
                if tgt is not None:
                    new[tgt] += c
        cnt = new
    return cnt, taken, runs


def layout(items, core, prof, name, min_count=16):
    """the items in a new block order (or the same ones when the profile has nothing to say)"""
    if not prof:
        return items
    _branch_ids(items)
    blocks, lab = build_blocks(items, core)
    n = len(blocks)
    cnt, taken, runs = block_counts(blocks, lab, prof)
    if cnt[0] < min_count:
        return items

    def succ_w(b):
        """(successor, weight) pairs"""
        out = []
        c = cnt[b.idx]
        if b.kind in ("cond", "condslot"):
            t = (taken[b.idx] / runs[b.idx]) if runs.get(b.idx) else 0.0
            if b.idx + 1 < n:
                out.append((b.idx + 1, c * (1 - t)))
            if lab.get(b.target) is not None:
                out.append((lab[b.target], c * t))
        elif b.kind in ("fall", "call") and b.idx + 1 < n:
            out.append((b.idx + 1, c))
        elif b.kind == "bra" and lab.get(b.target) is not None:
            out.append((lab[b.target], c))
        return out
    # (chains: from the entry, the hottest successor not placed yet; then the hottest block left)
    placed, order = set(), []
    cur = 0
    while len(order) < n:
        order.append(cur)
        placed.add(cur)
        nxt = [(w, -s) for s, w in succ_w(blocks[cur]) if s not in placed]
        if nxt and max(nxt)[0] > 0:
            cur = -max(nxt)[1]
            continue
        # (a fall through the profile never saw stays a fall through)
        if blocks[cur].kind in ("fall", "call", "cond", "condslot") and cur + 1 < n and cur + 1 not in placed:
            cur = cur + 1
            continue
        rest = [i for i in range(n) if i not in placed]
        if not rest:
            break
        cur = max(rest, key=lambda i: (cnt[i] > 0, cnt[i], -i))
    if order == list(range(n)):
        return _tagged(items)
    # (labels for blocks something now has to branch to)
    def label_of(i):
        b = blocks[i]
        if not b.labels:
            b.labels.append(".L%s_blk%d" % (name, i))
        return b.labels[0]
    for _pass in range(2):
      text = []
      for k, i in enumerate(order):
          b = blocks[i]
          nxt = order[k + 1] if k + 1 < len(order) else None
          for l in b.labels:
              text.append(l + ":")
          for ins in b.items:
              text.append("    " + ins.text.strip())
          fall = i + 1 if i + 1 < n else None
          if b.kind in ("cond", "condslot"):
              op = b.term.op
              tag = "    ! b%d" % b.term.bid
              tgt_i = lab.get(b.target)
              if fall is not None and nxt != fall and tgt_i is not None and nxt == tgt_i:
                  # (the target follows: the branch turned round to the old fall through)
                  text.append("    %-7s %s%s" % (INVERT[op], label_of(fall), tag))
                  if b.slot is not None:
                      text.append("    " + b.slot.text.strip())
              else:
                  text.append("    %-7s %s%s" % (op, b.target, tag))
                  if b.slot is not None:
                      text.append("    " + b.slot.text.strip())
                  if fall is not None and nxt != fall:
                      text.append("    bra     %s" % label_of(fall))
                      text.append("    nop")
          elif b.kind in ("exit", "bra", "call"):
              text.append("    " + b.term.text.strip())
              text.append("    " + (b.slot.text.strip() if b.slot is not None else "nop"))
              if b.kind == "call" and fall is not None and nxt != fall:
                  text.append("    bra     %s" % label_of(fall))
                  text.append("    nop")
          else:
              if fall is not None and nxt != fall and (b.items or b.labels):
                  text.append("    bra     %s" % label_of(fall))
                  text.append("    nop")
    return [Item(t, 0) for t in text]


def _tagged(items):
    out = []
    for it in items:
        if it.kind == "ins" and it.ins.op in COND and "!" not in it.text:
            out.append(Item(it.text.rstrip() + "    ! b%d" % it.ins.bid, it.seg))
        else:
            out.append(it)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# tail duplication: a block that ends in bra to a label the code before it also falls into (the slow path's way back
# after a helper call, a Bcc's rare displacement) gets its own copy of what follows that label, up to the next way
# out, so the label is entered by one path only and the hot chain runs on through it. The copies are in the cold part.
# ---------------------------------------------------------------------------------------------------------------------
TAIL_MAX = int(os.environ.get("GEN_SCHED_TAIL", "40")) if "os" in globals() else 40


def tail_duplicate(code, core, name, max_len=None, max_total=None):
    max_len = TAIL_MAX if max_len is None else max_len
    if max_len <= 0:
        return code
    n_ins = sum(1 for it in code if it.kind == "ins")
    max_total = max_total if max_total is not None else 260
    copies = 0
    for _pass in range(4):
        blocks, lab = build_blocks(code, core)
        # (the items' index of each block's first and last line)
        changed = False
        for b in blocks:
            if b.kind != "bra" or b.target not in lab:
                continue
            j = lab[b.target]
            others = [o for o in blocks if o.idx != b.idx and j in o.succ]
            if j == b.idx or not others:
                continue
            # (the run from J: its blocks through fall throughs to a way out)
            run = []
            k = j
            ok = True
            while k < len(blocks):
                blk = blocks[k]
                if blk.idx == b.idx:
                    ok = False
                    break
                run.append(blk)
                if blk.kind in ("exit", "bra"):
                    break
                k += 1
            else:
                ok = False
            size = sum(len(x.items) + (1 if x.term is not None else 0) + (1 if x.slot is not None else 0) for x in run)
            if not ok or size > max_len or n_ins + size > max_total:
                continue
            copies += 1
            ren = {}
            for blk in run:
                for l in blk.labels:
                    ren[l] = ".L%s_td%d_%s" % (name.lstrip("."), copies, l.lstrip(".").split("_")[-1])
            text = []
            if b.slot is not None and b.slot.op != "nop":
                text.append("    " + b.slot.text.strip())
            for blk in run:
                for l in blk.labels:
                    text.append(ren[l] + ":")
                for ins in blk.items:
                    text.append("    " + ins.text.strip())
                if blk.term is not None:
                    t = blk.term.text.strip()
                    if blk.term.label in ren:
                        t = t.replace(blk.term.label, ren[blk.term.label])
                    text.append("    " + t)
                    text.append("    " + (blk.slot.text.strip() if blk.slot is not None else "nop"))
            # (B's lines: its labels and instructions, then the copy in place of bra + slot)
            out = []
            emitted = False
            bi = 0
            for blk in blocks:
                for l in blk.labels:
                    out.append(l + ":")
                for ins in blk.items:
                    out.append("    " + ins.text.strip())
                if blk.idx == b.idx:
                    out.extend(text)
                    continue
                if blk.term is not None:
                    out.append("    " + blk.term.text.strip())
                    if blk.kind not in ("cond",):
                        out.append("    " + (blk.slot.text.strip() if blk.slot is not None else "nop"))
            code = [Item(t, 0) for t in out]
            n_ins += size
            changed = True
            break
        if not changed:
            break
    return code



# ---------------------------------------------------------------------------------------------------------------------
# delay slots, judiciously: a conditional branch the profile says is taken more often than not becomes bt/s / bf/s
# with the instruction before it in its slot (that instruction ran on both paths already). A taken bt costs two
# cycles more than a branch not taken, bt/s one; not taken, the slot instruction just issues after the branch.
# ---------------------------------------------------------------------------------------------------------------------
def fill_slots(lines, prof, min_taken=0.6, min_runs=64):
    if not prof:
        return lines
    out = list(lines)
    for i, line in enumerate(out):
        s = _strip(line)
        if not s or s.endswith(":") or s.startswith("."):
            continue
        ins = Ins(s)
        if ins.op not in ("bt", "bf"):
            continue
        m = re.search(r"!\s*b(\d+)", line)
        p = prof.get(m.group(1)) if m else None
        if not p or p[0] < min_runs or p[1] < min_taken * p[0]:
            continue
        # (an instruction up to three before it, nothing (a label, a branch) between, that the ones between neither
        # read nor write, and that doesn't write T)
        j, between, found = i - 1, [], None
        while j >= 0 and len(between) < 3:
            ps = _strip(out[j])
            if not ps:
                j -= 1
                continue
            if ps.endswith(":") or ps.startswith("."):
                break
            x = Ins(ps)
            if x.op in DELAYED or x.op in COND:
                break
            # (not a delay slot itself)
            k = j - 1
            while k >= 0 and not _strip(out[k]):
                k -= 1
            in_slot = k >= 0 and _strip(out[k]) and not _strip(out[k]).endswith(":") and \
                not _strip(out[k]).startswith(".") and Ins(_strip(out[k])).op in DELAYED
            ok = not in_slot and "T" not in x.writes and not x.literal and x.op != "mova" and x.group != "CO"
            for y in between:
                if (x.writes & (y.reads | y.writes)) or (x.reads & y.writes) or \
                        ((x.store or y.store) and (x.load or x.store) and (y.load or y.store)):
                    ok = False
            if ok:
                found = j
                break
            between.append(x)
            j -= 1
        if found is None:
            continue
        j = found
        ps = _strip(out[j])
        moved = out.pop(j)
        i -= 1
        out[i] = "    %-7s %s" % (ins.op + "/s", ins.args[0]) + ("    ! b%s" % m.group(1))
        out.insert(i + 1, "    " + ps)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# loops and the FPU's self-test (host only):
#     python3 tools/sh4_sched.py --loop FILE.s LABEL [ITERATIONS]
# the loop from LABEL to the branch back to it (and its delay slot), its other branches not taken, run ITERATIONS
# times (8) with the branch back taken: its steady state cycles an iteration and each instruction's issue cycle in
# one iteration (tools/sh4_fpsched.py's measure, on this model)
#     python3 tools/sh4_sched.py --selftest
# hand-worked FPU sequences from the manual, each instruction's expected issue cycle against the model's
# ---------------------------------------------------------------------------------------------------------------------
def loop_body(path, label):
    """a loop's instructions as Ins, from LABEL's line to the branch back to it (and its slot)"""
    lines = [l.rstrip() for l in open(path)]
    start = next(i for i, l in enumerate(lines) if _strip(l) == label + ":")
    body = []
    slot = False
    for l in lines[start + 1:]:
        t = _strip(l)
        if not t or t.startswith(".") or _is_label(t) or re.match(r"^\d+:$", t):
            continue
        ins = Ins(t)
        body.append(ins)
        if slot:
            break
        if ins.op in BR and ins.label == label:
            if ins.op not in DELAYED:
                break
            slot = True
    return body


def loop_cycles(body, iterations=8):
    """(steady state cycles an iteration, [each instruction's issue cycle in a middle iteration, from its first's])"""
    n = len(body)
    back = max(i for i, x in enumerate(body) if x.op in BR)
    seq = body * iterations
    ex, _ = simulate(seq, limit=100000, taken={it * n + back for it in range(iterations - 1)})
    first = [ex[it * n] for it in range(iterations)]
    mid = iterations // 2
    per = (first[-1] - first[mid]) / float(iterations - 1 - mid)
    return per, [ex[mid * n + k] - first[mid] for k in range(n)]


# (name, instructions, each one's issue cycle, from the first's: table 8.3's latencies, figure 8.2's patterns, the
# exceptions; "t" below is the first instruction's issue)
SELFTEST = [
    # an FMUL chain: latency 3 (table 8.3, FMUL FRm,FRn: 3/4), each waits for the one before
    ("fmul chain", ["fmul fr1,fr2", "fmul fr2,fr3", "fmul fr3,fr4"], [0, 3, 6]),
    # FMAC accumulating into fr2: latency 3; then two independent FMACs: one F1 a cycle (FE never pairs with FE)
    ("fmac", ["fmac fr0,fr1,fr2", "fmac fr0,fr3,fr2", "fmac fr0,fr4,fr5", "fmac fr0,fr6,fr7"], [0, 3, 4, 5]),
    # FTRC then STS FPUL: exception 9, latency 1; STS FPUL,Rn's latency 3 to the ADD
    ("ftrc sts", ["ftrc fr1,fpul", "sts fpul,r0", "add r0,r1"], [0, 1, 4]),
    # LDS to FPUL (latency 1) then FLOAT: figure 8.3 (e), "effectively 1-cycle latency"
    ("lds float", ["lds r0,fpul", "float fpul,fr0"], [0, 1]),
    # FLDI1 (latency 0) then FIPR reading it: exception 3, latency 3 (figure 8.3 (e): 3 stall cycles)
    ("fldi fipr", ["fldi1 fr3", "fipr fv0,fv4"], [0, 3]),
    # FIPR's result FR n+3 at 4; an independent FADD right after it: FIPR's F1 is a cycle late (F0 F1 F2 FS), the
    # FADD a cycle later (figure 8.3 (h): 1 stall cycle, F1 resource conflict)
    ("fipr", ["fipr fv0,fv4", "fadd fr7,fr8"], [0, 4]),
    ("fipr f1", ["fipr fv8,fv0", "fadd fr15,fr4"], [0, 2]),
    # FTRV: FR n at 5, n+3 at 7; F1 locked from t+1 for 4 cycles (table 8.3: F1 3 4): the next FE at t+5
    ("ftrv", ["ftrv xmtrx,fv0", "fadd fr0,fr8"], [0, 5]),
    ("ftrv n+3", ["ftrv xmtrx,fv0", "fadd fr3,fr8"], [0, 7]),
    ("ftrv f1", ["ftrv xmtrx,fv0", "fadd fr8,fr9"], [0, 5]),
    # an LS beside FTRV pairs with it (FE / LS); one writing XMTRX waits 5 (anti-flow, figure 8.3 (g))
    ("ftrv ls", ["ftrv xmtrx,fv0", "fmov.s @r1,fr8"], [0, 0]),
    ("ftrv anti", ["ftrv xmtrx,fv0", "fmov @r1,xd0"], [0, 5]),
    # FSCA (the SH-4A's; assumed pattern 36, latency 3) then a use of the cosine
    ("fsca", ["fsca fpul,dr2", "fmul fr3,fr4"], [0, 3]),
    # a double FADD: FR3 (lower) at 7, FR2 at 8 (figure 8.3 (e)); F1 locked 6 cycles (the next FE at t+6)
    ("fadd dr", ["fadd dr0,dr2", "fmov fr3,fr5", "fmov fr2,fr4"], [0, 7, 8]),
    ("fadd dr f1", ["fadd dr0,dr2", "fadd fr8,fr9"], [0, 6]),
    # output dependency: FADD DR0,DR2 then FMOV writing FR3: longest latency (8) - 2 (figure 8.3 (f))
    ("fadd dr waw", ["fadd dr0,dr2", "fmov fr0,fr3"], [0, 6]),
    # anti-flow: FADD DR0,DR2 reads FR1, FMOV FR4,FR1 after it: 2 (figure 8.3 (g))
    ("fadd dr anti", ["fadd dr0,dr2", "fmov fr4,fr1"], [0, 2]),
    # FSQRT FR4 then FMOV writing FR4: latency (11) - 1 (figure 8.3 (f))
    ("fsqrt waw", ["fsqrt fr4", "fmov fr0,fr4"], [0, 10]),
    # FDIV then FADD: the FADD independent goes on (t+1); one reading the quotient waits 12; a second FDIV waits
    # for F3 (locked 10 cycles from t); eight independent FADDs at t+1..t+8, the ninth not at t+9 (FDIV's F1 there)
    ("fdiv fadd", ["fdiv fr6,fr7", "fadd fr1,fr2"], [0, 1]),
    ("fdiv dep", ["fdiv fr6,fr7", "fadd fr7,fr8"], [0, 12]),
    ("fdiv fdiv", ["fdiv fr6,fr7", "fdiv fr8,fr9"], [0, 10]),
    ("fdiv f1", ["fdiv fr6,fr7"] + ["fadd fr1,fr%d" % r for r in (2, 3, 4, 5, 8, 9, 10, 11, 12)], [0, 1, 2, 3, 4, 5, 6, 7, 8, 10]),
    # FE pairs with LS and EX (table 8.2), not with FE or CO
    ("fe pairs", ["fadd fr1,fr2", "mov.l @r4,r5", "fmul fr3,fr4", "add r1,r6"], [0, 0, 1, 1]),
    ("fe ex", ["add r1,r6", "fadd fr1,fr2", "fmul fr3,fr4", "fmov.s @r1+,fr8"], [0, 0, 1, 1]),
    ("fe fe", ["fadd fr1,fr2", "fmul fr3,fr4"], [0, 1]),
    ("fe co", ["fadd fr1,fr2", "lds r3,fpscr", "fadd fr5,fr6"], [0, 1, 5]),
    # exception 1: an FP computation then an FMOV store of its result: latency 3 - 1
    ("fmul store", ["fmul fr1,fr2", "fmov.s fr2,@r4"], [0, 2]),
    # exception 8: FSCHG then an FP LS: not paired; an integer LS pairs
    ("fschg ls", ["fschg", "fmov dr0,@r4"], [0, 1]),
    ("fschg int", ["fschg", "mov.l @r4,r5"], [0, 0]),
    # a double FCMP: CO (nothing pairs) and 2 issue cycles
    ("fcmp dr", ["fcmp/gt dr0,dr2", "add r1,r2"], [0, 2]),
    # FMOV.S load (latency 2) then FADD; FMOV FRm,FRn (latency 0) pairs with an FE reading it
    ("load fadd", ["fmov.s @r1+,fr2", "fadd fr2,fr3"], [0, 2]),
    ("fmov fadd", ["fmov fr1,fr2", "fadd fr2,fr3"], [0, 0]),
]


def selftest():
    bad = 0
    for name, lines, want in SELFTEST:
        seq = [Ins(l) for l in lines]
        ex, _ = simulate(seq)
        got = [e - ex[0] for e in ex]
        ok = got == want
        bad += not ok
        print("%-4s %-13s %-32s %s" % ("ok" if ok else "FAIL", name, " ".join(map(str, got)),
                                        "" if ok else "(want %s)" % " ".join(map(str, want))))
    print("%d of %d %s" % (len(SELFTEST) - bad, len(SELFTEST), "pass" if not bad else "pass: FAILED"))
    return bad == 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    if sys.argv[1:2] == ["--loop"]:
        path, label = sys.argv[2], sys.argv[3]
        body = loop_body(path, label)
        per, its = loop_cycles(body, int(sys.argv[4]) if len(sys.argv) > 4 else 8)
        print("%s %s: %d instructions, %.2f cycles an iteration (steady state)" % (os.path.basename(path), label,
                                                                                   len(body), per))
        prev = None
        for t, ins in zip(its, body):
            print("%3d %s%s" % (t, "  " if prev is None or t - prev <= 1 else "* ", ins.text))
            prev = t
        sys.exit(0)
    sys.stderr.write(__doc__)
    sys.exit(2)
