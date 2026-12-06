# The hand-off contract

The plan is one menu that launches every Fr-emulator (FrNES, FrPCE, FrGEN, FrSNES) with KOS's `arch_exec`, and each
emulator launches the menu back the same way. Every program in that chain must leave the machine in a state the next
program's KOS start can take over. This page is FrNES's copy of the contract. FrSNES's `docs/frontend.md` (commit
51ab3c6) is the original, and FrSNES found the bug behind it.

## The bug it guards against (FrSNES, 2026-12-02)

Returning from an emulator to the menu through `arch_exec` crashed dcload. On the next program's first syscalls the
host's dc-tool printed "Obviously bad packet, avoiding segfault", lost packets after that, and finally hung. The crash
came and went with code placement alone, so it looked like stray writes. It wasn't one.

- `arch_exec` writes back only the new image and its trampoline. Then it calls `arch_shutdown`, which prints through
  dcload ("arch: shutting down kernel").
- The trampoline (KOS `kernel/arch/dreamcast/kernel/execasm.s`) starts by writing CCR = 0x808. That turns both caches
  off and **invalidates the operand cache without writing it back**.
- Dirty lines of dcload's own state (low RAM, 0x8c000000-0x8c010000) were dropped, and dcload resumed on stale data.
  The lines were dirty from the image transfer and the shutdown prints. Which of them were still dirty depended on
  what ran last, hence the layout dependence.
- Evidence (FrSNES): 0 of 5 runs passed unfixed. 14 of 14 passed with a write-back before the trampoline: from /pc,
  from the SD card, and on the layout that had failed.

## Leaving: what the exiting program does, in this order

1. **Its hardware stopped and waited for.** Nothing may still be writing RAM when the exec copies the next program
   down to 0x8c010000:
   - AICA: the ARM stopped, sound DMA finished.
   - PVR: no TA list open, no render, no PVR DMA or texture store-queue copy in flight. The store queues unlocked
     (`sq_unlock`).
   - SH4 DMAC: no channel this program started still running.
2. **Its MMU state undone, on every exit path, early error exits included.** MMUCR.AT = 0 and the TLB invalidated
   (`mmu_shutdown_basic`). FrNES: `shutdown_memory` (emulator/memory.c), which `frnes_run_movie` calls on a normal
   end and when `initialize_frnes` fails.
3. **Storage synced.** Battery saves, states and recordings written. The SD card unmounted (`sd_card_unmount`). The
   launch block written last, with its own lines written back.
4. **The exec through a launch function of our own, never KOS's `arch_exec` directly:**
   - Copy the trampoline template (`_arch_exec_template` .. `_arch_exec_template_end`) into a buffer. Fill in its
     values: the image, the P2 destination 0xac010000, the length / 4, `_arch_old_stack`.
   - Call `arch_shutdown()`.
   - **Then write back the operand cache by address**: OCBWB over dcload's 64 kB (0x8c000000-0x8c010000), the
     image, the trampoline buffer and the stack. Then `icache_sync_range` on the trampoline.
   - Restore SR / VBR / FPSCR from `_arch_old_*` and jump to the trampoline.
   - Nothing may print, allocate or touch RAM other than the stack between the write-back and the jump.
   - Use the by-address write-back, not KOS's `dcache_wback_all`. FrGEN found that `dcache_wback_all` (writes to the
     operand cache's associative address array) left dirty lines dirty on PURPLE.
   - FrNES caution: the emulator reaches the NES's RAM, WRAM, nametables and pattern tables through MMU windows. The
     operand cache is indexed by virtual address, so a write-back through a P1 address doesn't reach lines a window
     dirtied (`wram_window_writeback` exists for this). Write those regions back through their windows before
     `shutdown_memory` turns the MMU off. Lines it misses stay valid and dirty, but after the trampoline's CCR write
     they are dropped.

## Arriving: what the menu (and any chained program) does

KOS's start sets up the caches, interrupts, timers, maple, the PVR and sound from scratch. Then:

- Take the launch block only after checking its magic, version, size and CRC. A missing or bad block is a cold start,
  not a return.
- Turn the MMU off and invalidate the TLB at the start (`mmu_shutdown_basic`; harmless when it's already off), in
  case the previous program left by a path that skipped step 2.

## Where FrNES stands (2026-12-06)

FrNES 1.0.0 (`main`) never execs. The emulator runs inside the menu's own binary: `launchEmulatorMovie` →
`frnes_run_movie`, and it returns to the menu. Its ways out of the program all end in KOS's `arch_real_exit`
(kernel/arch/dreamcast/kernel/startup.s). That restores SR and VBR, writes MMUCR = 4 (MMU off, TLB invalidated) and
makes dcload's exit syscall. It never touches CCR, so dirty lines stay in the cache and get written back normally.
None of these paths is exposed to the bug:

| Path | Route | Hardware |
| --- | --- | --- |
| Exit from the menu (`INPUT_EXIT`) | `main` returns → `exit` → `arch_shutdown` → `arch_real_exit` | `sd_card_unmount`, `pvr_shutdown`, then KOS's full shutdown |
| Player builds (`emulator/player_main.c`) | `frnes_run` then `main` returns, as above | as above |
| Crash / hang handlers (`record_fatal_handler`, `record_watchdog_handler`, emulator/main.c) | `arch_real_exit(1)` directly | the sound silenced. `arch_shutdown` is skipped, so the AICA, PVR and DMA are left running; `arch_real_exit` still turns the MMU off |
| UTLB map failure (`frnes_kos_map_static`, emulator/kos_mainline.c) | `arch_abort` → `arch_real_exit` | PVR reset, maple DMA stopped, `spu_disable` |

**Exposed, but not on `main`:** the `frontend-exec` branch of the SH4_6502_Emulator development trees (the menus and
the emulator as separate binaries, Oct 2026). Its `handoff.c` `exec_from` writes back the image and trampoline, then
calls `arch_shutdown()` and jumps with no write-back after it. That is the bug's exact pattern. Its comment there
describes "Obviously bad packet" from the second hand-off on, put down to a stale dc-load request and worked around
with `dbgio_disable()`. If that design comes back, or FrNES joins the menu chain, step 4 applies in full.

## Checking it

When FrNES gains an exec path, test the round trip on consoles: menu → FrNES on a test ROM → about 110 frames → back
to the menu. A run passes only if the menu comes back with 0 "Obviously bad packet" lines from dc-tool. Do at least
three runs on every change to the chain, the frontend or code placement. FrSNES's `tools/chain_roundtrip.sh` is the
model to follow. Run consoles only through `perf_runs/bin/player_run_locked.py`.
