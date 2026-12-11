#!/usr/bin/env python3
"""Writes emulator/6502_core.s, the 6502's SH4 assembly core, from its hand-written source:
    python3 tools/gen_6502_core.py > emulator/6502_core.s
    (GEN_SRC=file: another source; GEN_HOT=share: the opcodes scheduled; GEN_DISPATCH=share
    (default GEN_HOT): those of them given their own dispatch; GEN_SCHED=0: no scheduling;
    GEN_SCHED_CACHE=file keeps the scheduler's results by handler text)

The source (emulator/6502_core_src.s) is the core as written by hand: its handlers end in NEXT n, a bra to the one
shared dispatch. This applies the assembly process FrPCE's, FrGEN's and FrSNES's generators follow:
  - each handler run often enough (tools/6502_opfreq.txt, the share of instructions run, at least GEN_HOT) gets its
    own copy of the dispatch in place of the bra to the shared one, and its own ways out (the 8 bit branches reach
    them), so its next handler's fetch starts in its own code and the bra's extra cycles go;
  - those handlers are scheduled by tools/sh4_sched.py (skmp's sh4-sim pipeline model, list scheduling with renaming,
    hoisting above side exits, delay slots; every chain checked against the original on an SH4 interpreter), after
    their macros are expanded;
  - jmp / bra / rts delay slots holding a nop take the instruction before them when the model says that's no slower.
Everything else (the shared subroutines, the cold handlers, the macros) is written out as the source has it.
"""
import hashlib
import json
import os
import re
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import sh4_sched  # noqa: E402

SRC = os.environ.get("GEN_SRC", os.path.join(TOOLS, "..", "emulator", "6502_core_src.s"))
HOT = float(os.environ.get("GEN_HOT", "0.004"))
DISPATCH = float(os.environ.get("GEN_DISPATCH", str(HOT)))
GLOBAL = re.compile(r"^([A-Za-z_]\w*):")
HANDLER = re.compile(r"^op_([0-9A-F]{2}):")


def strip(line):
    return line.split("!")[0].strip()


def opcode_shares():
    out = {}
    for line in open(os.path.join(TOOLS, "6502_opfreq.txt")):
        p = line.split()
        if len(p) == 2 and not line.startswith("#"):
            out[int(p[0], 16)] = float(p[1])
    return out


# ---------------------------------------------------------------------------------------------------------------------
# GAS macros (the subset the source uses: .macro NAME [params], \param, nested invocations)
# ---------------------------------------------------------------------------------------------------------------------
def read_macros(lines):
    macros, i = {}, 0
    while i < len(lines):
        s = strip(lines[i])
        if s.startswith(".macro"):
            p = s.split(None, 2)
            name = p[1].rstrip(",")
            params = [x for x in re.split(r"[\s,]+", p[2]) if x] if len(p) > 2 else []
            body, i = [], i + 1
            while strip(lines[i]) != ".endm":
                body.append(lines[i])
                i += 1
            macros[name] = (params, body)
        i += 1
    return macros


def expand(lines, macros, depth=0):
    assert depth < 8
    out = []
    for line in lines:
        s = strip(line)
        word = s.split(None, 1)[0] if s else ""
        if word in macros:
            params, body = macros[word]
            args = [x for x in re.split(r"[\s,]+", s[len(word):].strip()) if x]
            assert len(args) == len(params), line
            sub = []
            for b in body:
                for p, a in zip(params, args):
                    b = re.sub(r"\\%s\b" % p, a, b)
                sub.append(b)
            out.extend(expand(sub, macros, depth + 1))
        else:
            out.append(line)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# a handler's own dispatch
# ---------------------------------------------------------------------------------------------------------------------
def own_dispatch(lines, tag):
    """NEXT's bra dispatch (with the cycles in its slot) and DISPATCH_INLINE's exits become the dispatch itself,
    leaving through the handler's own stubs"""
    out, i, used = [], 0, False
    while i < len(lines):
        s = strip(lines[i])
        if s.startswith("bra") and s.split()[1] == "dispatch":
            slot = lines[i + 1]
            out += [slot,
                    "    cmp/hs  r5, r11",
                    "    bt      .L%s_x_out" % tag,
                    "    mov.b   @r11+, r0",
                    "    cmp/pl  r12",
                    "    bf      .L%s_u_out" % tag,
                    "    shll2   r0",
                    "    mov.l   @(r0, r13), r1",
                    "    jmp     @r1",
                    "    nop"]
            used, i = True, i + 2
            continue
        m = re.match(r"^(\s*b[tf](?:/s)?\s+)branch_exit(_unfetch)?\s*$", lines[i])
        if m:
            out.append(m.group(1) + ".L%s_%s_out" % (tag, "u" if m.group(2) else "x"))
            used, i = True, i + 1
            continue
        out.append(lines[i])
        i += 1
    if used:
        # (before the handler's literal pool, which the scheduler keeps last)
        k = len(out)
        while k > 0 and not is_code(out[k - 1]):
            k -= 1
        out[k:k] = [".L%s_x_out:" % tag, "    bra     exit_asm", "    nop",
                    ".L%s_u_out:" % tag, "    bra     exit_asm_unfetch", "    nop"]
    return out, used


def is_code(line):
    """an instruction (not a label, directive, literal or comment)"""
    t = re.sub(r"^\.?\w+:\s*", "", strip(line))
    return bool(t) and not t.startswith(".")


def data_of(lines):
    """a handler's data directives (.word / .long ...), which scheduling must keep"""
    return sorted(re.sub(r"\s+", " ", re.sub(r"^\.?\w+:\s*", "", strip(l))) for l in lines
                  if re.match(r"^\.(word|long|short|byte)\b", re.sub(r"^\.?\w+:\s*", "", strip(l))))


# ---------------------------------------------------------------------------------------------------------------------
# scheduling
# ---------------------------------------------------------------------------------------------------------------------
class Sched:
    def __init__(self, shares, equs):
        # r5 the PC limit, r6 P, r7 N / Z, r8-r10 A X Y, r11 PC, r12 budget, r13 the dispatch table, r14 the 6502's
        # address space; a handler's entry has only those (the dispatch's r0 / r1 are dead in it)
        pinned = {"r5", "r6", "r7", "r8", "r9", "r10", "r11", "r12", "r13", "r14", "r15"}
        self.core = sh4_sched.Core(
            pinned=pinned, dispatch=set(),
            sym_live={"exit_asm": set(), "exit_asm_unfetch": set()},
            call_live={},  # (rd_abs, wr_abs, ... : every scratch register taken as read, the safe default)
            ro_bases={"r13"}, frame_base="r15", regs_bases=set(), code_bases=set(), equs=equs)
        self.shares = shares
        self.path = os.environ.get("GEN_SCHED_CACHE", "")
        self.data = {}
        if self.path and os.path.exists(self.path):
            try:
                self.data = json.load(open(self.path))
            except ValueError:
                self.data = {}
        self.before = self.after = 0.0
        self.done = []

    def run(self, lines, op):
        text = "\n".join(lines)
        key = hashlib.sha1((sh4_sched.SCHED_VERSION + "\n" + text).encode()).hexdigest()
        if key in self.data:
            new, c0, c1 = self.data[key]
        else:
            stats = []
            new = sh4_sched.schedule_handler(lines, self.core, stats=stats, improve=4, tail="auto")
            c0, c1 = sum(a for a, b in stats), sum(b for a, b in stats)
            self.data[key] = (new, c0, c1)
        share = self.shares.get(op, 0.0)
        self.before += c0 * share
        self.after += c1 * share
        self.done.append(op)
        return new

    def save(self):
        if self.path:
            json.dump(self.data, open(self.path, "w"))


def numeric_to_local(lines, tag):
    """numeric labels (1: / 1f / 1b) as named local ones: the scheduler's blocks need names unique in the handler"""
    out, defs = [], {}
    count = {}
    # (the n-th definition of a numeric label k becomes .L<tag>_k_n; a reference kf is the next definition, kb the last)
    seen = {}
    for idx, line in enumerate(lines):
        m = re.match(r"^\s*(\d+):", line)
        if m:
            k = m.group(1)
            count[k] = count.get(k, 0) + 1
            defs.setdefault(k, []).append(idx)
    cur = {}
    for idx, line in enumerate(lines):
        m = re.match(r"^(\s*)(\d+):(.*)$", line)
        if m:
            k = m.group(2)
            cur[k] = cur.get(k, 0) + 1
            line = "%s.L%s_n%s_%d:%s" % (m.group(1), tag, k, cur[k], m.group(3))
            if strip(m.group(3)):
                line = ".L%s_n%s_%d:\n    %s" % (tag, k, cur[k], m.group(3).strip())
        else:
            def ref(mm):
                k, d = mm.group(1), mm.group(2)
                n = cur.get(k, 0)
                return ".L%s_n%s_%d" % (tag, k, n + 1 if d == "f" else n)
            code, sep, comment = line.partition("!")
            code = re.sub(r"(?<![\w.])(\d+)([fb])\b", ref, code)
            line = code + sep + comment
        out.extend(line.split("\n"))
    return out


def main():
    src = open(SRC).read().split("\n")
    shares = opcode_shares()
    macros = read_macros(src)
    MACROS.update(macros)
    # (the macros' definitions go first, out of the handlers' chunks: GAS needs them before their use, and a
    # scheduled handler keeps only instructions)
    defs, rest, inside = [], [], False
    for line in src:
        s = strip(line)
        if s.startswith(".macro"):
            inside = True
        (defs if inside else rest).append(line)
        if s == ".endm":
            inside = False
            defs.append("")
    first = next(i for i, l in enumerate(rest) if strip(l).startswith(".section"))
    src = rest[:first] + defs + rest[first:]
    equs = {m.group(1): int(m.group(2), 0) for m in
            (re.match(r"^\s*\.equ\s+(\w+)\s*,\s*(\w+)", l) for l in src) if m}
    sched = None if os.environ.get("GEN_SCHED", "1") != "1" else Sched(shares, equs)

    # the source's chunks: from a global label to the next (or to a section change)
    chunks, cur = [], []
    for line in src:
        if GLOBAL.match(line) or strip(line).startswith(".section"):
            chunks.append(cur)
            cur = []
        cur.append(line)
    chunks.append(cur)

    # labels other chunks refer to: a handler that has one isn't scheduled (the scheduler can't see those paths in)
    def defined(chunk):
        return {m.group(1) for m in (re.match(r"^\s*(\.?[A-Za-z_]\w*):", l) for l in chunk) if m}

    out, own = [], []
    for k, chunk in enumerate(chunks):
        m = HANDLER.match(chunk[0]) if chunk else None
        if not m or shares.get(int(m.group(1), 16), 0.0) < HOT:
            out.extend(chunk)
            continue
        op = int(m.group(1), 16)
        tag = "op_%02X" % op
        body = expand(chunk, macros)
        # (trailing blank lines and comments stay after the handler)
        tail = []
        while body and not strip(body[-1]):
            tail.insert(0, body.pop())
        used = False
        if shares.get(op, 0.0) >= DISPATCH:
            body, used = own_dispatch(body, tag)
        if used:
            own.append(op)
        body = numeric_to_local(body, tag)
        only = os.environ.get("GEN_SCHED_OPS")
        if sched and (not only or "%02X" % op in only.upper().split(",")):
            labels = defined(body) - {tag}
            rest = "\n".join(l for j, c in enumerate(chunks) if j != k for l in c)
            if not any(re.search(r"(?<![\w.])%s\b" % re.escape(l), rest) for l in labels):
                head, lines = body[:1], body[1:]
                new = sched.run(lines, op)
                assert data_of(new) == data_of(lines), "%s: the scheduler lost data: %s -> %s" % (
                    tag, data_of(lines), data_of(new))
                body = head + new
        out.extend(body + tail)

    out = middle(out)
    out = sh4_sched_fill(out)
    out = share_stubs(out)
    print("! written by tools/gen_6502_core.py from emulator/6502_core_src.s: don't edit (edit the source and run it)")
    print("\n".join(out))
    if sched:
        sched.save()
        sys.stderr.write("gen_6502_core: the model's cycles a 6502 instruction (scheduled handlers, by "
                         "tools/6502_opfreq.txt): %.2f -> %.2f (%.1f%%); chains checked: %s\n" % (
                             sched.before, sched.after,
                             100.0 * (sched.after - sched.before) / max(sched.before, 1e-9), sh4_sched.CHECK))
    covered = sum(shares.get(o, 0.0) for o in own)
    sys.stderr.write("gen_6502_core: %d handlers with their own dispatch (%.1f%% of instructions), %d scheduled; "
                     "%d delay slots filled; %d stubs shared\n" % (len(own), 100 * covered, len(sched.done) if sched else 0,
                                                  sh4_sched_fill.count, share_stubs.dropped))


def middle(lines):
    """the entry and the shared routines (cpu_run_asm to the fallback handler: dispatch, exit, set_region, rd_abs,
    wr_abs, the I/O paths) moved to the middle of the hot section, where every handler's bra / bsr (4 kB either way)
    reaches them: the handlers' own dispatches made the section too big to reach them from one end"""
    a = next(i for i, l in enumerate(lines) if strip(l) == ".global _cpu_run_asm")
    while strip(lines[a - 1]).startswith("!"):
        a -= 1
    b = lines.index("_cpu_asm_op_fallback:")
    block = lines[a:b]
    rest = lines[:a] + lines[b:]
    start = max(i for i in range(a) if strip(rest[i]).startswith(".section"))
    end = next(i for i, l in enumerate(rest) if i > a and strip(l).startswith(".section"))
    # (the middle by size: two bytes an instruction, four a .long, two a .word; the block's own size counted)
    def size(l):
        t = strip(l)
        if not t or t.endswith(":"):
            return 0
        t = re.sub(r"^\.?\w+:\s*", "", t)
        if t.startswith(".long"):
            return 4 * len(t.split(","))
        if t.startswith(".word"):
            return 2 * len(t.split(","))
        return 0 if t.startswith(".") else 2
    def bytes_of(lines):
        return sum(size(x) for x in expand(lines, MACROS))
    total = bytes_of(rest[start:end]) + bytes_of(block)
    half, acc, want = total // 2 - bytes_of(block) // 2, 0, start
    for i in range(start, end):
        acc += bytes_of([rest[i]])
        if acc >= half:
            want = i
            break
    at = next(i for i in range(want, end) if HANDLER.match(rest[i]))
    while strip(rest[at - 1]).startswith("!") or not strip(rest[at - 1]):
        at -= 1
    return rest[:at] + block + [""] + rest[at:]


def line_bytes(line):
    """a line's bytes (macros expanded): two an instruction, four a .long, two a .word"""
    total = 0
    for x in expand([line], MACROS):
        t = strip(x)
        t = re.sub(r"^\.?\w+:\s*", "", t)
        if not t:
            continue
        if t.startswith(".long"):
            total += 4 * len(t.split(","))
        elif t.startswith(".word"):
            total += 2 * len(t.split(","))
        elif not t.startswith("."):
            total += 2
    return total


STUB = re.compile(r"^\.L(op_[0-9A-F]{2})_([xu])_out:$")
REACH = 200   # (a bt / bf reaches -252..+258 bytes; the rest is room for .align padding moving)


def share_stubs(lines):
    """each own-dispatch handler's ways out (bra exit_asm / exit_asm_unfetch stubs) are dropped when its 8 bit
    branches reach exit_asm itself or a stub kept before them: those 8 bytes a handler are most of what the own
    dispatches cost the I-cache past their 16 bytes of tail. (Positions from the layout before any removal: a
    removal only brings a branch and its target closer.)"""
    pos, at = [], 0
    for line in lines:
        t = strip(line)
        m = re.match(r"^\.(?:p2)?align\s+(\d+)", t)
        if m:
            a = 1 << int(m.group(1))
            at = (at + a - 1) // a * a
        elif t.startswith(".section"):
            at = 0
        pos.append(at)
        at += line_bytes(line)
    where = {}
    for i, line in enumerate(lines):
        m = re.match(r"^(\.?\w+):", strip(line))
        if m:
            where[m.group(1)] = i
    kept = {"x": ["exit_asm"], "u": ["exit_asm_unfetch"]}
    redirect, drop = {}, set()
    for i, line in enumerate(lines):
        m = STUB.match(strip(line))
        if not m:
            continue
        tag, kind, name = m.group(1), m.group(2), strip(line)[:-1]
        refs = [j for j, l in enumerate(lines)
                if re.match(r"^\s*b[tf](?:/s)?\s+%s\s*$" % re.escape(name), l.split("!")[0])]
        def near(target):
            return all(-REACH <= pos[where[target]] - pos[j] <= REACH for j in refs)
        to = next((c for c in kept[kind][:1] + kept[kind][:0:-1] if near(c)), None)
        plain = i + 2 < len(lines) and strip(lines[i + 1]).split()[:1] == ["bra"] and strip(lines[i + 2]) == "nop"
        if to and refs and plain:
            redirect[name] = to
            drop.update((i, i + 1, i + 2))
        else:
            kept[kind].append(name)
    out = []
    for i, line in enumerate(lines):
        if i in drop:
            continue
        code, bang, comment = line.partition("!")
        m = re.match(r"^(\s*b[tf](?:/s)?\s+)(\.L\w+_out)(\s*)$", code)
        if m and m.group(2) in redirect:
            line = m.group(1) + redirect[m.group(2)] + m.group(3) + bang + comment
        out.append(line)
    share_stubs.dropped = len(redirect)
    return out


share_stubs.dropped = 0


def sh4_sched_fill(lines):
    """a jmp / bra / rts with a nop in its slot takes the instruction before it, when it may and the model says the
    run up to it gets no slower (FrSNES's fill_jump_slots)"""
    def is_ins(t):
        return t and not t.startswith(".") and not re.match(r"^\.?\w+:", t)
    out = list(lines)
    i, filled = 0, 0
    while i < len(out):
        t = strip(out[i])
        if not is_ins(t):
            i += 1
            continue
        try:
            ins = sh4_sched.Ins(t)
        except Exception:
            i += 1
            continue
        if ins.op in ("jmp", "bra", "rts") and i + 1 < len(out) and strip(out[i + 1]) == "nop" and i > 0:
            j = i - 1
            pt = strip(out[j])
            if is_ins(pt) and pt.split()[0] not in macros_seen:
                prev = sh4_sched.Ins(pt)
                k = j - 1
                while k >= 0 and not strip(out[k]):
                    k -= 1
                kt = strip(out[k]) if k >= 0 else ""
                in_slot = is_ins(kt) and kt.split()[0] not in macros_seen and \
                    sh4_sched.Ins(kt).op in sh4_sched.DELAYED
                ok = (not in_slot and prev.op not in sh4_sched.BR and prev.op not in sh4_sched.DELAYED and
                      not prev.literal and prev.op != "mova" and not (prev.writes & ins.reads) and
                      not (ins.op == "rts" and "pr" in prev.writes) and
                      not (ins.op == "bra" and "r12" in prev.writes and False))
                if ok:
                    r = j
                    while r > 0:
                        rt = strip(out[r - 1])
                        if not is_ins(rt) or rt.split()[0] in macros_seen or \
                                sh4_sched.Ins(rt).op in sh4_sched.BR or sh4_sched.Ins(rt).op in sh4_sched.DELAYED:
                            break
                        r -= 1
                    run = [sh4_sched.Ins(strip(x)) for x in out[r:i + 2] if is_ins(strip(x))]
                    new = run[:-3] + [run[-2], run[-3]]
                    if sh4_sched.cycles(new) <= sh4_sched.cycles(run):
                        out[i + 1] = out[j]
                        out[j] = None
                        out = [x for x in out if x is not None]
                        filled += 1
                        continue
        i += 1
    sh4_sched_fill.count += filled
    return out


sh4_sched_fill.count = 0
macros_seen = set()
MACROS = {}

if __name__ == "__main__":
    macros_seen.update(read_macros(open(SRC).read().split("\n")).keys())
    main()
